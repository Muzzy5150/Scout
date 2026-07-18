# BuySellOS Deployment Guide (AWS)

End-to-end runbook for deploying the BuySellOS / CarDealership stack on AWS from a fresh account. Use this whenever you migrate AWS accounts, rebuild the EC2 instance, or need to remember how a piece of the deployment works.

- **Stack**: 5 Docker services (`main_scraper`, `admin_backend`, `calling_agent`, `car_agent_chatbot`, `react_frontend`)
- **Hosting**: single EC2 instance, images stored in ECR, deployed via GitHub Actions
- **TLS**: Let's Encrypt via certbot, terminated by host nginx
- **DNS**: Route 53 hosted zone for `buysellos.com`
- **Region used throughout**: `us-east-1` (change consistently if you move regions — see "Changing region")

---

## Table of contents

1. [Architecture overview](#1-architecture-overview)
2. [Initial AWS setup (from scratch)](#2-initial-aws-setup-from-scratch)
3. [ECR hardening: lifecycle policy + image scanning](#3-ecr-hardening-lifecycle-policy--image-scanning)
4. [GitHub Actions configuration](#4-github-actions-configuration)
5. [First deploy](#5-first-deploy)
6. [Day-to-day operations](#6-day-to-day-operations)
7. [Troubleshooting](#7-troubleshooting)
8. [Migrating to a new AWS account / region](#8-migrating-to-a-new-aws-account--region)
9. [Reference: file inventory](#9-reference-file-inventory)

---

## 1. Architecture overview

```
Internet
   │  443 (HTTPS) / 80 (redirect)
   ▼
Host nginx (EC2, /etc/nginx/sites-available/buysellos)
   │  proxy_pass 127.0.0.1:5173
   ▼
react_frontend container (port 80 inside, 5173 on host loopback)
   │  internal nginx proxies /api/admin → admin_backend:8001
   │                        /api/chatbot → car_agent_chatbot:5001
   ▼
docker network "app-network"
   ├── main_scraper (8000)        FastAPI + Selenium
   ├── admin_backend (8001)       FastAPI
   ├── car_agent_chatbot (5001)   Flask, SSE
   ├── calling_agent (5002)       Flask, Twilio + ElevenLabs
   └── react_frontend (80)        nginx + Vite build

External:
   - MongoDB Atlas (shared by all services)
   - OpenAI / ElevenLabs / Twilio APIs
   - Twilio webhook → https://buysellos.com/voice → calling_agent
```

Code-level architecture is documented in the top-level [README.md](../README.md).

---

## 2. Initial AWS setup (from scratch)

Do these steps in order. Region: `us-east-1`.

### 2.1 IAM user for GitHub Actions

1. AWS Console → **IAM → Users → Create user** → name `github-actions-deployer`. No console access.
2. **Attach policies directly**:
   - `AmazonEC2ContainerRegistryFullAccess`
3. After creation → **Security credentials → Create access key → Application running outside AWS**. Save the access key ID and secret somewhere safe — they only show once.

### 2.2 Create the five ECR repositories

AWS Console → **ECR → Private repositories → Create repository** (one per service, all in `us-east-1`):

- `main-scraper`
- `admin-backend`
- `calling-agent`
- `car-agent-chatbot`
- `react-frontend`

Note the **registry URI** at the top of any repo page: `<accountId>.dkr.ecr.us-east-1.amazonaws.com`. That value (no trailing slash, no repo name) is what goes into the `ECR_REGISTRY` GitHub secret and into `.env` on the EC2 box.

### 2.3 Allocate an Elastic IP

**EC2 → Elastic IPs → Allocate Elastic IP address**. Don't associate yet. Note the IP — this becomes your `EC2_HOST` and the target of your DNS A records.

### 2.4 Create an SSH key pair

**EC2 → Key Pairs → Create key pair**:
- Name: `buysellos-prod`
- Type: RSA
- Format: `.pem`

Download the `.pem`. On Windows, fix the permissions before SSH'ing:

```powershell
icacls "buysellos-prod.pem" /reset
icacls "buysellos-prod.pem" /inheritance:r
icacls "buysellos-prod.pem" /grant:r "$($env:USERNAME):(R)"
```

Verify with `icacls "buysellos-prod.pem"` — only your user with `(R)` should remain.

### 2.5 Launch the EC2 instance

**EC2 → Instances → Launch instance**:
- Name: `buysellos-prod`
- AMI: Ubuntu Server 22.04 LTS (x86_64)
- Instance type: `t3.medium` minimum (Selenium needs RAM), `t3.large` if OOM happens
- Key pair: `buysellos-prod`
- Network: default VPC, default subnet, auto-assign public IP **Yes**
- Security group → **Create new**, name `buysellos-sg`, inbound rules:

| Type  | Port | Source       | Why                                |
|-------|------|--------------|------------------------------------|
| SSH   | 22   | `0.0.0.0/0`  | GitHub Actions deploy step needs it (runner IPs change). Authentication is key-only, so this is acceptable. |
| HTTP  | 80   | `0.0.0.0/0`  | Required for certbot ACME challenge + redirect to 443 |
| HTTPS | 443  | `0.0.0.0/0`  | Public site                        |

- Storage: 30 GB gp3 (Docker images are large)

Launch.

After it's running: **Elastic IPs → select EIP → Actions → Associate** → pick the new instance.

### 2.6 Bootstrap the EC2 instance

SSH in from your laptop:

```powershell
ssh -i "buysellos-prod.pem" ubuntu@<elastic-ip>
```

Install everything:

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y ca-certificates curl gnupg unzip nginx certbot python3-certbot-nginx

# Docker
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker ubuntu

# AWS CLI v2
curl "https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip" -o awscliv2.zip
unzip awscliv2.zip && sudo ./aws/install && rm -rf aws awscliv2.zip

exit   # log out so docker group membership applies
```

Re-SSH in.

Configure AWS CLI on the box (so manual `docker pull` works):

```bash
aws configure
# Access key ID:     <same as IAM user from 2.1>
# Secret access key: <same>
# Region:            us-east-1
# Output:            json

aws sts get-caller-identity   # should print your account ID
```

### 2.7 Create the app directory and ship config files

On the EC2 box:

```bash
mkdir -p /home/ubuntu/myapp
```

From your laptop (PowerShell), copy the prod compose file and `.env`:

```powershell
cd D:\deployboys\fullstackautoshop\CarDealership
scp -i "aws_creds\buysellos-prod.pem" docker-compose.prod.yml ubuntu@<eip>:/home/ubuntu/myapp/docker-compose.yml
scp -i "aws_creds\buysellos-prod.pem" .env                    ubuntu@<eip>:/home/ubuntu/myapp/.env
```

Back on the EC2 box, append `ECR_REGISTRY` so `docker compose` can interpolate it:

```bash
cd /home/ubuntu/myapp
echo "ECR_REGISTRY=<accountId>.dkr.ecr.us-east-1.amazonaws.com" >> .env
grep ECR_REGISTRY .env
```

Verify ECR login works:

```bash
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin <accountId>.dkr.ecr.us-east-1.amazonaws.com
# Expect: Login Succeeded
```

> The ECR repos are still empty at this point. `docker compose up -d` won't work until GitHub Actions pushes images (step 4).

### 2.8 Route 53 DNS

1. **Route 53 → Hosted zones → Create hosted zone** → `buysellos.com`, public.
2. Copy the 4 nameservers from the NS record. Log into your domain registrar (GoDaddy / Namecheap / etc.) → change nameservers for `buysellos.com` to those 4. Save. Propagation: 5 min – a few hours.
3. Inside the hosted zone → **Create record**:
   - Name: (empty), Type: A, Value: `<Elastic IP>`, TTL: 300
   - Name: `www`, Type: A, Value: `<Elastic IP>`, TTL: 300
4. Verify:
   ```powershell
   nslookup buysellos.com 8.8.8.8
   nslookup www.buysellos.com 8.8.8.8
   ```
   Both must return the Elastic IP before continuing.

### 2.9 Host nginx + TLS

SSH in. Initial HTTP-only config (so certbot can do HTTP-01 challenge):

```bash
sudo tee /etc/nginx/sites-available/buysellos > /dev/null <<'EOF'
server {
    listen 80;
    server_name buysellos.com www.buysellos.com;

    location / {
        proxy_pass http://127.0.0.1:5173;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
EOF

sudo ln -sf /etc/nginx/sites-available/buysellos /etc/nginx/sites-enabled/buysellos
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```

Get the certificate (interactive; choose redirect HTTP → HTTPS):

```bash
sudo certbot --nginx -d buysellos.com -d www.buysellos.com
```

Edit the 443 server block certbot wrote to add SSE-friendly settings and (optionally) the Twilio webhook path:

```bash
sudo nano /etc/nginx/sites-available/buysellos
```

Inside the `server { listen 443 ssl ...}` block, the `location /` should be:

```nginx
    location / {
        proxy_pass http://127.0.0.1:5173;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        client_max_body_size 25m;
        proxy_buffering off;
        proxy_read_timeout 3600s;
    }
```

If you use Twilio voice, add this `location` block **above** `location /`:

```nginx
    location /voice/ {
        proxy_pass http://127.0.0.1:5002/;
        proxy_http_version 1.1;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
```

Save (Ctrl+O, Enter, Ctrl+X), then:

```bash
sudo nginx -t && sudo systemctl reload nginx
sudo certbot renew --dry-run   # confirm auto-renew works
```

If you added `/voice/`, update `.env` and restart the calling agent (see [6.2 Change an environment variable](#62-change-an-environment-variable)):

```bash
sed -i 's|^SERVER_URL=.*|SERVER_URL=https://buysellos.com/voice|' /home/ubuntu/myapp/.env
```

---

## 3. ECR hardening: lifecycle policy + image scanning

Run these once per account, right after the repos exist (section [2.2](#22-create-the-five-ecr-repositories)). They're idempotent — safe to re-run.

### 3.1 Lifecycle policy (auto-delete old images)

Without this, every push adds ~500 MB × 5 services per build to ECR forever. The policy keeps the last 10 commit-tagged images per repo (≈ 2 weeks of rollback history at typical cadence) and expires orphaned untagged layers after 1 day.

SSH into the EC2 box (it has AWS CLI configured):

```bash
ssh -i buysellos-prod.pem ubuntu@<eip>
```

Write the policy:

```bash
cat > /tmp/ecr-lifecycle.json <<'EOF'
{
  "rules": [
    {
      "rulePriority": 1,
      "description": "Keep last 10 commit-tagged images",
      "selection": {
        "tagStatus": "tagged",
        "tagPrefixList": ["commit-"],
        "countType": "imageCountMoreThan",
        "countNumber": 10
      },
      "action": { "type": "expire" }
    },
    {
      "rulePriority": 2,
      "description": "Expire untagged images after 1 day",
      "selection": {
        "tagStatus": "untagged",
        "countType": "sinceImagePushed",
        "countUnit": "days",
        "countNumber": 1
      },
      "action": { "type": "expire" }
    }
  ]
}
EOF
```

Apply to all 5 repos:

```bash
for repo in main-scraper admin-backend calling-agent car-agent-chatbot react-frontend; do
  echo "Applying policy to $repo..."
  aws ecr put-lifecycle-policy \
    --repository-name "$repo" \
    --lifecycle-policy-text file:///tmp/ecr-lifecycle.json \
    --region us-east-1
done
```

Verify:

```bash
for repo in main-scraper admin-backend calling-agent car-agent-chatbot react-frontend; do
  echo "=== $repo ==="
  aws ecr get-lifecycle-policy --repository-name "$repo" --region us-east-1 \
    --query 'lifecyclePolicyText' --output text
done
```

> Notes
> - `put-lifecycle-policy` overwrites the existing policy — no need to delete first if you're tweaking the count.
> - The policy starts mattering after ~10 deploys. Before that, no images match the expiration criteria.
> - `:latest` doesn't need its own rule. Every push moves `:latest` to a newer image; the old one keeps its `:commit-<sha>` tag and is governed by rule 1.
> - To preview what would be expired right now (without waiting for ECR's daily run): `aws ecr start-lifecycle-policy-preview --repository-name <repo> --region us-east-1` then `aws ecr get-lifecycle-policy-preview --repository-name <repo> --region us-east-1`.

### 3.2 Scan-on-push (free CVE scanning)

Enables AWS-native vulnerability scanning for every image pushed to ECR.

```bash
for repo in main-scraper admin-backend calling-agent car-agent-chatbot react-frontend; do
  echo "Enabling scan-on-push for $repo..."
  aws ecr put-image-scanning-configuration \
    --repository-name "$repo" \
    --image-scanning-configuration scanOnPush=true \
    --region us-east-1
done
```

Verify (each should print `{ "scanOnPush": true }`):

```bash
for repo in main-scraper admin-backend calling-agent car-agent-chatbot react-frontend; do
  echo "=== $repo ==="
  aws ecr describe-repositories --repository-names "$repo" --region us-east-1 \
    --query 'repositories[0].imageScanningConfiguration'
done
```

Scan existing images one time (only future pushes are auto-scanned):

```bash
for repo in main-scraper admin-backend calling-agent car-agent-chatbot react-frontend; do
  aws ecr start-image-scan \
    --repository-name "$repo" \
    --image-id imageTag=latest \
    --region us-east-1
done
```

Check findings:

```bash
aws ecr describe-image-scan-findings \
  --repository-name admin-backend \
  --image-id imageTag=latest \
  --region us-east-1 \
  --query 'imageScanFindings.findingSeverityCounts'
```

Or in the Console: **ECR → repository → Images → click image digest → Vulnerabilities tab**.

> Findings are basic (Clair-based, OS package CVEs only). For deeper scanning (application dependencies, secrets in images), enable **Amazon Inspector** at the account level later — it adds cost but is the right call for a production product.

---

## 4. GitHub Actions configuration

The workflow lives at [.github/workflows/deploy.yml](../.github/workflows/deploy.yml). It runs on every push to `master`:

1. Builds the 5 Docker images
2. Pushes them to ECR with both `:latest` and `:commit-<sha>` tags
3. SSHes into the EC2 instance, runs `docker pull` for each `:latest`, `docker compose down`, `docker compose up -d`, `docker image prune -f`

### 3.1 Required repository secrets

**GitHub repo → Settings → Secrets and variables → Actions → New repository secret**:

| Name | Value | Notes |
|---|---|---|
| `AWS_ACCESS_KEY_ID` | from IAM user 2.1 | |
| `AWS_SECRET_ACCESS_KEY` | from IAM user 2.1 | |
| `ECR_REGISTRY` | `<accountId>.dkr.ecr.us-east-1.amazonaws.com` | No `https://`, no trailing slash, no repo name |
| `DOMAIN_NAME` | `buysellos.com` | Baked into the frontend at build time as `VITE_API_BASE_URL=https://buysellos.com` |
| `EC2_HOST` | the Elastic IP | Not the public DNS — that name changes |
| `EC2_SSH_KEY` | entire contents of `buysellos-prod.pem` | Including the `-----BEGIN ...-----` / `-----END ...-----` lines, **LF line endings** |

> **`EC2_SSH_KEY` gotcha**: paste it from an editor that preserves LF line endings. Windows `\r\n` will break the SSH step. In VS Code: open the `.pem`, switch the bottom-right indicator to `LF`, save, then copy.

### 3.2 Region must match everywhere

If you change region, all three of these must line up:

- `aws-region:` in [.github/workflows/deploy.yml](../.github/workflows/deploy.yml)
- The `aws ecr get-login-password --region ...` line in the same workflow
- The region segment of `ECR_REGISTRY` secret
- The `aws configure` region on the EC2 box

---

## 5. First deploy

### 4.1 Trigger the workflow

```powershell
cd D:\deployboys\fullstackautoshop\CarDealership
git checkout master
git pull
git commit --allow-empty -m "chore: deploy"
git push origin master
```

### 4.2 Watch GitHub Actions

Repo → **Actions** → click the running job. Three step groups to watch:

1. **Configure AWS credentials** → fast. Failure means wrong AWS keys.
2. **Build and push all Docker images** → 10–15 min first time, ~3–5 min on subsequent runs (layer cache helps if you don't change requirements.txt).
3. **Deploy to EC2** → SSHes in and runs `docker compose up -d`.

### 4.3 Verify on the box while it runs

In parallel SSH session:

```bash
ssh -i buysellos-prod.pem ubuntu@<eip>
cd /home/ubuntu/myapp
docker compose ps
docker compose logs -f --tail=100
```

After the workflow finishes, all 5 services should show **Up**.

### 4.4 Verify from outside

```powershell
curl.exe -I https://buysellos.com
curl.exe https://buysellos.com/api/admin/health
curl.exe https://buysellos.com/api/chatbot/health
```

Open `https://buysellos.com` in a browser, log in with `SUPER_ADMIN_EMAIL` / `SUPER_ADMIN_PASSWORD` from `.env`, send a chat message.

---

## 6. Day-to-day operations

All ops happen over SSH:

```powershell
ssh -i "aws_creds\buysellos-prod.pem" ubuntu@<eip>
cd /home/ubuntu/myapp
```

### 5.1 Deploy code changes

Just `git push origin master`. The workflow handles it. Watch in the Actions tab.

If you need to deploy without pushing (e.g. testing a hotfix image you built locally and pushed to ECR manually), SSH in and run:

```bash
docker compose pull
docker compose up -d
```

### 5.2 Change an environment variable

The single `.env` at `/home/ubuntu/myapp/.env` is shared by **all** containers. After changing it, every affected container must be **recreated** (not just restarted) because `env_file` is read at container creation.

```bash
# Edit
nano /home/ubuntu/myapp/.env

# Recreate everything (safest)
cd /home/ubuntu/myapp
docker compose up -d --force-recreate

# OR recreate one service only (e.g. only calling_agent depends on SERVER_URL)
docker compose up -d --force-recreate --no-deps calling_agent
```

> Why `--force-recreate`: `docker compose restart` re-uses the existing container, which keeps the old environment. Only `up -d --force-recreate` (or `down` + `up -d`) actually re-reads `.env`.

If you also changed `.env.example` in the repo, commit and push it — but the EC2 file is the source of truth for the running app.

### 5.3 Restart a single service

```bash
# Soft restart (no env reload)
docker compose restart admin_backend

# Hard restart (env reload, new container)
docker compose up -d --force-recreate --no-deps admin_backend

# Stop only
docker compose stop admin_backend

# Start only
docker compose start admin_backend
```

Names match the keys in [docker-compose.prod.yml](../docker-compose.prod.yml): `main_scraper`, `admin_backend`, `calling_agent`, `car_agent_chatbot`, `react_frontend`.

### 5.4 View logs

```bash
docker compose logs -f admin_backend                # follow one service
docker compose logs --tail=200 calling_agent        # last 200 lines
docker compose logs --since=10m car_agent_chatbot   # last 10 minutes
docker compose logs                                  # everything
```

Host nginx logs (TLS errors, access log):

```bash
sudo tail -f /var/log/nginx/error.log
sudo tail -f /var/log/nginx/access.log
```

### 5.5 Update a Dockerfile / requirements.txt

Push to `master`. The workflow rebuilds and redeploys. Cache may make it skip the slow `pip install` step unless the requirements file actually changed.

### 5.6 Update the production compose file

[docker-compose.prod.yml](../docker-compose.prod.yml) is **not** auto-shipped to the server. After editing it locally:

```powershell
scp -i "aws_creds\buysellos-prod.pem" docker-compose.prod.yml ubuntu@<eip>:/home/ubuntu/myapp/docker-compose.yml
```

Then on the box:

```bash
cd /home/ubuntu/myapp
docker compose up -d
```

### 5.7 Update host nginx config

```bash
sudo nano /etc/nginx/sites-available/buysellos
sudo nginx -t                  # always test first
sudo systemctl reload nginx    # zero-downtime reload
```

### 5.8 Free disk space

ECR-pulled image layers and stopped containers add up. The workflow already runs `docker image prune -f` at the end; if disk fills anyway:

```bash
df -h
docker system df                         # what's using space
docker image prune -a -f                 # remove all unused images
docker container prune -f
docker volume prune -f                   # CAREFUL: deletes unused volumes
sudo journalctl --vacuum-time=7d         # trim journald
```

### 5.9 Add a new service

1. Add a folder with a `Dockerfile`
2. Create a matching ECR repo in `us-east-1`
3. Add build + push steps to [.github/workflows/deploy.yml](../.github/workflows/deploy.yml)
4. Add the service block to [docker-compose.prod.yml](../docker-compose.prod.yml)
5. `scp` the updated compose file (see 5.6)
6. If the service is public-facing, add an nginx `location` for it (see 5.7)

### 5.10 Renew / re-issue the TLS cert manually

Certbot's systemd timer renews automatically. To force:

```bash
sudo certbot renew --force-renewal
sudo systemctl reload nginx
```

To add a new subdomain:

```bash
sudo certbot --nginx -d buysellos.com -d www.buysellos.com -d new.buysellos.com
```

### 5.11 Roll back to a previous image

Every successful workflow tags images with `:commit-<sha>`. To roll back:

```bash
cd /home/ubuntu/myapp
# Edit docker-compose.yml — change :latest to :commit-<good-sha> for the affected service
nano docker-compose.yml
docker compose pull
docker compose up -d
```

When you're satisfied, revert the offending commit on `master`, push, and let the workflow restore `:latest` to a known-good build.

### 5.12 Stop / start the EC2 instance

If you stop the instance to save money:

- The Elastic IP **stays** attached (you're not charged extra when the instance is running and using it; you **are** charged for an EIP that's allocated but not associated).
- DNS keeps pointing at the EIP, so no Route 53 changes needed when you restart.

```bash
# From AWS Console: EC2 → Instances → Instance state → Stop / Start
# After start, SSH in and:
cd /home/ubuntu/myapp
docker compose ps     # restart policy "unless-stopped" should have brought them up
docker compose up -d  # safety net
```

---

## 7. Troubleshooting

### 6.1 GitHub Actions: `dial tcp ***:22: i/o timeout` in "Deploy to EC2"

**Cause**: security group blocks SSH from the runner's IP.

**Fix**: open port 22 to `0.0.0.0/0` on `buysellos-sg`. Authentication is key-only so this is acceptable. See section 2.5.

### 6.2 GitHub Actions: `Permission denied (publickey)` in "Deploy to EC2"

**Cause**: `EC2_SSH_KEY` secret has CRLF line endings, or is missing the header/footer lines, or doesn't match the key pair attached to the instance.

**Fix**: re-paste the `.pem` in a LF-only editor (VS Code, switch bottom-right to LF, save). Make sure the first line is `-----BEGIN ...-----` and last is `-----END ...-----` with a trailing newline.

### 6.3 GitHub Actions: ECR `denied: User ... is not authorized`

**Cause**: IAM user lacks ECR perms, or `ECR_REGISTRY` secret has a typo.

**Fix**: confirm `AmazonEC2ContainerRegistryFullAccess` is attached to `github-actions-deployer`. Confirm `ECR_REGISTRY` exactly matches `<accountId>.dkr.ecr.us-east-1.amazonaws.com`.

### 6.4 GitHub Actions: image push fails with `name unknown` / `repository does not exist`

**Cause**: an ECR repo from section 2.2 wasn't created, or was created in a different region.

**Fix**: verify all five repos exist in `us-east-1`. Names must be exactly: `main-scraper`, `admin-backend`, `calling-agent`, `car-agent-chatbot`, `react-frontend`.

### 6.5 `docker compose up -d` on EC2: `manifest unknown` / `pull access denied`

**Cause**: ECR was never logged into for this shell, or images haven't been pushed yet.

**Fix**:

```bash
aws ecr get-login-password --region us-east-1 | \
  docker login --username AWS --password-stdin <accountId>.dkr.ecr.us-east-1.amazonaws.com
docker compose pull
docker compose up -d
```

If still failing, list ECR contents to confirm the image+tag exists:

```bash
aws ecr list-images --repository-name admin-backend --region us-east-1
```

### 6.6 Frontend loads but `/api/*` returns 502

**Cause**: frontend container can't resolve `admin_backend` / `car_agent_chatbot` — they're on different docker networks, or one of the backends is crash-looping.

**Fix**:

```bash
docker compose ps                                       # all five should be Up
docker network inspect myapp_app-network | grep Name    # all five containers listed?
docker compose logs --tail=100 admin_backend
docker compose logs --tail=100 car_agent_chatbot
```

If a backend is restarting, the logs will show the reason (bad env var, MongoDB unreachable, missing key).

### 6.7 Site shows nginx default page or "Welcome to nginx"

**Cause**: the `default` site is still enabled.

**Fix**:

```bash
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
```

### 6.8 Certbot: "DNS problem: NXDOMAIN" or "Timeout during connect"

**Cause**: DNS not propagated, or port 80 blocked in security group.

**Fix**:

```powershell
nslookup buysellos.com 8.8.8.8       # must return Elastic IP
```

In AWS Console → security group → confirm HTTP/80 from `0.0.0.0/0` exists. Then re-run `sudo certbot --nginx -d buysellos.com -d www.buysellos.com`.

### 6.9 SSE/streaming endpoints hang or get cut off

**Cause**: nginx default buffering breaks Server-Sent Events.

**Fix**: confirm the 443 server block has these inside `location /`:

```nginx
proxy_buffering off;
proxy_read_timeout 3600s;
```

Reload nginx after editing.

### 6.10 Selenium / `main_scraper` crashes with "session not created" or OOM

**Cause**: Chrome inside the container is heavy. `t3.small` is too small.

**Fix**: upgrade instance to `t3.medium` or `t3.large` (Instance → Actions → Instance settings → Change instance type — requires stop first). Confirm `BROWSER_HEADLESS=1` and `USE_CHROME=0/1` are set sanely in `.env`.

### 6.11 `calling_agent`: calls don't connect, or Twilio shows "couldn't reach webhook"

**Cause**: `SERVER_URL` in `.env` isn't publicly reachable HTTPS, or the `/voice/` nginx location is missing.

**Fix**:

1. Confirm `.env` on EC2 has `SERVER_URL=https://buysellos.com/voice`
2. Confirm `/etc/nginx/sites-available/buysellos` has the `location /voice/ { proxy_pass http://127.0.0.1:5002/; ... }` block in the 443 server
3. `curl https://buysellos.com/voice/health` from your laptop — must return calling_agent's health JSON
4. `docker compose up -d --force-recreate --no-deps calling_agent`

### 6.12 MongoDB connection errors in any service

**Cause**: usually `MONGO_URI` not set, or Atlas IP allowlist blocking the EC2 EIP.

**Fix**:

```bash
docker compose exec admin_backend env | grep MONGO   # are they set?
```

In MongoDB Atlas → **Network Access** → add the EC2 Elastic IP. (When you migrate AWS accounts and your EIP changes, this is one of the things to update.)

### 6.13 Stale `.env` — changed it but nothing changed

**Cause**: `docker compose restart` doesn't reload env files.

**Fix**: `docker compose up -d --force-recreate`. See [6.2](#62-change-an-environment-variable).

### 6.14 Disk full / "no space left on device"

```bash
df -h
docker system df
docker system prune -a -f --volumes   # nuclear option
sudo journalctl --vacuum-time=7d
```

### 6.15 First deploy works, second deploy fails with port conflicts

**Cause**: previous containers still bound to host ports.

**Fix**:

```bash
docker compose down
docker compose up -d
```

If something outside compose is using a port:

```bash
sudo lsof -i :8001
sudo systemctl status <thing>
```

### 6.16 `bad permissions` on SSH key (Windows)

```powershell
icacls "buysellos-prod.pem" /reset
icacls "buysellos-prod.pem" /inheritance:r
icacls "buysellos-prod.pem" /grant:r "$($env:USERNAME):(R)"
```

---

## 8. Migrating to a new AWS account / region

When you move accounts (or change region), redo this in order. Each line maps to a previous section.

### 7.1 In the **new** AWS account

1. IAM user `github-actions-deployer` with `AmazonEC2ContainerRegistryFullAccess` — section [2.1](#21-iam-user-for-github-actions)
2. Create the 5 ECR repos in the new region — [2.2](#22-create-the-five-ecr-repositories)
3. Allocate Elastic IP — [2.3](#23-allocate-an-elastic-ip)
4. Create new SSH key pair — [2.4](#24-create-an-ssh-key-pair)
5. Launch EC2 instance + security group — [2.5](#25-launch-the-ec2-instance)
6. Bootstrap (Docker, AWS CLI, nginx, certbot) — [2.6](#26-bootstrap-the-ec2-instance)
7. Ship `docker-compose.prod.yml` + `.env` and set `ECR_REGISTRY` — [2.7](#27-create-the-app-directory-and-ship-config-files)
8. Route 53 hosted zone + update nameservers at registrar + create A records pointing at the **new** EIP — [2.8](#28-route-53-dns)
9. Host nginx + certbot — [2.9](#29-host-nginx--tls)
10. ECR lifecycle policy + scan-on-push (run the loops from the EC2 box) — [3.1](#31-lifecycle-policy-auto-delete-old-images), [3.2](#32-scan-on-push-free-cve-scanning)

### 7.2 In the GitHub repo

Update **all six secrets** in section [4.1](#41-required-repository-secrets):

- `AWS_ACCESS_KEY_ID` — new
- `AWS_SECRET_ACCESS_KEY` — new
- `ECR_REGISTRY` — new account ID, new region if changed
- `EC2_HOST` — new Elastic IP
- `EC2_SSH_KEY` — new key
- `DOMAIN_NAME` — same unless you also change domain

### 7.3 In the codebase (if region changed)

Edit [.github/workflows/deploy.yml](../.github/workflows/deploy.yml):
- `aws-region:` line
- The region in the `aws ecr get-login-password --region ...` line

Commit and push.

### 7.4 In external services

- **MongoDB Atlas** → Network Access → add the new EIP, remove the old one
- **Twilio** → check the inbound webhook URL still points at `https://buysellos.com/voice` (it does, unless you also changed the domain)
- **ElevenLabs / OpenAI** → API keys unchanged, nothing to do

### 7.5 Cut over

1. Wait for Route 53 nameservers to propagate (`nslookup buysellos.com 8.8.8.8`)
2. Trigger a deploy: `git commit --allow-empty -m "deploy on new account" && git push origin master`
3. Verify with the curls in [5.4](#54-verify-from-outside)
4. Once green, in the **old** AWS account: terminate the old EC2 instance, release the old EIP, delete the old ECR repos. Keep the old Route 53 hosted zone deleted **after** the new nameservers are live for at least 48 hours.

---

## 9. Reference: file inventory

| File | Location | Purpose | In git? |
|---|---|---|---|
| [.github/workflows/deploy.yml](../.github/workflows/deploy.yml) | repo | CI/CD pipeline (build, push, ssh-deploy) | yes |
| [docker-compose.yml](../docker-compose.yml) | repo, used locally | Dev — builds from source | yes |
| [docker-compose.prod.yml](../docker-compose.prod.yml) | repo + scp'd to EC2 as `/home/ubuntu/myapp/docker-compose.yml` | Prod — pulls from ECR | yes |
| [.env.example](../.env.example) | repo | Template only | yes |
| `.env` | local + `/home/ubuntu/myapp/.env` on EC2 | Real secrets + `ECR_REGISTRY` on the EC2 copy | **no** (gitignored) |
| [react_frontend/nginx.conf](../react_frontend/nginx.conf) | repo, baked into the frontend image | In-container nginx that proxies `/api/*` to backends | yes |
| `/etc/nginx/sites-available/buysellos` | EC2 only | Host nginx — TLS + reverse proxy to the frontend container | n/a |
| `/etc/letsencrypt/live/buysellos.com/` | EC2 only | TLS cert + key, auto-renewed by certbot | n/a |
| `buysellos-prod.pem` | local only | SSH private key to EC2 | **no** (and never commit it) |

---

**Last verified**: 2026-05-19 on AWS account in `us-east-1`.
