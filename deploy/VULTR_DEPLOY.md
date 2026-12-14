# ForgeMind X — Vultr Production Deployment Guide (Ubuntu 24.04)

## 1. Server Sizing & Firewall
- **Recommended Vultr Plan**: 2 vCPU / 4 GB RAM (Ubuntu 24.04 LTS).
- Configure `ufw` firewall:
  ```bash
  sudo ufw allow 22/tcp
  sudo ufw allow 80/tcp
  sudo ufw allow 443/tcp
  sudo ufw enable
  ```

## 2. Install Docker & Docker Compose
```bash
curl -fsSL https://get.docker.com | sh
sudo usermod -aG docker $USER
newgrp docker
```

## 3. Configure Production Secrets
```bash
cp .env.prod.example .env.prod
# Generate strong secrets:
openssl rand -hex 32   # Use for JWT_SECRET_KEY
openssl rand -base64 24 # Use for POSTGRES_PASSWORD and REDIS_PASSWORD
nano .env.prod
```

## 4. Launch Production Stack
```bash
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml ps
```

## 5. Enable HTTPS with Certbot
```bash
sudo apt-get update && sudo apt-get install -y certbot
sudo certbot certonly --webroot -w /var/lib/docker/volumes/forgemind-x_certbot_www/_data -d your-domain.com
# Uncomment the 443 server block in nginx/nginx.conf, then reload:
docker compose -f docker-compose.prod.yml restart frontend
```

## 6. Operations: Logs, Backups & Zero-Downtime Updates
- **Logs**: `docker compose -f docker-compose.prod.yml logs -f backend`
- **Postgres Backup**:
  ```bash
  docker compose -f docker-compose.prod.yml exec postgres pg_dump -U forgemind forgemind > backup_$(date +%F).sql
  ```
- **Update**:
  ```bash
  git pull && docker compose -f docker-compose.prod.yml up -d --build
  ```
