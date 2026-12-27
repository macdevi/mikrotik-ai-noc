# Deploy ke VPS (nginx host + Docker)

App hanya listen di 127.0.0.1:8088. Akses publik lewat nginx di host (port 80/443 dipakai billing).

```bash
cd /var/www/mikrotik-ai-noc
cp .env.example .env && nano .env   # isi APP_TOKEN, GEMINI_API_KEY, dst
docker compose up -d --build
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8088/   # harus 200
```

Nginx:

```bash
sudo cp deploy/nginx-noc.conf /etc/nginx/conf.d/noc.conf   # atau sites-available + symlink
sudo nginx -t && sudo systemctl reload nginx
sudo certbot --nginx -d staging.macdev.my.id
```

Update berikutnya:

```bash
git pull && docker compose up -d --build
```

Catatan:
- DNS A record staging.macdev.my.id harus mengarah ke IP VPS.
- Caddyfile tidak dipakai lagi.
- Buat user Mikrotik read-only (policy rest-api, api, read), batasi dari IP VPS saja.
- Tambahkan swap 2GB jika belum ada.
