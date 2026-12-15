#!/usr/bin/env python3
"""
Character & Series Bible Manager for Mohtava AI Serial Reels.

Keeps character appearances, clothing, locations, reference images, and episode
plot memory locked across episodes so Google Flow (Omni) and OpenRouter clips
maintain strong visual & narrative continuity.

Usage:
  .venv/bin/python scripts/series_bible.py init <slug> --title "ساعت گم‌شده"
  .venv/bin/python scripts/series_bible.py extract-ref <slug> <name> <video.mp4> <sec>
  .venv/bin/python scripts/series_bible.py show <slug>
"""

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SERIES_DIR = ROOT / "series"


def bible_path(slug: str) -> Path:
    return SERIES_DIR / slug / "series_bible.json"


def load_bible(slug: str) -> dict:
    p = bible_path(slug)
    if not p.exists():
        print(f"Series '{slug}' not found at {p}", file=sys.stderr)
        sys.exit(1)
    return json.loads(p.read_text(encoding="utf-8"))


def save_bible(slug: str, data: dict) -> None:
    p = bible_path(slug)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def cmd_init(args: argparse.Namespace) -> None:
    sdir = SERIES_DIR / args.slug
    (sdir / "refs").mkdir(parents=True, exist_ok=True)
    p = bible_path(args.slug)
    if p.exists() and not args.force:
        print(f"Already exists: {p} (use --force to overwrite)")
        return
    data = {
        "slug": args.slug,
        "title_fa": args.title,
        "genre": args.genre,
        "target_emotion": args.emotion,
        "aspect_ratio": "9:16",
        "default_model": "google/gemini-omni-1.2-flash",
        "visual_style": "35mm cinema lens, natural skin texture, rich dramatic Turkish-Iranian TV drama color grading, 4K photorealistic",
        "dialogue_rule": "All spoken dialogue is strictly in natural colloquial Tehran Persian (Farsi) with clear emotional delivery, no English speech.",
        "characters": {},
        "locations": {},
        "objects": {},
        "episodes": [],
    }
    save_bible(args.slug, data)
    print(f"✅ Initialized Series Bible: {p}")


def cmd_extract_ref(args: argparse.Namespace) -> None:
    data = load_bible(args.slug)
    video = Path(args.video).resolve()
    if not video.exists():
        print(f"Video not found: {video}", file=sys.stderr)
        sys.exit(1)

    refs_dir = SERIES_DIR / args.slug / "refs"
    refs_dir.mkdir(parents=True, exist_ok=True)
    out_img = refs_dir / f"{args.name}.jpg"

    subprocess.run([
        "ffmpeg", "-y", "-loglevel", "error",
        "-ss", str(args.sec), "-i", str(video),
        "-frames:v", "1", "-q:v", "2",
        str(out_img),
    ], check=True)

    rel_ref = f"refs/{args.name}.jpg"
    if args.name in data.get("characters", {}):
        data["characters"][args.name]["ref_image"] = rel_ref
    elif args.name in data.get("locations", {}):
        data["locations"][args.name]["ref_image"] = rel_ref
    elif args.name in data.get("objects", {}):
        data["objects"][args.name]["ref_image"] = rel_ref
    else:
        data.setdefault("extra_refs", {})[args.name] = rel_ref

    save_bible(args.slug, data)
    print(f"✅ Extracted reference frame: {out_img} (linked in series_bible.json)")


def cmd_show(args: argparse.Namespace) -> None:
    data = load_bible(args.slug)
    print(f"=== SERIES BIBLE: {data['title_fa']} ({data['slug']}) ===")
    print(f"Genre: {data['genre']} | Emotion: {data['target_emotion']} | Model: {data['default_model']}")
    print(f"Style: {data['visual_style']}")
    print("\n--- LOCKED CHARACTERS ---")
    for cid, c in data.get("characters", {}).items():
        print(f"• {cid} ({c.get('name_fa', '')} — {c.get('role', '')})")
        print(f"  Anchor: {c.get('prompt_anchor', '')}")
        print(f"  Ref:    {c.get('ref_image', 'none')}")
    print("\n--- LOCKED LOCATIONS ---")
    for lid, loc in data.get("locations", {}).items():
        print(f"• {lid}: {loc.get('prompt_anchor', '')} [ref: {loc.get('ref_image', 'none')}]")
    print("\n--- LOCKED OBJECTS ---")
    for oid, obj in data.get("objects", {}).items():
        print(f"• {oid}: {obj.get('prompt_anchor', '')} [ref: {obj.get('ref_image', 'none')}]")
    print("\n--- EPISODES ---")
    for ep in data.get("episodes", []):
        print(f"• Ep {ep['ep']}: {ep['title']} | Open mysteries: {ep.get('open_mysteries', [])}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Mohtava Character & Series Bible Manager")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_init = sub.add_parser("init", help="Create a new series bible")
    p_init.add_argument("slug", help="Series slug (e.g. saat-gomshodeh)")
    p_init.add_argument("--title", required=True, help="Persian series title")
    p_init.add_argument("--genre", default="Turkish-Iranian Mansion Moral Drama")
    p_init.add_argument("--emotion", default="Injustice anger + empathy + suspense")
    p_init.add_argument("--force", action="store_true")
    p_init.set_defaults(func=cmd_init)

    p_ref = sub.add_parser("extract-ref", help="Extract a locked reference frame from a clip")
    p_ref.add_argument("slug", help="Series slug")
    p_ref.add_argument("name", help="Character/location/object id (e.g. arman, sara, leila)")
    p_ref.add_argument("video", help="Path to source MP4 clip")
    p_ref.add_argument("sec", type=float, help="Timestamp in seconds")
    p_ref.set_defaults(func=cmd_extract_ref)

    p_show = sub.add_parser("show", help="Print locked visual bible and episode memory")
    p_show.add_argument("slug", help="Series slug")
    p_show.set_defaults(func=cmd_show)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
