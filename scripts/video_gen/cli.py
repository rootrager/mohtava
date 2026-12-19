#!/usr/bin/env python3
"""
Provider-agnostic CLI for AI Video Generation (Mohtava).

Usage:
  .venv/bin/python -m scripts.video_gen.cli models --filter google
  .venv/bin/python -m scripts.video_gen.cli estimate --model google/veo-3.1-lite --dur 5 --res 720p --no-audio
  .venv/bin/python -m scripts.video_gen.cli generate \
    --model google/veo-3.1-lite --dur 5 --res 720p --ratio 9:16 --no-audio \
    --prompt "..." --out studio/raw_footage/test/01.mp4 [--ref series/saat-gomshodeh/refs/arman.jpg]
"""

import argparse
import os
import sys
import time
from pathlib import Path

from .base import GenerationRequest, VideoProvider
from .openrouter import OpenRouterProvider

ROOT = Path(__file__).resolve().parent.parent.parent


def load_dotenv(env_path: Path = ROOT / ".env") -> None:
    if not env_path.exists():
        return
    for line in env_path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def get_provider(name: str) -> VideoProvider:
    providers: dict[str, type[VideoProvider]] = {
        "openrouter": OpenRouterProvider,
        # Future providers plug in here:
        # "fal": FalProvider,
        # "higgsfield": HiggsfieldProvider,
    }
    cls = providers.get(name.lower())
    if not cls:
        print(f"Unknown provider '{name}'. Available: {list(providers)}", file=sys.stderr)
        sys.exit(1)
    return cls()


def usd_to_toman(usd: float) -> int:
    rate = float(os.getenv("USD_TO_TOMAN", "290000"))
    return int(round(usd * rate))


def cmd_models(args: argparse.Namespace) -> None:
    provider = get_provider(args.provider)
    models = provider.list_models()
    if args.filter:
        q = args.filter.lower()
        models = [m for m in models if q in m.model_id.lower() or q in m.name.lower()]

    print(f"=== {provider.name.upper()} LIVE VIDEO MODELS ({len(models)}) ===")
    for m in models:
        req_sample = GenerationRequest(prompt="", model_id=m.model_id, duration=5, resolution="720p", generate_audio=False)
        est = provider.estimate_cost(m, req_sample)
        est_str = f"${est:.3f} (~{usd_to_toman(est):,} T)" if est is not None else "token/dynamic"
        durs = f"{min(m.durations)}..{max(m.durations)}s" if m.durations else "N/A"
        print(f"• {m.model_id:38} | res={','.join(m.resolutions) or 'N/A':18} | dur={durs:8} | ref={','.join(m.frame_images) or '-':15} | 5s@720p: {est_str}")


def cmd_estimate(args: argparse.Namespace) -> None:
    provider = get_provider(args.provider)
    models = {m.model_id: m for m in provider.list_models()}
    profile = models.get(args.model)
    if not profile:
        print(f"Model '{args.model}' not found on {provider.name}.", file=sys.stderr)
        sys.exit(1)

    req = GenerationRequest(
        prompt="",
        model_id=args.model,
        duration=args.dur,
        resolution=args.res,
        aspect_ratio=args.ratio,
        generate_audio=not args.no_audio,
    )
    est = provider.estimate_cost(profile, req)
    print(f"Model:      {profile.model_id} ({profile.name})")
    print(f"Settings:   {args.dur}s | {args.res} | {args.ratio} | audio={'off' if args.no_audio else 'on'}")
    if est is not None:
        print(f"Est. Cost:  ${est:.4f} (~{usd_to_toman(est):,} Toman)")
    else:
        print(f"Est. Cost:  Dynamic/token-based (SKUs: {profile.pricing_skus})")


