#!/usr/bin/env python3
"""
Mohtava 4-Agent Writers' Room CLI
---------------------------------
Generates human, subtext-rich, dual-track Persian micro-drama scripts (60s Reels)
using a 4-stage multi-agent pipeline with an Adversarial Script Doctor veto loop:

  1. Plot Twist & Dual-Track Architect
  2. Subtext & Human Behavior Director
  3. Colloquial Tehran Persian Dialogue Polisher
  4. Adversarial Script Doctor (Critic with veto & auto-rewrite loop)

Usage:
  python3 scripts/writers_room.py --topic "خیانت شریک کاری در یک مغازه خانوادگی" --slug sharik-ep1
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
ENGINE_DOC = ROOT / "skills" / "learned" / "human-drama-engine.md"
SWIPE_FILE = ROOT / "skills" / "learned" / "viral-swipe-file.json"
OUT_DIR = ROOT / "outputs" / "scenarios"
DEFAULT_BASE_URL = "https://openrouter.ai/api/v1"


def load_env() -> None:
    env_path = ROOT / ".env"
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip())


def call_llm(
    model: str,
    system_prompt: str,
    user_prompt: str,
    temperature: float = 0.7,
    json_mode: bool = False,
) -> tuple[str, float]:
    base_url = os.environ.get("WRITERS_ROOM_BASE_URL", DEFAULT_BASE_URL).rstrip("/")
    api_key = (
        os.environ.get("WRITERS_ROOM_API_KEY")
        or os.environ.get("OPENROUTER_API_KEY")
        or ""
    ).strip()
    if not api_key:
        raise RuntimeError("WRITERS_ROOM_API_KEY or OPENROUTER_API_KEY is missing in .env")

    payload: dict = {
        "model": model,
        "temperature": temperature,
        "stream": False,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }
    if json_mode and "openrouter.ai" in base_url:
        payload["response_format"] = {"type": "json_object"}

    req = urllib.request.Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        method="POST",
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
            "X-Title": "Mohtava Writers Room",
        },
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    text = data["choices"][0]["message"]["content"]
    usage = data.get("usage") or {}
    cost = float(usage.get("cost") or 0.0)
    return text.strip(), cost


def parse_critic_json(raw: str) -> dict:
    # Strip markdown code fences if present
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.M)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        m = re.search(r"\{.*\}", cleaned, flags=re.S)
        if m:
            return json.loads(m.group(0))
        raise


def load_swipe_summary() -> str:
    if not SWIPE_FILE.exists():
        return ""
    data = json.loads(SWIPE_FILE.read_text(encoding="utf-8"))
    rules = data.get("visual_and_wardrobe_rules") or {}
    lines = [
        "### بانک الگوهای وایرال واقعی (Swipe File — 10 ریلز برتر):",
        f"- استایل زنان اصلی: {rules.get('female_modern_leads', '')}",
        f"- تضاد بصری قاب اول: {rules.get('visual_contrast_rule', '')}",
        "- الگوهای موفق برای الهام (تکرار مستقیم نکن، مکانیکش را ترکیب کن):",
    ]
    for p in data.get("patterns", []):
        lines.append(f"  • [{p['archetype']}]: هوک=«{p['hook_0_3s']}» | پیچش=«{p['twist_mechanic']}»")
    return "\n".join(lines)


def run_writers_room(
    topic: str,
    writer_model: str,
    critic_model: str,
    max_rounds: int = 2,
    slug: str | None = None,
) -> Path:
    engine_rules = ENGINE_DOC.read_text(encoding="utf-8") if ENGINE_DOC.exists() else ""
    swipe_summary = load_swipe_summary()
    total_cost = 0.0

    # ── STAGE 1: Dual-Track Plot Twist Architect ─────────────────────────────
    print(f"🎬 [1/4] Plot Twist & Dual-Track Architect ({writer_model})...", flush=True)
    sys_arch = (
        "تو یک طراح ارشد ساختار میکرو-درام ۶۰ ثانیه‌ای ایرانی هستی. "
        "قوانین و بانک مثال‌های زیر را مو‌به‌مو اجرا کن:\n\n"
        + engine_rules
        + ("\n\n" + swipe_summary if swipe_summary else "")
    )
    usr_arch = (
        f"موضوع / ایدهٔ خام کاربر: «{topic}»\n\n"
        "یک طرح دقیق برای قسمت اول (۶ سکانس، جمعاً ۶۰ ثانیه) طراحی کن شامل:\n"
        "1. **ریل ظاهری (Surface Story):** مخاطب تا ثانیه ۴۰ چه فکری می‌کند؟\n"
        "2. **ریل پنهان (Shadow Story):** حقیقت واقعی چیست؟\n"
        "3. **۲ سرنخ منصفانه (Fair-Play Clues):** دقیقاً در کدام سکانس کاشته می‌شوند؟\n"
        "4. **ماتریس آگاهی (Knowledge State Matrix):** هر شخصیت چه می‌داند و چه چیزی را پنهان می‌کند؟\n"
        "5. **ساختار ۶ سکانس** با ریتم تغییر ورق میانی (سکانس ۳–۴) و پیچش/قلاب طبیعی پایانی (سکانس ۵–۶).\n"
        "فقط به فارسی دقیق و بدون کلیشه‌های تکراری بنویس."
    )
    arch_out, c1 = call_llm(writer_model, sys_arch, usr_arch, temperature=0.55)
    total_cost += c1

    draft = ""
    critic_report: dict = {}
    feedback_note = ""

    for round_idx in range(1, max_rounds + 1):
        # ── STAGE 2: Subtext & Human Behavior Director ───────────────────────
        print(f"🧠 [2/4] Subtext & Humanizer (Round {round_idx})...", flush=True)
        sys_sub = (
            "تو کارگردان زیرمتن و رفتار انسانی هستی. مأموریت تو این است که هرگونه توضیح‌گویی مستقیم "
            "(On-the-Nose) و لحن رباتیک AI را نابود کنی. هیچ شخصیتی نباید احساسش را مستقیم گزارش دهد. "
            "برای هر سکانس یک «اکشن فیزیکی کوچک» (مثل گذاشتن استکان، سکوت، نگاه دزدکی، قفل کردن در) "
            "و یک «تنش زیرپوستی» بنویس."
        )
        usr_sub = (
            f"طرح ساختار:\n{arch_out}\n\n"
            + (f"بازخورد منتقد از دور قبل که حتماً باید رفع شود:\n{feedback_note}\n\n" if feedback_note else "")
            + "این ۶ سکانس را به صحنه‌های انسانی و پر از زیرمتن تبدیل کن. برای هر سکانس مشخص کن:\n"
            "- مکان و قاب دوربین\n"
            "- اکشن فیزیکی کوچک (نشان دادن به‌جای گفتن)\n"
            "- زیرمتن (واقعاً چه چیزی در ذهن شخصیت می‌گذرد)\n"
            "- دیالوگ اولیهٔ کوتاه (حداکثر ۲ جمله کوتاه در هر سکانس ۱۰ ثانیه‌ای)"
        )
        sub_out, c2 = call_llm(writer_model, sys_sub, usr_sub, temperature=0.8)
        total_cost += c2

        # ── STAGE 3: Colloquial Tehran Persian Polisher ──────────────────────
        print(f"🗣️ [3/4] Tehran Persian Dialogue Polisher (Round {round_idx})...", flush=True)
        sys_pol = (
            "تو دیالوگ‌نویس حرفه‌ای سینمای ایران (سبک اصغر فرهادی + ریتم تند ریلزهای وایرال) هستی. "
            "دیالوگ‌ها باید کاملاً محاوره‌ایِ طبیعی تهران باشند: کوتاه، شکسته، کنایه‌دار، بدون حتی یک جملهٔ "
            "کتابی یا ترجمه‌ای. صدای هر شخصیت باید با سن و جایگاهش فرق داشته باشد."
        )
        usr_pol = (
            f"نسخهٔ زیرمتن:\n{sub_out}\n\n"
            "نسخهٔ نهاییِ ۶ سکانس را آمادهٔ اجرا بنویس. برای هر سکانس (۰ تا ۱۰ ثانیه، ۱۰ تا ۲۰ و...):\n"
            "- عنوان سکانس + زمان\n"
            "- تصویر و اکشن فیزیکی (کوتاه و قابل ساخت با AI)\n"
            "- دیالوگ نهاییِ فارسی تهرانی (کوتاه، واقعی، قابل ادا در همان ۱۰ ثانیه)\n"
            "در انتها یک کپشن کوتاه Trial هم اضافه کن."
        )
        draft, c3 = call_llm(writer_model, sys_pol, usr_pol, temperature=0.75)
        total_cost += c3

        # ── STAGE 4: Adversarial Script Doctor (Critic with Veto) ────────────
        print(f"⚖️ [4/4] Adversarial Script Doctor ({critic_model}, Round {round_idx})...", flush=True)
        sys_crit = (
            "تو یک منتقد بی‌رحم فیلمنامه هستی که حق وتو داری. تعارف نکن و نمرهٔ الکی نده. "
            "اگر دیالوگی بوی AI یا کلیشه می‌دهد یا پیچش منطقی نیست، نمرهٔ زیر ۸ بده و دقیق بگو کجا خراب است.\n"
            "خروجی را فقط به صورت JSON معتبر با این کلیدها بده:\n"
            '{"human_score": 0-10, "twist_score": 0-10, "logic_score": 0-10, "retention_score": 0-10, '
            '"average": float, "verdict": "APPROVE" | "VETO", "flaws": ["..."], "fix_instructions": "..."}'
        )
        usr_crit = (
            f"طرح اولیه:\n{arch_out}\n\n"
            f"سناریوی نوشته‌شده:\n{draft}\n\n"
            "این سناریو را سخت‌گیرانه داوری کن. شرط APPROVE: میانگین >= 8.5 و هیچ نمره‌ای < 8.0 نباشد."
        )
        crit_raw, c4 = call_llm(critic_model, sys_crit, usr_crit, temperature=0.3, json_mode=True)
        total_cost += c4
        critic_report = parse_critic_json(crit_raw)

        scores = [
            float(critic_report.get("human_score", 0)),
            float(critic_report.get("twist_score", 0)),
            float(critic_report.get("logic_score", 0)),
            float(critic_report.get("retention_score", 0)),
        ]
        avg = sum(scores) / 4.0
        critic_report["average"] = round(avg, 2)
        approved = avg >= 8.5 and min(scores) >= 8.0

        print(
            f"   Scores -> Human: {scores[0]} | Twist: {scores[1]} | Logic: {scores[2]} | Retention: {scores[3]} "
            f"| Avg: {avg:.2f} -> {'✅ APPROVED' if approved else '❌ VETO (rewriting...)'}",
            flush=True,
        )
        if approved:
            break
        flaws = "\n".join(f"- {f}" for f in critic_report.get("flaws", []))
        feedback_note = f"ایرادها:\n{flaws}\n\nدستور اصلاح:\n{critic_report.get('fix_instructions', '')}"

    # Save final output
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    today = dt.date.today().isoformat()
    safe_slug = re.sub(r"[^a-zA-Z0-9_-]+", "-", slug or "scenario").strip("-") or "scenario"
    out_path = OUT_DIR / f"{today}-{safe_slug}-writers-room.md"

    md = (
        f"# سناریوی خروجی اتاق نویسندگان — {topic}\n\n"
        f"- **مدل نویسنده:** `{writer_model}` | **مدل منتقد:** `{critic_model}` | **تعداد دور بازنویسی:** `{round_idx}` | **هزینه:** `${total_cost:.4f}`\n"
        f"- **نمرهٔ منتقد بی‌رحم:** میانگین **{critic_report.get('average')}/10** "
        f"(حس انسانی: `{critic_report.get('human_score')}` | پیچش: `{critic_report.get('twist_score')}` | "
        f"منطق: `{critic_report.get('logic_score')}` | کشش ریلز: `{critic_report.get('retention_score')}`)\n\n"
        f"---\n\n"
        f"## سناریوی نهایی (تأییدشده)\n\n"
        f"{draft}\n\n"
        f"---\n\n"
        f"## نقشهٔ پیچش دولایه و منطق (فقط برای نویسنده/کارگردان)\n\n"
        f"{arch_out}\n\n"
        f"---\n\n"
        f"## گزارش نهایی منتقد\n"
        f"```json\n{json.dumps(critic_report, ensure_ascii=False, indent=2)}\n```\n"
    )
    out_path.write_text(md, encoding="utf-8")
    print(f"\n✅ Saved -> {out_path} (Total LLM cost: ${total_cost:.4f})")
    return out_path


def run_interview() -> str:
    print("\n📝 مصاحبهٔ سریع ۵ سؤالی اتاق نویسندگان Mohtava (Enter برای پیش‌فرض):\n")
    q1 = input("1) ژانر و فضا (خانوادگی / خیانت / معمایی / کاری و طبقاتی): ").strip() or "خانوادگی و احساسی"
    q2 = input("2) حس غالب روی مخاطب (بغض و همدلی / خشم و دل‌خنک‌شدن / شوک معمایی / تنش زیرپوستی): ").strip() or "خشم و دل‌خنک‌شدن"
    q3 = input("3) نوع پیچش (تغییر ورق آرام / افشای راز قدیمی / قضاوت اشتباه مخاطب): ").strip() or "تغییر ورق آرام و کوبنده"
    q4 = input("4) ربط به محصول/پیج (آزاد برای Trial / یا نام محصول): ").strip() or "کاملاً آزاد برای Trial"
    q5 = input("5) قلاب پایان قسمت اول (کات وسط شوک بدون CTA / یا CTA مستقیم برای فالو و کامنت): ").strip() or "کات ناگهانی وسط شوک"
    extra = input("   نکته یا ایدهٔ اضافه (اختیاری): ").strip()
    brief = (
        f"ژانر: {q1} | حس غالب: {q2} | نوع پیچش: {q3} | "
        f"ربط به محصول: {q4} | قلاب پایان: {q5}"
    )
    if extra:
        brief += f" | نکته اضافه: {extra}"
    return brief


def main() -> None:
    load_env()
    ap = argparse.ArgumentParser(description="Mohtava 4-Agent Writers' Room")
    ap.add_argument("--topic", help="Short premise or theme in Persian")
    ap.add_argument("--interview", action="store_true", help="Ask the 5 key brief questions interactively")
    ap.add_argument("--slug", default="test-ep1", help="Output filename slug")
    default_writer = os.environ.get("WRITERS_ROOM_WRITER_MODEL") or os.environ.get("WRITERS_ROOM_MODEL", "ag/gemini-4-hydrogen-medium")
    default_critic = os.environ.get("WRITERS_ROOM_CRITIC_MODEL", "ag/gemini-4-carbon-low")
    ap.add_argument("--writer-model", default=default_writer, help="Writer model (Stages 1-3)")
    ap.add_argument("--critic-model", default=default_critic, help="Critic model (Stage 4)")
    ap.add_argument("--max-rounds", type=int, default=2, help="Max Critic veto/rewrite rounds")
    args = ap.parse_args()
    topic = run_interview() if args.interview else (args.topic or "")
    if not topic:
        ap.error("Either --topic or --interview is required.")
    run_writers_room(
        topic=topic,
        writer_model=args.writer_model,
        critic_model=args.critic_model,
        max_rounds=args.max_rounds,
        slug=args.slug,
    )


if __name__ == "__main__":
    main()
