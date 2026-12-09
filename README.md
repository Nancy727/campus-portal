<div align="center">

# 🎓 Campus Portal

**A self-healing, zero-downtime results platform built to survive result day.**

Students check semester results and pre-order canteen food. Behind the portal, the platform deploys with zero downtime, blocks vulnerable images before release, and recovers from failures on its own.

![AWS](https://img.shields.io/badge/AWS-EC2%20%7C%20VPC%20%7C%20CloudFormation-FF9900?logo=amazonaws&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![Jenkins](https://img.shields.io/badge/Jenkins-CI%2FCD-D24939?logo=jenkins&logoColor=white)
![Trivy](https://img.shields.io/badge/Trivy-DevSecOps-1904DA?logo=aqua&logoColor=white)
![Prometheus](https://img.shields.io/badge/Prometheus-Metrics-E6522C?logo=prometheus&logoColor=white)
![Grafana](https://img.shields.io/badge/Grafana-Dashboards%20%26%20Alerts-F46800?logo=grafana&logoColor=white)
![k6](https://img.shields.io/badge/k6-Load%20Testing-7D64FF?logo=k6&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-App-FF4B4B?logo=streamlit&logoColor=white)

[Problem](#-the-problem) · [Architecture](#-architecture) · [Quick start](#-quick-start-local) · [Deploy to AWS](#%EF%B8%8F-deploy-to-aws) · [CI/CD](#-cicd-pipeline) · [Observability](#-observability--self-healing) · [Benchmarks](#-benchmarks) · [Runbook](#-runbook)

</div>

---

## 📌 The problem

On result day, every student in a college opens the portal within the same few minutes. Typical college portals:

- **slow down or crash** under the spike, because every request hits the database;
- **go offline during fixes**, because deploying means stopping the server;
- **stay down until someone notices**, because nothing watches them;
- **ship with known vulnerabilities**, because nothing scans the image.

Campus Portal fixes each of these with standard DevOps practice: infrastructure as code, a cache in front of the database, blue-green releases, a security gate in CI, and alert-driven self-healing. It is measured with load tests, not assumed.

## ✨ Features

### Application
| Module | Capabilities |
|---|---|
| **Results** (core) | Lookup by roll and registration number · SGPA, percentage, credits, per-subject grades · PASS/BACKLOG status · downloadable PDF marksheet |
| **Canteen pre-order** | Menu with categories · cart and pickup slot · order number · live order tracking (Placed → Preparing → Ready → Picked up) |
| **Admin console** | One-switch publishing so every student sees results at the same moment · validated CSV bulk import with preview · canteen order board · live stats and cache controls |

### Platform
| Capability | Implementation |
|---|---|
| Infrastructure as code | CloudFormation: VPC, IGW, public subnet, route table, security group, EC2 (IMDSv2 enforced, encrypted gp3 EBS) |
| Zero-downtime releases | Blue-green on Nginx with health-gated cut-over and **automatic rollback** |
| Shift-left security | Trivy image scan as a **blocking gate** on CRITICAL CVEs, plus a Trivy IaC scan of the CloudFormation template |
| Spike protection | Redis read-through cache, negative caching for invalid lookups, Nginx per-IP rate limiting |
| Observability | Prometheus (app, host), a provisioned Grafana dashboard, Grafana-managed alert rules |
| Self-healing | Grafana alert → webhook → Jenkins job → restart or redeploy of the last known-good image |
| Performance validation | k6 scenarios for the result-day spike, real browser lookups and the canteen lunch rush |
| Hardened images | Multi-stage build, slim base, non-root user, built-in `HEALTHCHECK` |

## 🏗 Architecture

```mermaid
flowchart LR
  dev([Developer]) -->|git push| gh[(GitHub)]
  gh -->|webhook| jenkins

  subgraph aws[AWS · VPC 10.20.0.0/16]
    subgraph subnet[Public subnet 10.20.1.0/24]
      subgraph ec2[EC2 · Docker host]
        nginx[Nginx<br/>rate limit · blue/green switch]
        blue[app_blue<br/>Streamlit]
        green[app_green<br/>Streamlit]
        redis[(Redis<br/>cache)]
        pg[(PostgreSQL)]
        jenkins[Jenkins<br/>+ Trivy]
        prom[Prometheus]
        graf[Grafana<br/>dashboards · alerts]
        node[node-exporter]
      end
    end
  end

  users([Students]) -->|HTTP :80| nginx
  nginx -->|live colour| blue
  nginx -.->|idle colour| green
  blue & green --> redis --> pg
  prom -->|scrape :8000| blue & green
  prom --> node
  graf --> prom
  graf -->|alert webhook| jenkins
  jenkins -->|build · scan · deploy · heal| blue & green
```

### Request path on result day

1. A student opens the portal. Nginx enforces the per-IP rate limit and proxies to the **live colour**.
2. The app checks **Redis** first (`result:{roll}:{reg}`). On a miss it queries **PostgreSQL**, then caches the result for 1 h (or for 60 s if nothing was found).
3. Each lookup records latency and cache source (`cache` / `db`) to Prometheus, so cache effectiveness shows up on the dashboard.

### Design decisions

| Decision | Rationale |
|---|---|
| Single EC2 host, no ALB or NAT gateway | Keeps the demo environment around ₹2–3/hour. Blue-green on Nginx gives the same zero-downtime property as ALB target-group switching. |
| Blue-green rather than rolling | Instant cut-over and instant rollback, and the previous colour stays available until the new one is proven healthy. |
| Grafana alerting rather than Alertmanager | One component fewer. Grafana evaluates rules against Prometheus and calls the Jenkins webhook directly. |
| Read-through cache with negative caching | Result data is read-heavy and changes only on publish, so cache invalidation is explicit (on upload or publish). |
| Metrics on a side port (`:8000`) | Streamlit has no custom routes, so `prometheus_client` serves `/metrics` from the same process. |
| Health = Streamlit and database | `python -m core.healthcheck` fails if either is down. Redis is treated as optional: the app degrades to the database. |

## 🧰 Tech stack

| Layer | Technology |
|---|---|
| Application | Python 3.12, Streamlit, fpdf2 |
| Data | PostgreSQL 16, Redis 7 |
| Edge | Nginx 1.27 |
| Containers | Docker, Docker Compose |
| Cloud | AWS EC2, VPC, Security Groups, SSM Parameter Store (AMI lookup) |
| Infrastructure as code | AWS CloudFormation |
| CI/CD | Jenkins (declarative pipelines), Generic Webhook Trigger |
| Security | Trivy (image and IaC scanning) |
| Observability | Prometheus, node-exporter, Grafana |
| Performance testing | k6 (HTTP and browser modules) |

## 📂 Repository layout

```text
.
├── app/                       # Streamlit application
│   ├── main.py                #   entry point and navigation
│   ├── views/                 #   results, canteen and admin pages
│   ├── core/                  #   db pool, cache, metrics, results logic, PDF, UI kit, healthcheck
│   ├── sample_data/           #   demo results (300 students)
│   └── Dockerfile             #   multi-stage, non-root, HEALTHCHECK
├── nginx/                     # Reverse proxy: rate limiting, websocket proxying, blue/green switch.sh
├── deploy/
│   ├── deploy.sh              # Blue-green deploy with health gate and automatic rollback
│   └── selfheal.sh            # Restart, then fall back to redeploying the last good image
├── jenkins/                   # Jenkins image (Docker CLI and Trivy), plugins, self-heal pipeline
├── Jenkinsfile                # Main CI/CD pipeline
├── infra/campus-portal.yml    # CloudFormation stack
├── monitoring/                # Prometheus config, Grafana datasource, dashboard and alert rules
├── loadtest/                  # k6 scenarios and test data
├── scripts/                   # AWS deploy/teardown, zero-downtime probe, chaos test, data generator
├── docker-compose.yml         # Platform services (profiles: local, ci)
└── .env.example               # Configuration template
```

## 🚀 Quick start (local)

**Prerequisites:** Docker Desktop (or Docker Engine with Compose v2).

```bash
git clone https://github.com/Nancy727/campus-portal.git
cd campus-portal
cp .env.example .env            # Windows: copy .env.example .env, then change the passwords
docker compose --profile local up -d --build
```

| Service | URL | Credentials |
|---|---|---|
| Portal | http://localhost | none |
| Admin console | http://localhost/admin | `ADMIN_PASSWORD` |
| Grafana | http://localhost:3000 | `admin` / `GRAFANA_PASSWORD` |
| Prometheus | http://localhost:9090 | none |

Then:
1. Sign in to **Admin** → **Results** → switch on **Results are live**.
2. On the portal, look up roll `1`, registration `12300001`. All 300 demo students are listed in `loadtest/students.json`.

Stop with `docker compose --profile local down` (add `-v` to wipe data).

### Configuration

| Variable | Default | Purpose |
|---|---|---|
| `DB_PASSWORD` / `DATABASE_URL` | none | PostgreSQL credentials and DSN |
| `REDIS_URL` | `redis://redis:6379/0` | Cache endpoint |
| `ADMIN_PASSWORD` | none | Admin console password |
| `GRAFANA_PASSWORD` | none | Grafana admin password |
| `CACHE_ENABLED` | `true` | Turns the Redis cache on or off (for cache vs no-cache benchmarks) |
| `SEED_SAMPLE_DATA` | `true` | Loads demo results on first boot if the table is empty |

## ☁️ Deploy to AWS

**Prerequisites:** AWS CLI v2 configured (`aws configure`), an EC2 key pair in the target region, and this repository on GitHub. The repository must be **public**, because the host clones it at boot.

```powershell
.\scripts\deploy-aws.ps1 -KeyName <ec2-key-pair> -GitRepoUrl https://github.com/<user>/campus-portal.git
```


The script detects your public IP and asks for the database, admin and Grafana passwords. CloudFormation then creates the stack and prints its outputs (Portal, Jenkins, Grafana and Prometheus URLs, plus the SSH command).

**What the stack provisions**

| Resource | Configuration |
|---|---|
| VPC | `10.20.0.0/16`, DNS support and hostnames enabled |
| Subnet | Public `10.20.1.0/24` in the first AZ, routed through an Internet Gateway |
| Security group | `80` open to the internet; `22`, `8080`, `3000`, `9090` restricted to **your IP only** |
| EC2 | Amazon Linux 2023 (latest AMI from SSM), `t3.small` by default, IMDSv2 required, 20 GB encrypted gp3, 2 GB swap |
| Bootstrap (UserData) | Installs Docker, Compose and Buildx, clones the repo, writes `.env` (mode 600), starts the platform with `docker compose --profile ci up -d --build` |

Bootstrap takes about 5–8 minutes after the stack completes. To follow it:

```bash
ssh -i <key>.pem ec2-user@<public-dns>
sudo tail -f /var/log/campus-bootstrap.log     # ends with "BOOTSTRAP DONE"
```

**Teardown.** Delete the stack after every session to stop billing:

```powershell
.\scripts\teardown-aws.ps1
```

## 🔁 CI/CD pipeline

```mermaid
flowchart LR
  A[Checkout] --> B[Build image] --> C{Trivy image scan<br/>CRITICAL?}
  C -- found --> X[❌ Fail build<br/>nothing deployed]
  C -- clean --> D[Trivy IaC scan<br/>report]
  D --> E[Push to Docker Hub]
  E --> F[Start idle colour] --> G{Health check}
  G -- fail --> R[↩️ Remove new container<br/>old colour keeps serving]
  G -- pass --> H[Switch Nginx] --> I[Drain and stop old colour] --> J[Smoke test]
```

| Stage | What it does | Fails the build when |
|---|---|---|
| Build image | Multi-stage Docker build of `app/`, tagged with the build number | Build errors |
| Trivy: image scan | Writes a HIGH/CRITICAL report as an artifact, then gates on fixable CRITICAL CVEs | Any fixable CRITICAL CVE |
| Trivy: IaC scan | Scans `infra/` for misconfigurations, report archived | Never (report only; public `:80` is intentional) |
| Push | Tags and pushes `<user>/campus-portal:<build>` (skip with `SKIP_PUSH=true`) | Registry or auth errors |
| Blue-green deploy | `deploy/deploy.sh`: start idle colour → health gate → `switch.sh` → drain → stop old | The health check fails (auto-rollback) |
| Smoke test | `curl` through Nginx on the Docker network | Non-2xx response |

### Jenkins setup (one time)

1. Open the Jenkins URL. Unlock it with `docker exec campus-jenkins cat /var/jenkins_home/secrets/initialAdminPassword` and create an admin user. The required plugins are already baked into the image.
2. **Credentials** → add *Username with password*, ID `dockerhub`, using a Docker Hub access token. Alternatively, set the global environment variable `SKIP_PUSH=true`.
3. **Pipeline `campus-portal`**: *Pipeline script from SCM* → this repo → `Jenkinsfile`. Enable *GitHub hook trigger for GITScm polling*.
4. **Pipeline `campus-selfheal`**: same repo → `jenkins/selfheal.Jenkinsfile`. **Run it once by hand** to register the webhook trigger.
5. Optional: add a GitHub webhook pointing at `http://<jenkins>/github-webhook/`. Port 8080 only allows your IP, so either allow GitHub's hook ranges or trigger builds by hand.

## 📈 Observability & self-healing

**Dashboard.** *Campus Portal – Result Day* is provisioned automatically in Grafana. It shows:
- app availability and the live colour/version
- result lookups per second, split by `cache` and `db`, and the cache hit ratio
- lookup latency at p50, p95 and p99
- found vs not-found lookups, orders per minute and admin actions
- EC2 CPU, memory and network (node-exporter)

**Application metrics** (`:8000/metrics`)

| Metric | Type | Labels |
|---|---|---|
| `campus_result_lookups_total` | Counter | `outcome`, `source` |
| `campus_result_lookup_seconds` | Histogram | `source` |
| `campus_orders_placed_total` | Counter | none |
| `campus_order_value_rupees_total` | Counter | none |
| `campus_admin_actions_total` | Counter | `action` |
| `campus_app_info` | Gauge | `color`, `version` |

**Alert rules** (Grafana-managed, provisioned from `monitoring/grafana/provisioning/alerting/`)

| Alert | Condition | For | Severity |
|---|---|---|---|
| App down | `sum(up{job="campus-app"}) < 1` | 30 s | critical |
| Slow lookups | p95 `campus_result_lookup_seconds` > 500 ms | 1 m | warning |
| High CPU | host CPU > 80 % | 2 m | warning |

**Self-healing flow**

```mermaid
sequenceDiagram
  participant P as Prometheus
  participant G as Grafana
  participant J as Jenkins (campus-selfheal)
  participant D as Docker host
  P->>G: up{job="campus-app"} = 0
  G->>G: rule pending for 30 s, then firing
  G->>J: POST /generic-webhook-trigger/invoke?token=…
  J->>D: healthcheck on the live colour
  alt container exists
    J->>D: docker restart, poll health (≤ 60 s)
  end
  alt still unhealthy
    J->>D: deploy.sh <last_good_image>
  end
  J->>J: append recovery time to mttr.log
```

## 🔐 Security

- **Supply chain:** every image is scanned by Trivy before it can be deployed, and fixable CRITICAL CVEs block the release. Scan reports are archived on each build.
- **Image hardening:** multi-stage build, `python:3.12-slim` base, non-root UID `10001`, no build tooling in the runtime layer.
- **Network:** only port 80 is public. SSH, Jenkins, Grafana and Prometheus are restricted to the operator's IP in the security group.
- **Host:** IMDSv2 required, encrypted root volume, secrets written to a `600` `.env` that is never committed (`.gitignore`).
- **Application:** admin password compared in constant time (`hmac.compare_digest`), parameterised SQL everywhere, all user-supplied text HTML-escaped, per-IP rate limiting at the edge.

## 🧪 Load testing

| Scenario | Command | What it models |
|---|---|---|
| Result-day spike | `k6 run -e BASE_URL=http://<host> loadtest/result_day.js` | Ramp to 500 VUs, 2 min sustained peak |
| Real lookups | `k6 run -e BASE_URL=http://<host> -e VUS=20 loadtest/result_lookup_browser.js` | Headless Chromium fills the form and waits for the marksheet |
| Rate limiter | `k6 run -e BASE_URL=http://<host> -e NO_BYPASS=1 loadtest/result_day.js` | All VUs from one IP, so 429s are expected |
| Lunch rush | `k6 run -e BASE_URL=http://<host> loadtest/lunch_rush.js` | 200 VUs on the canteen page |

> Load tests send `X-Loadtest: campus-k6` so that single-IP traffic isn't throttled. Rotate this key in `nginx/nginx.conf` and the k6 scripts before any public exposure.

## 📊 Benchmarks

Measured on 9 December 2026 on a `t3.small` in `ap-south-1` (Mumbai), with the whole stack on one host (Jenkins, Grafana, Prometheus, PostgreSQL, Redis, Nginx, app).

### Measured

| Metric | Result | How it was measured |
|---|---|---|
| Load test (result-day page) | **200 concurrent users for 3 min 30 s: 31,362 requests, 0 failed (0.00 %)** | `k6 run -e PEAK=200 loadtest/result_day.js` |
| Response time under that load | **avg 2.0 ms · p95 3.6 ms · max 38.7 ms** | k6 `http_req_duration` |
| Throughput | **≈148 requests/s** (≈74 iterations/s) | k6 `http_reqs` |
| Blue-green release | **16 s** from start to green live (health-gated, includes a 10 s drain of blue); first deploy 5 s | Jenkins build #3 / `deploys.log` |
| Self-healing (MTTR) | **≈76 s** from `docker stop` of the live app to HTTP 200 again, with no human involved; the restart itself took **5 s** | Grafana "App down" alert → webhook → `campus-selfheal` #4, `mttr.log` |
| Security gate | Build #1 **blocked**: CRITICAL heap-overflow CVEs in `pillow 11.3.0` (a Streamlit dependency). Patched to `13.0.0`, build #2 passed with **0 fixable CRITICAL CVEs** | Trivy image scan stage |

**Caveats.** k6 ran on the EC2 host itself, so the numbers measure Nginx, the app and the cache, not internet latency, and k6 shared the 2 vCPUs with the stack. The MTTR is mostly detection time: the alert needs 30 s of `up == 0`, evaluated every 20 s.

### Not yet measured

| Metric | Method |
|---|---|
| Failed requests during a release under traffic | `scripts/zero-downtime-check.ps1` while a build runs |
| Result lookup p95, Redis cache on vs off | `result_lookup_browser.js` with `CACHE_ENABLED` false vs true |
| Page p95 at 500 users | `result_day.js` from a separate machine |
| Manual deploy time and manual MTTR (baselines) | timed by hand; `scripts/chaos-test.sh --manual` |

### Issues found while deploying

| Problem | Fix |
|---|---|
| Trivy install script pointed at `v0.57.1`, whose GitHub release no longer exists (Trivy's March 2026 incident) | Copy Trivy from the pinned official image `aquasec/trivy:0.69.3` |
| Grafana crash-looped: alert interval `15s` is not a multiple of its 10 s scheduler | Interval set to `20s` |
| Prometheus showed a healthy app as down after every deploy: metrics only started on the first visit | `app/run.py` starts the metrics server with the process |

## 📖 Runbook

| Situation | Action |
|---|---|
| Which colour is live? | `docker exec campus-nginx cat /etc/nginx/upstream/color` |
| Manual rollback | `docker start app_<old>` and wait for it to be healthy, then `docker exec campus-nginx /switch.sh <old>` |
| Redeploy a specific build | `bash deploy/deploy.sh campus-portal:<build>` (from the Jenkins container) |
| Deploy and recovery history | `docker exec campus-jenkins cat /var/jenkins_home/campus-state/{deploys,mttr}.log` |
| Chaos test | `bash scripts/chaos-test.sh` on the host (kills and removes the live container) |
| Clear the result cache | Admin → System → *Clear result cache*, or `docker exec campus-redis redis-cli --scan --pattern 'result:*' \| xargs docker exec -i campus-redis redis-cli del` |
| App logs | `docker logs -f app_$(docker exec campus-nginx cat /etc/nginx/upstream/color)` |

### Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Portal shows *"We're having a little trouble"* | PostgreSQL unreachable | `docker ps`, `docker logs campus-db`, and check `DATABASE_URL` in `.env` |
| Blank page or endless "Connecting" | Websocket not proxied | Make sure requests go through Nginx (`/_stcore/stream` upgrade headers) |
| `502 Bad Gateway` right after boot | No colour deployed yet on EC2 | Run the `campus-portal` pipeline once |
| Pipeline fails at Trivy | A fixable CRITICAL CVE in the image | Read `trivy-image.txt`, bump the base image or the dependency |
| Self-heal never fires | Webhook trigger not registered | Run `campus-selfheal` manually once, and check Grafana → Alerting → Contact points |
| HTTP 429 in the browser | Per-IP rate limit hit | Expected behaviour; tune `rate` and `burst` in `nginx/nginx.conf` |

## ⚠️ Known limitations

- **Single host:** blue-green protects against bad releases, not host failure. The production path is an ALB with an Auto Scaling group across two AZs, RDS Multi-AZ and ElastiCache.
- **Jenkins on the workload host** with the Docker socket mounted is acceptable for a demo but not for production. Use dedicated build agents.
- **Live colour state** lives in the Nginx container. Recreating it resets the routing until the next deploy.
- **Streamlit websockets:** open sessions reconnect to the new colour after a switch (about 1 s). New page loads are unaffected.

## 🗺 Roadmap

- [ ] HTTPS via ACM and an Application Load Balancer, with a custom domain on Route 53
- [ ] Move the database to RDS and the cache to ElastiCache, with the app in private subnets
- [ ] Secrets in AWS Secrets Manager instead of `.env`
- [ ] Image signing (cosign) and SBOM generation (Trivy `--format cyclonedx`)
- [ ] Alert notifications to Telegram or Slack alongside self-healing
- [ ] Pipeline stage for automated k6 smoke tests with thresholds

## 👤 Author

**Nancy ** · [GitHub](https://github.com/Nancy727) · [LinkedIn](https://www.linkedin.com/in/&lt;your-profile&gt;)

If you found this project useful, consider giving it a ⭐.
