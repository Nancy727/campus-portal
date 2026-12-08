# 🎓 Campus Portal: result-day-ready, self-healing, on AWS

A college portal where **students check semester results** (main feature) and **pre-order canteen food** (second module), running on a DevOps platform built to survive the result-day traffic spike:

- **CloudFormation**: VPC, subnet, security group and EC2, created and deleted with one command
- **Jenkins**: build → **Trivy** security gate → push → **blue-green deploy** → automatic rollback
- **Prometheus + Grafana**: live dashboards and alerts that trigger **self-healing**
- **k6**: result-day and lunch-rush load tests that produce the numbers for your CV

## Architecture

```mermaid
flowchart LR
  dev[Developer] -->|git push| gh[GitHub]
  gh -->|webhook| jenkins
  subgraph AWS VPC 10.20.0.0/16 - public subnet
    subgraph EC2 host - Docker
      nginx[Nginx\nrate limit + blue/green switch]
      blue[app_blue\nStreamlit]
      green[app_green\nStreamlit]
      pg[(PostgreSQL)]
      redis[(Redis cache)]
      jenkins[Jenkins + Trivy]
      prom[Prometheus]
      graf[Grafana\ndashboards + alerts]
      node[node-exporter]
    end
  end
  students((Students)) -->|HTTP :80| nginx
  nginx --> blue & green
  blue & green --> redis --> pg
  prom -->|scrape :8000| blue & green
  prom --> node
  graf --> prom
  graf -->|alert webhook| jenkins
  jenkins -->|docker build / run / switch| blue & green
```

## Features

| Students | Exam cell / canteen staff (Admin) | Platform |
|---|---|---|
| Result lookup by roll + registration number | One switch publishes results for everyone at once | Blue-green, zero-downtime deploys |
| SGPA, percentage, grade chips, PASS/BACKLOG badge | CSV upload with validation and preview | Automatic rollback if the health check fails |
| Download PDF marksheet | Live stats: students, pass rate, orders, revenue | Trivy image gate and IaC scan |
| Canteen menu, cart, pickup slot, order number | Order board: Placed → Preparing → Ready → Picked up | Redis cache and Nginx rate limit for the spike |
| Track order status | Clear cache, see live colour/version | Grafana alerts → Jenkins self-heal |

## Project structure

```
app/                     Streamlit app (main.py, views/, core/), Dockerfile, sample data
nginx/                   Nginx image: rate limiting, websocket proxy, blue/green switch.sh
deploy/                  deploy.sh (blue-green + rollback), selfheal.sh
jenkins/                 Jenkins image (Docker CLI + Trivy), plugins, self-heal pipeline
Jenkinsfile              Main CI/CD pipeline
infra/campus-portal.yml  CloudFormation: VPC, IGW, subnet, routes, SG, EC2 (IMDSv2, encrypted EBS)
monitoring/              Prometheus config, Grafana datasource, dashboard and alert rules
loadtest/                k6: result_day.js, result_lookup_browser.js, lunch_rush.js
scripts/                 deploy-aws.ps1, teardown-aws.ps1, zero-downtime-check.ps1, chaos-test.sh
```

---

## 1. Run it locally (Docker Desktop)

```powershell
copy .env.example .env          # then edit the passwords
docker compose --profile local up -d --build
```

- Portal: http://localhost (via Nginx), or http://localhost:8501 (direct)
- Admin: http://localhost/admin → sign in with `ADMIN_PASSWORD` → **Results** tab → switch **Results are live** on
- Try roll **1**, reg **12300001** (300 demo students are loaded; see `loadtest/students.json`)
- Grafana: http://localhost:3000 (admin / `GRAFANA_PASSWORD`) → *Campus Portal - Result Day*
- Prometheus: http://localhost:9090

To run without Docker for UI work: `docker compose up -d db redis`, then in `app/`:
`pip install -r requirements.txt`, `$env:DATABASE_URL="postgresql://campus:<pw>@localhost:5432/campus"` (expose port 5432 first), `streamlit run main.py`.

## 2. Push to GitHub

The EC2 host clones the repo at boot, so make it **public** (or change UserData to use a token).
In VS Code: *Source Control → Publish to GitHub → public*, or:

```powershell
git init; git add .; git commit -m "Campus portal"
git branch -M main
git remote add origin https://github.com/<you>/campus-portal.git
git push -u origin main
```

## 3. Deploy to AWS

