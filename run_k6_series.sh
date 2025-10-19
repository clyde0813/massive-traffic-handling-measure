#!/bin/bash
# ==============================================
# k6 부하 테스트 자동화 스크립트 (자동 반복 실행)
# ==============================================

# 테스트 스크립트 경로
SCRIPT="Kloadtest.js"

# 실험할 노드 개수 (필요 시 수정)
NODE=6

# 테스트할 TARGET (Virtual Users) 개수 목록
TARGETS=(100 300 500 700 1000 3000 5000 10000 50000)

# 결과 저장 경로 설정
RESULT_ALL_DIR="results"
mkdir -p "$RESULT_ALL_DIR"

# 테스트 대상 서버 IP 및 PORT (정보 출력용)
TARGET_IP="192.168.0.201"
TARGET_PORT="30777"
TARGET_URL="http://${TARGET_IP}:${TARGET_PORT}/api/v1/hello"

echo "=============================================="
echo "▶ ${NODE}노드 환경 부하 테스트 자동화 시작"
echo "   대상 URL: ${TARGET_URL}"
echo "   테스트 TARGET 목록: ${TARGETS[*]}"
echo "=============================================="

# TARGETS 배열을 순회하며 테스트 실행
for target in "${TARGETS[@]}"; do
    # 현재 테스트 정보를 출력
    echo ""
    echo "----------------------------------------------"
    echo "🚀 테스트 시작: Node=${NODE}, Target VUs=${target}"
    echo "----------------------------------------------"

    # 결과 저장을 위한 폴더 이름/파일 이름 설정
    RESULT_DIR="node${NODE}-results"
    TARGET_DIR="target${target}-results"
    mkdir -p "$RESULT_DIR"
    mkdir -p "$TARGET_DIR"
    RESULT_FILE="${RESULT_DIR}/k3s_results_node${NODE}-target${target}.json"

    # k6 실행:
    # 1. TARGET_VUS 환경 변수를 Kloadtest.js로 전달합니다.
    # 2. --vus 플래그를 사용하여 k6 런타임 VUs를 설정합니다 (JS options의 stages와 함께 작동).
    # K6_PROMETHEUS_RW_SERVER_URL 변수는 주석 처리 상태를 유지합니다.

    TARGET_VUS="$target" k6 run \
        --summary-export="$RESULT_FILE" \
        "$SCRIPT"

    # 모든 결과 폴더에 복사
    cp "$RESULT_FILE" "${RESULT_ALL_DIR}/k3s_results_node${NODE}-target${target}.json"
    cp "$RESULT_FILE" "${TARGET_DIR}/k3s_results_node${NODE}-target${target}.json"

    echo "✅ 테스트 완료 및 결과 저장: ${RESULT_FILE}"
    sleep 5 # 각 테스트 간 5초 대기
done

echo ""
echo "=============================================="
echo "🎯 모든 부하 테스트 시나리오 완료."
echo "   최종 결과는 ${RESULT_ALL_DIR} 디렉토리에서 확인 가능합니다."
echo "=============================================="