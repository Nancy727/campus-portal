// Result-day spike test (HTTP): ramps to 500 virtual students hitting the portal.
//   k6 run -e BASE_URL=http://<ec2-dns> loadtest/result_day.js
//   k6 run -e BASE_URL=http://<ec2-dns> -e NO_BYPASS=1 loadtest/result_day.js   (shows the rate limiter's 429s)
import http from 'k6/http';
import { check, sleep } from 'k6';
import { Counter } from 'k6/metrics';

const BASE = __ENV.BASE_URL || 'http://localhost';
const PEAK = Number(__ENV.PEAK || 500);
const headers = __ENV.NO_BYPASS ? {} : { 'X-Loadtest': 'campus-k6' };
const rateLimited = new Counter('rate_limited_429');

export const options = {
  scenarios: {
    result_day: {
      executor: 'ramping-vus',
      startVUs: 0,
      stages: [
        { duration: '30s', target: Math.round(PEAK / 5) }, // students wake up
        { duration: '30s', target: PEAK },                  // results published: spike
        { duration: '2m', target: PEAK },                   // sustained peak
        { duration: '30s', target: 0 },
      ],
      gracefulRampDown: '10s',
    },
  },
  thresholds: {
    http_req_failed: ['rate<0.01'],
    'http_req_duration{name:portal}': ['p(95)<800'],
  },
};

export default function () {
  const page = http.get(`${BASE}/`, { headers, tags: { name: 'portal' } });
  check(page, { 'portal 200': (r) => r.status === 200 });
  if (page.status === 429) rateLimited.add(1);

  const health = http.get(`${BASE}/_stcore/health`, { headers, tags: { name: 'health' } });
  check(health, { 'app healthy': (r) => r.status === 200 });

  sleep(1 + Math.random() * 2); // think time
}
