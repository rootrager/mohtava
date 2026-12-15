#!/usr/bin/env bash
set -e

APPIMAGE_PATH="$1"

if [ -z "$APPIMAGE_PATH" ]; then
  read -rp "مسیر فایل AppImage هرمس جدید را وارد کن: " APPIMAGE_PATH
fi

# حذف کوتیشن اضافی در صورت drag & drop در ترمینال
APPIMAGE_PATH="${APPIMAGE_PATH%\"}"
APPIMAGE_PATH="${APPIMAGE_PATH#\"}"
APPIMAGE_PATH="${APPIMAGE_PATH%\'}"
APPIMAGE_PATH="${APPIMAGE_PATH#\'}"

if [ ! -f "$APPIMAGE_PATH" ]; then
  echo "❌ فایل پیدا نشد: $APPIMAGE_PATH"
  exit 1
fi

echo "=== ۱. توقف و حذف سرویس پس‌زمینه هرمس ==="
systemctl --user stop hermes-gateway.service 2>/dev/null || true
systemctl --user disable hermes-gateway.service 2>/dev/null || true
rm -f "$HOME/.config/systemd/user/hermes-gateway.service"
systemctl --user daemon-reload 2>/dev/null || true
pkill -f "hermes-agent|hermes-gateway" 2>/dev/null || true

echo "=== ۲. بکاپ از .env و config.yaml (در صورت وجود) ==="
mkdir -p "$HOME/hermes_backup"
cp -a "$HOME/.hermes/.env" "$HOME/hermes_backup/" 2>/dev/null || true
cp -a "$HOME/.hermes/config.yaml" "$HOME/hermes_backup/" 2>/dev/null || true

echo "=== ۳. پاکسازی کامل نسخه قبلی هرمس ==="
rm -rf "$HOME/.hermes" \
       "$HOME/.config/hermes"* \
       "$HOME/.cache/hermes"* \
       "$HOME/.local/share/hermes"*
rm -f "$HOME/.local/bin/hermes" \
      "$HOME/.local/bin/hermes-acp" \
      "$HOME/.local/bin/hermes-agent"

echo "=== ۴. اجرای هرمس جدید ==="
chmod +x "$APPIMAGE_PATH"
echo "✅ پاکسازی کامل شد (بکاپ در $HOME/hermes_backup)."
nohup "$APPIMAGE_PATH" >/dev/null 2>&1 &
echo "🚀 هرمس جدید اجرا شد!"