def cmd_generate(args: argparse.Namespace) -> None:
    provider = get_provider(args.provider)
    models = {m.model_id: m for m in provider.list_models()}
    profile = models.get(args.model)
    if not profile:
        print(f"Model '{args.model}' not found on {provider.name}.", file=sys.stderr)
        sys.exit(1)

    first_frame = Path(args.ref).resolve() if args.ref else None
    last_frame = Path(args.last_ref).resolve() if args.last_ref else None
    if first_frame and not first_frame.exists():
        print(f"Reference image not found: {first_frame}", file=sys.stderr)
        sys.exit(1)
    if last_frame and not last_frame.exists():
        print(f"Last-frame reference image not found: {last_frame}", file=sys.stderr)
        sys.exit(1)

    req = GenerationRequest(
        prompt=args.prompt,
        model_id=args.model,
        duration=args.dur,
        resolution=args.res,
        aspect_ratio=args.ratio,
        generate_audio=not args.no_audio,
        first_frame_path=first_frame,
        last_frame_path=last_frame,
        seed=args.seed,
    )

    est = provider.estimate_cost(profile, req)
    if est is not None:
        print(f"💰 Estimated cost: ${est:.4f} (~{usd_to_toman(est):,} Toman)")
    else:
        print(f"💰 Estimated cost: dynamic ({profile.pricing_skus})")

    if not args.yes:
        ans = input("Proceed with generation? [y/N]: ").strip().lower()
        if ans != "y":
            print("Cancelled.")
            return

    print(f"🚀 Submitting job to {provider.name} ({args.model})...")
    job = provider.submit(req)
    print(f"🆔 Job ID: {job.job_id} (status: {job.status})")

    deadline = time.time() + args.timeout
    while time.time() < deadline:
        time.sleep(args.poll_interval)
        st = provider.poll(job.job_id)
        print(f"⏳ [{st.job_id}] status={st.status}")
        if st.status in ("completed", "succeeded", "done"):
            if not st.video_url:
                print(f"❌ Completed but no video_url found in response: {st.raw}", file=sys.stderr)
                sys.exit(1)
            out_path = Path(args.out).resolve()
            print(f"⬇️ Downloading MP4 -> {out_path}")
            provider.download(st.video_url, out_path)
            if st.cost_usd is not None:
                print(f"💵 Actual cost: ${st.cost_usd:.4f} (~{usd_to_toman(st.cost_usd):,} Toman)")
            print(f"✅ Saved: {out_path}")
            return
        if st.status in ("failed", "cancelled", "expired", "error"):
            print(f"❌ Job {st.status}: {st.error}", file=sys.stderr)
            sys.exit(1)

    print(f"⚠️ Timed out after {args.timeout}s. Job ID: {job.job_id}", file=sys.stderr)
    sys.exit(1)


def main() -> None:
    load_dotenv()
    parser = argparse.ArgumentParser(description="Mohtava AI Video Generation CLI")
    parser.add_argument("--provider", default="openrouter", help="Provider name (default: openrouter)")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_m = sub.add_parser("models", help="List live video models and capabilities")
    p_m.add_argument("--filter", default=None, help="Filter by model id or name")
    p_m.set_defaults(func=cmd_models)

    p_e = sub.add_parser("estimate", help="Estimate generation cost before submitting")
    p_e.add_argument("--model", required=True)
    p_e.add_argument("--dur", type=int, default=5)
    p_e.add_argument("--res", default="720p")
    p_e.add_argument("--ratio", default="9:16")
    p_e.add_argument("--no-audio", action="store_true")
    p_e.set_defaults(func=cmd_estimate)

    p_g = sub.add_parser("generate", help="Submit a video job, poll until ready, and download MP4")
    p_g.add_argument("--model", required=True)
    p_g.add_argument("--prompt", required=True)
    p_g.add_argument("--out", required=True, help="Output MP4 path")
    p_g.add_argument("--dur", type=int, default=5)
    p_g.add_argument("--res", default="720p")
    p_g.add_argument("--ratio", default="9:16")
    p_g.add_argument("--no-audio", action="store_true")
    p_g.add_argument("--ref", default=None, help="First-frame reference image path")
    p_g.add_argument("--last-ref", default=None, help="Last-frame reference image path")
    p_g.add_argument("--seed", type=int, default=None)
    p_g.add_argument("--poll-interval", type=int, default=15)
    p_g.add_argument("--timeout", type=int, default=600)
    p_g.add_argument("--yes", "-y", action="store_true", help="Skip confirmation prompt")
    p_g.set_defaults(func=cmd_generate)

    args = parser.parse_args()
    args.func(args)


if __name__ == "__main__":
    main()
