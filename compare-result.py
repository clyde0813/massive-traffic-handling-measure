import json
import pandas as pd
import matplotlib.pyplot as plt
from pathlib import Path
import sys
import warnings
import re

# matplotlib 경고 비활성화 (버전 업데이트로 인한)
warnings.filterwarnings("ignore", category=UserWarning)

# === 1. 폴더 경로 입력 및 유효성 검사 ===
if len(sys.argv) < 2:
    print("사용법: python3 compare_k6_results_line.py <폴더경로>")
    print("예시:   python3 compare_k6_results_line.py ~/Documents/MTH/results")
    sys.exit(1)

base_dir = Path(sys.argv[1]).expanduser().resolve()
if not base_dir.exists():
    print(f"❌ 폴더를 찾을 수 없습니다: {base_dir}")
    sys.exit(1)

print(f"📂 대상 폴더: {base_dir}")

# === 2. JSON 파일 검색 및 숫자 기준 정렬 ===
files = sorted(
    base_dir.glob("k3s_results_*.json"),
    key=lambda f: int(re.search(r"target(\d+)", f.stem).group(1))
)

if not files:
    print("⚠️  k3s_results_*.json 파일이 없습니다.")
    sys.exit(1)

print(f"🔍 {len(files)}개의 파일을 찾았습니다 (숫자 기준 정렬 완료).")

# === 3. 메트릭 추출 ===
records = []
for f in files:
    try:
        with open(f) as fp:
            data = json.load(fp)
            m = data["metrics"]

            # K6 버그 반영: passes/fails 역전 보정
            req_count = m["http_reqs"]["count"]
            fail_count = m["http_req_failed"]["passes"]  # 실제 실패 카운트

            records.append({
                "file": f.name,
                # 응답 시간
                "avg_duration_ms": round(m["http_req_duration"]["avg"], 2),
                "p95_duration_ms": round(m["http_req_duration"]["p(95)"], 2),

                # 처리량 및 효율성
                "req_count": int(req_count),
                "req_rate": round(m["http_reqs"]["rate"], 2),
                "avg_ttfb_ms": round(m["http_req_waiting"]["avg"], 2),

                # 성공 및 실패
                "pass_count": int(m["http_req_failed"]["fails"]),
                "fail_count": int(fail_count),
                "fail_rate_%": round(fail_count / max(req_count, 1) * 100, 3),

                # 데이터 전송량 및 VU
                "data_sent_total_B": int(m["data_sent"]["count"]),
                "data_recv_total_B": int(m["data_received"]["count"]),
                "data_sent_Bps": round(m["data_sent"]["rate"], 2),
                "data_recv_Bps": round(m["data_received"]["rate"], 2),
                "vus_max_actual": m["vus"]["max"]
            })
    except Exception as e:
        print(f"⚠️ {f.name} 읽기 실패: {e}")

# === 4. 데이터프레임 생성 및 엑셀 저장 ===
df = pd.DataFrame(records)
df.set_index("file", inplace=True)

excel_path = base_dir / "k6_comparison_metrics.xlsx"
df.to_excel(excel_path)
print(f"✅ 결과 저장: {excel_path}")

# === 5. 그래프 출력 ===
plt.style.use("ggplot")

def plot_line(y_column, title, ylabel, color="steelblue", marker="o"):
    plt.figure(figsize=(12, 6))
    plt.plot(df.index, df[y_column], color=color, marker=marker,
             linewidth=2, markersize=8, label=y_column)

    # 데이터 포인트 라벨 표시
    for i, txt in enumerate(df[y_column]):
        if 'count' in y_column.lower() or 'total' in y_column.lower():
            label = f'{int(txt):,}'
        else:
            label = f'{txt:,}'
        plt.annotate(label, (df.index[i], df[y_column].iloc[i]),
                     textcoords="offset points", xytext=(0, 10), ha='center',
                     fontsize=9, weight='bold')

    plt.title(title, fontsize=14, pad=20)
    plt.ylabel(ylabel, fontsize=12)
    plt.xlabel("Test Files", fontsize=12)
    plt.xticks(rotation=45, ha="right", fontsize=10)
    plt.yticks(fontsize=10)
    plt.grid(True, linestyle=":", alpha=0.7)
    plt.tight_layout()

    out_path = base_dir / f"{y_column}.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    print(f"📈 {out_path.name} 생성 완료")


def plot_comparison(columns, title, ylabel, colors, markers):
    plt.figure(figsize=(12, 6))

    for i, col in enumerate(columns):
        plt.plot(df.index, df[col], color=colors[i], marker=markers[i],
                 linewidth=2, markersize=8, label=col.replace('_', ' ').title())

        for j, txt in enumerate(df[col]):
            label = f'{int(txt):,}'
            xytext = (0, -20) if col == "fail_count" else (0, 10)
            plt.annotate(label, (df.index[j], df[col].iloc[j]),
                         textcoords="offset points", xytext=xytext, ha='center',
                         fontsize=9, weight='bold', color=colors[i])

    plt.title(title, fontsize=14, pad=20)
    plt.ylabel(ylabel, fontsize=12)
    plt.xlabel("Test Files", fontsize=12)
    plt.xticks(rotation=45, ha="right", fontsize=10)
    plt.yticks(fontsize=10)
    plt.legend(fontsize=11)
    plt.grid(True, linestyle=":", alpha=0.7)
    plt.tight_layout()

    out_path = base_dir / "pass_fail_comparison.png"
    plt.savefig(out_path, dpi=300)
    plt.close()
    print(f"📈 {out_path.name} 생성 완료")


# === 6. 그래프 생성 ===
print("\n--- 그래프 생성 시작 ---")
plot_line("avg_duration_ms", "Average Request Duration (ms)", "Time (ms)")
plot_line("p95_duration_ms", "95th Percentile Duration (ms)", "Time (ms)", "darkorange")
plot_line("req_rate", "Request Rate (Requests/Second)", "req/s", "forestgreen")
plot_line("avg_ttfb_ms", "Average Time To First Byte (ms) - Backend Time", "Time (ms)", "purple")

plot_comparison(
    columns=["pass_count", "fail_count"],
    title="Comparison of Successful vs. Failed Requests (Total)",
    ylabel="Count",
    colors=["royalblue", "crimson"],
    markers=["o", "X"]
)

print("\n🎯 완료: 선 그래프 5개 + 통합 비교 그래프 1개 + 엑셀 1개 생성됨.")
