#!/usr/bin/env python3
"""
Trial Reels Analytics & Learning Loop (ig-audit + state/trial_log.json).

Tracks real Instagram Trial performance (views, comments, new follows, watch time),
computes outlier multiples and follow-per-1K rates, and syncs metrics back into
series/<slug>/series_bible.json so future scripts double down on what actually
drives Follows and Watch Time.

Usage:
  .venv/bin/python scripts/trial_audit.py log saat-gomshodeh-ep1 \
    --series saat-gomshodeh --ep 1 --genre mansion-class-contrast \
    --hook unfair-accusation --cliffhanger second-twist-follow-hook \
    --views 45000 --likes 3200 --comments 410 --follows 180 --avg-watch 38 --dur 61.5

  .venv/bin/python scripts/trial_audit.py report
"""

import argparse
import json
import statistics
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
LOG_PATH = ROOT / "state" / "trial_log.json"
SERIES_DIR = ROOT / "series"


def load_log() -> dict:
    if not LOG_PATH.exists():
        return {"trials": []}
    return json.loads(LOG_PATH.read_text(encoding="utf-8"))


def save_log(data: dict) -> None:
    LOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    LOG_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def sync_to_series_bible(series_slug: str, ep: int, metrics: dict) -> bool:
    bp = SERIES_DIR / series_slug / "series_bible.json"
    if not bp.exists():
        return False
    bible = json.loads(bp.read_text(encoding="utf-8"))
    for item in bible.get("episodes", []):
        if item.get("ep") == ep:
            item["trial_metrics"] = metrics
            bp.write_text(json.dumps(bible, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            return True
    return False


def cmd_log(args: argparse.Namespace) -> None:
    data = load_log()
    trials = data.setdefault("trials", [])

    idx = next((i for i, t in enumerate(trials) if t["id"] == args.id), None)
    existing = trials[idx] if idx is not None else {}
    existing_metrics = existing.get("metrics") or {}

    new_metrics = {
        "views": args.views,
        "likes": args.likes,
        "comments": args.comments,
        "shares": args.shares,
        "saves": args.saves,
        "new_follows": args.follows,
        "avg_watch_sec": args.avg_watch,
    }
    metrics = {
        k: (v if v is not None else existing_metrics.get(k))
        for k, v in new_metrics.items()
    }
    entry = {
        "id": args.id,
        "date": args.date or existing.get("date") or str(date.today()),
        "series_slug": args.series if args.series is not None else existing.get("series_slug"),
        "ep": args.ep if args.ep is not None else existing.get("ep"),
        "genre": args.genre or existing.get("genre") or "mansion-class-contrast",
        "hook_type": args.hook or existing.get("hook_type") or "unfair-accusation",
        "cliffhanger_type": args.cliffhanger or existing.get("cliffhanger_type") or "second-twist-follow-hook",
        "duration_sec": args.dur if args.dur is not None else existing.get("duration_sec", 60.0),
        "model": args.model or existing.get("model") or "google/gemini-omni-1.2-flash",
        "metrics": metrics,
        "notes": args.notes if args.notes is not None else existing.get("notes", ""),
    }

    if idx is not None:
        trials[idx] = entry
        action = "Updated"
    else:
        trials.append(entry)
        action = "Logged"

    save_log(data)
    synced = False
    if entry["series_slug"] and entry["ep"] is not None:
        synced = sync_to_series_bible(entry["series_slug"], entry["ep"], metrics)
    print(f"✅ {action} trial '{args.id}' in {LOG_PATH}" + (" (synced to series_bible.json)" if synced else ""))


def cmd_report(_args: argparse.Namespace) -> None:
    data = load_log()
    trials = data.get("trials", [])
    if not trials:
        print("No trials logged yet.")
        return

    measured = [t for t in trials if (t.get("metrics") or {}).get("views")]
    pending = [t for t in trials if not (t.get("metrics") or {}).get("views")]

    print(f"=== TRIAL AUDIT REPORT ({len(measured)} measured, {len(pending)} pending) ===")
    if measured:
        median_views = statistics.median(t["metrics"]["views"] for t in measured)
        print(f"Median Views Baseline: {median_views:,.0f}\n")

        rows = []
        for t in measured:
            m = t["metrics"]
            v = m["views"]
            mult = v / median_views if median_views else 0.0
            f1k = (m.get("new_follows") or 0) / v * 1000.0
            c_pct = (m.get("comments") or 0) / v * 100.0
            ret = ((m.get("avg_watch_sec") or 0) / t["duration_sec"] * 100.0) if t.get("duration_sec") else 0.0
            rows.append((f1k, mult, c_pct, ret, t))

        rows.sort(key=lambda r: (r[0], r[1]), reverse=True)
        print(f"{'ID':24} {'Views':>9} {'Mult':>6} {'Fol/1K':>7} {'Cmt%':>6} {'Ret%':>6}  Hook / Cliffhanger")
        print("-" * 92)
        for f1k, mult, c_pct, ret, t in rows:
            v = t["metrics"]["views"]
            print(f"{t['id']:24} {v:>9,} {mult:>5.2f}x {f1k:>7.2f} {c_pct:>5.2f}% {ret:>5.1f}%  {t['hook_type']} -> {t['cliffhanger_type']}")

        # Aggregate by cliffhanger_type & genre
        for dim in ("genre", "hook_type", "cliffhanger_type"):
            buckets: dict[str, list[float]] = {}
            for f1k, _mult, _c, _r, t in rows:
                buckets.setdefault(t.get(dim) or "unknown", []).append(f1k)
            ranked = sorted(((sum(vs) / len(vs), len(vs), k) for k, vs in buckets.items()), reverse=True)
            print(f"\nTop by {dim} (avg Follows/1K):")
            for avg_f, cnt, k in ranked:
                print(f"  • {k}: {avg_f:.2f} follows/1K (n={cnt})")

    if pending:
        print("\nPending Trials (awaiting Instagram stats):")
        for t in pending:
            print(f"  • {t['id']} ({t.get('genre')} | {t.get('hook_type')} -> {t.get('cliffhanger_type')})")


def main() -> None:
    parser = argparse.ArgumentParser(description="Mohtava Trial Reels Analytics & Audit")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_log = sub.add_parser("log", help="Log or update a Trial Reel's stats")
    p_log.add_argument("id", help="Unique trial id (e.g. saat-gomshodeh-ep1)")
    p_log.add_argument("--series", default=None, help="Series slug")
    p_log.add_argument("--ep", type=int, default=None, help="Episode number")
    p_log.add_argument("--date", default=None, help="YYYY-MM-DD")
    p_log.add_argument("--genre", default=None)
    p_log.add_argument("--hook", default=None)
    p_log.add_argument("--cliffhanger", default=None)
    p_log.add_argument("--dur", type=float, default=None, help="Video duration in seconds")
    p_log.add_argument("--model", default=None)
    p_log.add_argument("--views", type=int, default=None)
    p_log.add_argument("--likes", type=int, default=None)
    p_log.add_argument("--comments", type=int, default=None)
    p_log.add_argument("--shares", type=int, default=None)
    p_log.add_argument("--saves", type=int, default=None)
    p_log.add_argument("--follows", type=int, default=None)
    p_log.add_argument("--avg-watch", type=float, default=None, dest="avg_watch")
    p_log.add_argument("--notes", default=None)
    p_log.set_defaults(func=cmd_log)

    p_rep = sub.add_parser("report", help="Print ranked Trial performance & winning formulas")
    p_rep.set_defaults(func=cmd_report)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
