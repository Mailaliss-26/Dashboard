# Deployment Pulse

A tiny Flask web app built specifically to **demonstrate a complete
CI/CD deployment pipeline**: local build → Docker image → Amazon ECR →
EC2 (inside a VPC, locked down with security groups) → Nginx reverse
proxy → domain.

The app itself just shows live container metadata (hostname, uptime,
request count) so that on refresh you can visibly prove it's a real
running container behind Nginx — not a static page.

## Architecture

```
 Developer machine
       │  docker build / git push
       ▼
 GitHub Actions (CI/CD)
       │  docker push
       ▼
 Amazon ECR   658530108265.dkr.ecr.ap-southeast-2.amazonaws.com/maila1
       │  docker pull (over SSH)
       ▼
 EC2 instance (inside custom VPC)
   ┌─────────────────────────────────────────────┐
   │ Security Group: only 22 (SSH, your IP) and   │
   │ 80/443 (HTTP/S, public) open. App port 5000  │
   │ is bound to 127.0.0.1 only — never public.   │
   │                                               │
   │   Nginx (host, port 80/443) ──► Docker        │
   │   reverse proxy                container      │
   │                                 (Flask app,    │
   │                                  port 5000)    │
   └─────────────────────────────────────────────┘
       │
       ▼
   your-domain.com  (DNS A record → EC2 public/elastic IP)
```

## Repo contents

| File | Purpose |
|---|---|
| `app/app.py` | Flask app — live container dashboard |
| `app/requirements.txt` | Python deps (Flask + gunicorn) |
| `Dockerfile` | Builds the production image (non-root user, gunicorn, healthcheck) |
| `docker-compose.yml` + `nginx/local-nginx.conf` | Spin up app + Nginx together **locally** to sanity-check before deploying |
| `nginx/deployment-pulse.conf` | Real Nginx reverse-proxy config installed **on the EC2 host** |
| `.github/workflows/deploy.yml` | CI/CD pipeline: build → push to ECR → SSH deploy to EC2 |
| `scripts/deploy.sh` | Manual version of the pipeline's deploy step — run directly on EC2 for a live demo |

## How the pieces map to what I built

- **Docker** — `Dockerfile` builds a small, non-root, gunicorn-served image.
- **ECR** — pipeline pushes to your `maila1` repository in `ap-southeast-2`.
- **EC2 + VPC + security groups** — container is bound to `127.0.0.1:5000`
  only (see `scripts/deploy.sh`), so the app is *unreachable* except through
  Nginx. The Security Group only opens 22/80/443, matching the private VPC
  setup you configured.
- **Nginx reverse proxy** — `nginx/deployment-pulse.conf`, proxies
  `your-domain.com` → `127.0.0.1:5000`, with rate limiting and headers
  preserving the real client IP.
- **CI/CD** — `.github/workflows/deploy.yml` triggers on every push to
  `main`: builds the image, tags it with the commit SHA, pushes both
  `:latest` and `:<sha>` to ECR, then SSHes into EC2 to pull and restart
  the container automatically.

## Running it locally (optional, for the demo)

```bash
docker compose up --build
# visit http://localhost:8080
```

## Deploying manually (what runs on EC2)

```bash
./scripts/deploy.sh
```

## Required GitHub Secrets (for the automated pipeline)

| Secret | Value |
|---|---|
| `AWS_ACCESS_KEY_ID` | IAM user/role with ECR push permissions |
| `AWS_SECRET_ACCESS_KEY` | matching secret key |
| `EC2_HOST` | EC2 public IP / domain |
| `EC2_USER` | e.g. `ubuntu` |
| `EC2_SSH_KEY` | private key contents for SSH access |

## One-time EC2 setup (Nginx side)

```bash
sudo apt update && sudo apt install -y nginx
sudo cp nginx/deployment-pulse.conf /etc/nginx/sites-available/deployment-pulse
sudo ln -s /etc/nginx/sites-available/deployment-pulse /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d your-domain.com   # for HTTPS
```
