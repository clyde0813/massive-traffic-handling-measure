import http from 'k6/http';
import { check } from 'k6';

// Bash 스크립트에서 설정된 TARGET_VUS 환경 변수를 읽어옵니다.
// 설정되지 않은 경우 안전을 위해 기본값 300을 사용합니다.
var target = parseInt(__ENV.TARGET_VUS || '300', 10);

export const options = {
  // stages의 target 값을 동적으로 설정합니다.
  stages: [
    { duration: '30s', target: target },
    { duration: '60s', target: target },
    { duration: '10s', target: 0 },
  ],
  thresholds: {
    http_req_failed: ['rate<0.01'],    // 실패율 1% 미만
    http_req_duration: ['p(95)<500'],  // 95% 응답 시간 < 500ms
  },
  // 테스트 결과를 시각적으로 구분하기 위해 태그에 target VUs 값을 추가합니다.
  tags: {
      target_vus: String(target),
  }
};

export default function () {
  // TARGET_IP와 TARGET_PORT는 Bash 스크립트에서 설정된 값을 사용하거나,
  // 여기에서 직접 URL을 지정할 수 있습니다.
  const res = http.get('http://192.168.0.201:30777/api/v1/hello');

  check(res, {
    'status is 200': (r) => r.status === 200,
  });
}