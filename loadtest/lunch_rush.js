// Canteen lunch-rush test: 200 students opening the canteen page between 12:30 and 1:00.
//   k6 run -e BASE_URL=http://<ec2-dns> loadtest/lunch_rush.js
import http from 'k6/http';
import { check, sleep } from 'k6';

const BASE = __ENV.BASE_URL || 'http://localhost';
const headers = { 'X-Loadtest': 'campus-k6' };

export const options = {
  stages: [
    { duration: '30s', target: 200 },
    { duration: '2m', target: 200 },
    { duration: '20s', target: 0 },
  ],
  thresholds: { http_req_failed: ['rate<0.01'], http_req_duration: ['p(95)<800'] },
};

export default function () {
  const r = http.get(`${BASE}/canteen`, { headers, tags: { name: 'canteen' } });
  check(r, { 'canteen 200': (res) => res.status === 200 });
  sleep(2 + Math.random() * 3);
}
