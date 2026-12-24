# Mohtava

**AI-powered pipeline for producing short-form Persian/Turkish-style dramatic series** — a full CLI-driven production line: series Bible (locked characters & open mysteries), writers' room (multi-agent story generation), AI video generation via OpenRouter, automatic reel editing with LUFS loudness and Persian follow-hook end cards.

خط تولید کامل و خودکار برای ساخت **سریال‌های کوتاه AI** (درام ترکی-ایرانی) — از تنظیم پروندهٔ سریال و سناریونویسی گرفته تا تولید ویدیو با OpenRouter، تدوین خودکار و کارت پایانی فارسی «فالو کن».

## What it does

- **Series Bible** (`series_bible.py`) — create/lock series bibles: characters, reference images, open mysteries
- **Writers' Room** (`writers_room.py`) — multi-model writer/critic workflow for episode scripts
- **Video generation** (`scripts/video_gen/`) — OpenRouter-backed video models, cost estimation in USD/Toman, per-scene MP4 generation with reference-image continuity
- **Reel editor** (`edit_reel.py`) — concat scenes, color grade, soft transitions, −14 LUFS loudness balance, Persian follow-hook end card
- **Trial audit** (`trial_audit.py`) — viral-trial measurement & analysis

## Quick start

```bash
bash scripts/setup_venv.sh          # one-time setup
cp .env.example .env                 # add your OpenRouter key
.venv/bin/python scripts/series_bible.py init my-series --title "نام سریال"
```

Then see the quick-start guide below for generation, estimation and editing.

## Requirements

- Python 3.11+ with `.venv`
- `OPENROUTER_API_KEY` in `.env` (see `.env.example`)
- ffmpeg for reel editing

---

# راهنمای استفاده سریع (بدون نیاز به Agent)

این پروژه یک خط تولید کامل برای ساخت **سریال‌های کوتاه AI (سبک درام ترکی-ایرانی برای Trial اینستاگرام)** است. تمام ابزارها با خط فرمان ساده در همین پوشه اجرا می‌شوند.

---

## پیش‌نیازها (یک بار)
1. محیط پایتون `.venv/` از قبل آماده است (اگر روی سیستم جدید بودی: `bash scripts/setup_venv.sh`).
2. فایل `.env` در ریشهٔ پروژه شامل کلید OpenRouter:
   ```env
   OPENROUTER_API_KEY=sk-or-v1-...
   USD_TO_TOMAN=290000
   ```

---

## ۱. ساخت یا مشاهدهٔ پروندهٔ سریال و قفل شخصیت (`series_bible.py`)
برای هر سریال جدید:
```bash
.venv/bin/python scripts/series_bible.py init <slug> --title "نام سریال"
```
استخراج عکس مرجع ثابت از یک کلیپ (مثلاً ثانیهٔ `2.0`):
```bash
.venv/bin/python scripts/series_bible.py extract-ref saat-gomshodeh arman studio/raw_footage/saat-gomshodeh-ep1-v2/03_suspicion.mp4 2.0
```
دیدن کل شخصیت‌ها، عکس‌های مرجع و رازهای بازِ سریال:
```bash
.venv/bin/python scripts/series_bible.py show saat-gomshodeh
```

---

## ۲. تولید ویدیو با OpenRouter (`scripts/video_gen/`)
لیست مدل‌های ویدیویی زنده و قیمتشان به دلار و تومان:
```bash
.venv/bin/python -m scripts.video_gen.cli models --filter google
```
برآورد دقیق هزینه قبل از اجرا (رایگان):
```bash
.venv/bin/python -m scripts.video_gen.cli estimate --model google/gemini-omni-1.2-flash --dur 10 --res 720p
```
تولید یک سکانس و دانلود مستقیم `MP4` (با عکس مرجع برای ثبات چهره):
```bash
.venv/bin/python -m scripts.video_gen.cli generate \
  --model google/gemini-omni-1.2-flash --dur 10 --res 720p --ratio 9:16 \
  --ref series/saat-gomshodeh/refs/arman.jpg \
  --prompt "YOUR ENGLISH PROMPT WITH PERSIAN DIALOGUE..." \
  --out studio/raw_footage/my-ep/01_scene.mp4
```
*(اگر ویدیو را دستی در **Google Flow** می‌سازی، کافی است فایل‌های دانلودشده را با نام `01_...mp4` تا `06_...mp4` در `studio/raw_footage/<folder>/` بگذاری).*

---

## ۳. تدوین خودکار + کارت «فالو-هوک» پایانی (`edit_reel.py`)
کل سکانس‌های یک پوشه را به ترتیب می‌چسباند (`1080×1920`، اصلاح رنگ یکدست، ترنزیشن نرم، بالانس صدا `-14 LUFS` و کارت پایانی فارسی فالو):
```bash
.venv/bin/python scripts/edit_reel.py studio/raw_footage/saat-gomshodeh-ep1-v2 \
  --no-subs \
  --endcard-title "ادامهٔ داستان در قسمت ۲" \
  --endcard-cta "فالو کن تا قسمت بعدی رو از دست ندی" \
  --endcard-sub "کامنت کن: قسمت بعدی" \
  --out studio/export/saat-gomshodeh-ep1-final.mp4
```
*(اگر زیرنویس فارسی خودکار روی کل ویدیو هم خواستی، فقط `--no-subs` را بردار).*

---

## ۴. ثبت آمار Trial و پیدا کردن فرمول برنده (`trial_audit.py`)
۲۴ ساعت بعد از انتشار در Trial، آمارش را ثبت کن:
```bash
.venv/bin/python scripts/trial_audit.py log saat-gomshodeh-ep1 \
  --series saat-gomshodeh --ep 1 \
  --views 45000 --likes 3200 --comments 410 --follows 180 --avg-watch 38 --dur 61.5
```
گزارش رتبه‌بندی‌شده (نرخ فالو به ازای هر ۱۰۰۰ ویو + برترین هوک و پایان‌بندی):
```bash
.venv/bin/python scripts/trial_audit.py report
```

---

## ۵. استفاده با هر Agent دیگری در آینده
کافی است به هر Agent جدید (Claude / Gemini / Codex / Hermes) بگویی:
> «فایل `AGENTS.md` و `skills/learned/viral-ai-serial-drama.md` و `series/<slug>/series_bible.json` را بخوان و ادامه بده.»
