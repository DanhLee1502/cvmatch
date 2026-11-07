#!/usr/bin/env bash
# Chuẩn bị máy Oracle Cloud Always Free (Ubuntu, Ampere A1/ARM hoặc AMD) để chạy CVMatch.
# Chạy một lần sau khi SSH vào máy:   bash deploy/oracle-setup.sh
# Việc làm: cài Docker, mở cổng 80/443 trong tường lửa của máy (ảnh Ubuntu của Oracle chặn sẵn),
# thêm swap nếu RAM < 4 GB. Chạy lại nhiều lần không sao.
set -euo pipefail

if ! command -v docker >/dev/null 2>&1; then
  echo "==> Cài Docker"
  curl -fsSL https://get.docker.com | sudo sh
  sudo usermod -aG docker "$USER"
  NEED_RELOGIN=1
fi

echo "==> Mở cổng 80, 443 (TCP) và 443 (UDP, HTTP/3) trong iptables"
open_port() {  # $1 = tcp|udp, $2 = cổng
  sudo iptables -C INPUT -p "$1" --dport "$2" -m conntrack --ctstate NEW -j ACCEPT 2>/dev/null \
    || sudo iptables -I INPUT -p "$1" --dport "$2" -m conntrack --ctstate NEW -j ACCEPT
}
open_port tcp 80
open_port tcp 443
open_port udp 443
if ! command -v netfilter-persistent >/dev/null 2>&1; then
  sudo DEBIAN_FRONTEND=noninteractive apt-get install -y iptables-persistent
fi
sudo netfilter-persistent save

MEM_MB=$(awk '/MemTotal/ {print int($2/1024)}' /proc/meminfo)
if [ "$MEM_MB" -lt 4000 ] && ! swapon --show | grep -q .; then
  echo "==> RAM ${MEM_MB} MB → thêm 2 GB swap (build frontend cần ~1,5 GB)"
  sudo fallocate -l 2G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi

echo
echo "Xong. Còn lại:"
echo "  1. Oracle Console: mở cổng 80/443 trong Security List (xem docs/DEPLOY.md, mục Oracle Cloud)."
echo "  2. cp .env.production.example .env && nano .env"
echo "  3. docker compose up -d --build"
if [ "${NEED_RELOGIN:-0}" = 1 ]; then
  echo
  echo "Lưu ý: vừa cài Docker — hãy thoát SSH và đăng nhập lại để dùng lệnh docker không cần sudo."
fi
