import http from 'k6/http';
import { sleep } from 'k6';

export const options = {
  stages: [
    { duration: '10s', target: 100 },   // 100명까지 증가
    { duration: '10s', target: 10000 },    // 300명 유지
    { duration: '30s', target: 0 },     // 종료
  ],
  thresholds: {
    http_req_failed: ['rate<0.01'], // 실패율 < 1%
    http_req_duration: ['p(95)<500'], // 95% < 500ms
  },
};

export default function () {
http.get('http://192.168.0.207:7777/api/v1/hello', { tags: { ip: 'v4' } });
//  sleep(1);
}

//K6_PROMETHEUS_RW_SERVER_URL=https://prometheus.clyde0813.store/api/v1/write k6 run --out experimental-prometheus-rw loadtest.js