Prerequisites: AWS CLI v2 (`aws configure`), and an EC2 key pair in your region (EC2 console → Key pairs → Create).

```powershell
.\scripts\deploy-aws.ps1 -KeyName <your-key> -GitRepoUrl https://github.com/<you>/campus-portal.git
```

The script prints the Portal, Jenkins, Grafana and Prometheus URLs. Wait about 5-8 minutes for the host to build the containers (`ssh` in and run `tail -f /var/log/campus-bootstrap.log`).

> 💸 **Cost:** a t3.small plus a public IPv4 address costs a few rupees an hour. There's no NAT gateway or load balancer. **Run `.\scripts\teardown-aws.ps1` after every session.**

## 4. Set up Jenkins (once)

1. Open `JenkinsUrl`. Get the unlock password with `ssh` → `docker exec campus-jenkins cat /var/jenkins_home/secrets/initialAdminPassword`. Choose *Install suggested plugins* (the needed ones are pre-installed) and create your user.
2. *Manage Jenkins → Credentials → Global → Add*: **Username with password**, ID `dockerhub`, your Docker Hub username and an access token. (No Docker Hub account? Add the global environment variable `SKIP_PUSH=true`.)
3. *New Item → Pipeline* `campus-portal` → *Pipeline script from SCM* → Git → your repo URL, branch `main`, script path `Jenkinsfile`. Tick **GitHub hook trigger for GITScm polling**.
4. *New Item → Pipeline* `campus-selfheal` → same repo, script path `jenkins/selfheal.Jenkinsfile`. **Build it once by hand** so the webhook trigger registers.
5. GitHub repo → *Settings → Webhooks → Add*: `http://<JenkinsUrl>/github-webhook/`, content type JSON. Because the Jenkins port only allows your IP, either add GitHub's hook IP ranges to the security group or just press *Build Now* after pushing.
6. Run `campus-portal` once. Blue goes live, and every later push deploys to the other colour.

## 5. Measure the numbers for your CV

| Metric | How |
|---|---|
| **Deploy time** | Jenkins stage timings, or `/var/jenkins_home/campus-state/deploys.log` in the Jenkins container. Compare with doing it by hand (ssh, build, stop, run). |
| **Failed requests during deploy** | Run `.\scripts\zero-downtime-check.ps1 -Url http://<ec2-dns>`, trigger a build, Ctrl+C when done. |
| **Rollback** | Push a commit that breaks the app (e.g. wrong `DATABASE_URL` default). The health check fails, traffic stays on the old colour, and the build goes red. |
| **MTTR, self-heal vs manual** | SSH in and run `bash scripts/chaos-test.sh`. For the manual baseline, pause the *App down* alert in Grafana and run `bash scripts/chaos-test.sh --manual`. History is in `campus-state/mttr.log`. |
| **Result-day load** | `k6 run -e BASE_URL=http://<ec2-dns> loadtest/result_day.js` → p95 latency and error rate at 500 VUs |
| **Real lookups, cache vs no cache** | `k6 run -e BASE_URL=... -e VUS=20 loadtest/result_lookup_browser.js`, once with `CACHE_ENABLED=true` and once with `false` (edit `.env` on the host, redeploy). Grafana shows p95 by source. |
| **Rate limiter** | `k6 run -e BASE_URL=... -e NO_BYPASS=1 loadtest/result_day.js` → `rate_limited_429` count |
| **CVEs / image size** | `trivy-image.txt` artifact and `docker images`. Compare a single-stage `python:3.12` build with this multi-stage slim one. |

Example CV bullet (fill in your measured numbers):

> Built a result-day-ready campus portal (Streamlit, PostgreSQL, Redis) on AWS EC2 in a CloudFormation-provisioned VPC, with a Jenkins blue-green pipeline, Trivy security gates and Prometheus/Grafana self-healing. It sustained **X** concurrent users at **Y ms** p95 with **0** failed requests during live deploys, and cut MTTR from **A min** to **B s**.

## Notes and limits

- Streamlit keeps a websocket per browser tab. During a blue-green switch, open tabs reconnect to the new colour automatically (about 1 s). New page loads never fail.
- Nginx's state (live colour) resets if the nginx container is recreated. Run the pipeline again to set it.
- Jenkins runs as root with the Docker socket mounted. That's fine for a demo host, but a production setup would use a separate build agent.
- `X-Loadtest: campus-k6` bypasses the rate limiter for load tests. Change the key in `nginx/nginx.conf` and the k6 scripts before a public demo.
