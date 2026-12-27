# Deploy ke VPS

```bash
# sekali saja
sudo fallocate -l 2G /swapfile && sudo chmod 600 /swapfile && sudo mkswap /swapfile && sudo swapon /swapfile
curl -fsSL https://get.docker.com | sh
git clone https://github.com/macdevi/mikrotik-ai-noc.git && cd mikrotik-ai-noc
cp .env.example .env && nano .env
docker compose up -d --build

# update berikutnya
git pull && docker compose up -d --build
```

Catatan:
- Arahkan DNS domain ke IP VPS agar Caddy mengurus HTTPS otomatis.
- Buat user Mikrotik read-only (policy rest-api, api, read) dan batasi akses hanya dari IP VPS.
- Pastikan service www-ssl aktif di router.
- Untuk repo private, pakai deploy key atau personal access token saat git clone.
