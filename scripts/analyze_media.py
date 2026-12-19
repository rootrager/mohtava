#!/usr/bin/env python3
"""
Download an Instagram Reel/video using yt-dlp (with browser cookies),
extract keyframes with ffmpeg, and transcribe audio with faster-whisper.

Outputs a ready-to-inspect bundle in outputs/media/<shortcode>/:
  - video.mp4
  - info.json (caption, duration, uploader, etc.)
  - transcript.txt (timestamped transcript)
  - frames/frame_001.jpg ... (keyframes for Vision LLM inspection)
  - summary.json (paths to all extracted assets)
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MEDIA_DIR = ROOT / "outputs" / "media"


def extract_shortcode(url: str) -> str:
    match = re.search(r"/(?:reel|p|tv)/([A-Za-z0-9_-]+)", url)
    if match:
        return match.group(1)
    return re.sub(r"[^A-Za-z0-9_-]", "_", url)[-24:]


def run(cmd: list[str], check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, check=check, capture_output=True, text=True)


def download_video(url: str, out_dir: Path, browser: str) -> tuple[Path, dict]:
    out_template = str(out_dir / "video.%(ext)s")
    cmd = [
        "yt-dlp",
        "--cookies-from-browser", browser,
        "--write-info-json",
        "--merge-output-format", "mp4",
        "-o", out_template,
        url,
    ]
    proc = run(cmd, check=False)
    if proc.returncode != 0:
        # Retry without browser cookies (works for public reels)
        cmd_public = [
            "yt-dlp",
            "--write-info-json",
            "--merge-output-format", "mp4",
            "-o", out_template,
            url,
        ]
        proc2 = run(cmd_public, check=False)
        if proc2.returncode != 0:
            raise RuntimeError(f"yt-dlp failed:\n{proc.stderr}\n{proc2.stderr}")

    video_path = out_dir / "video.mp4"
    if not video_path.exists():
        candidates = list(out_dir.glob("video.*"))
        mp4s = [p for p in candidates if p.suffix in {".mp4", ".mkv", ".webm"}]
        if not mp4s:
            raise FileNotFoundError(f"No video file downloaded in {out_dir}")
        video_path = mp4s[0]

    info = {}
    info_files = list(out_dir.glob("*.info.json"))
    if info_files:
        info = json.loads(info_files[0].read_text(encoding="utf-8"))

    return video_path, info


def extract_keyframes(video_path: Path, frames_dir: Path, max_frames: int = 10) -> list[str]:
    frames_dir.mkdir(parents=True, exist_ok=True)
    for old_frame in frames_dir.glob("frame_*.jpg"):
        old_frame.unlink(missing_ok=True)
    # Get duration via ffprobe
    probe = run([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(video_path)
    ], check=False)
    try:
        duration = float(probe.stdout.strip())
    except ValueError:
        duration = 30.0

    # Sample evenly across the video, always capturing the opening hook
    fps = max(0.1, min(1.0, max_frames / max(duration, 1.0)))
    run([
        "ffmpeg", "-y", "-i", str(video_path),
        "-vf", f"fps={fps},scale=720:-1",
        "-frames:v", str(max_frames),
        str(frames_dir / "frame_%03d.jpg"),
    ])
    return sorted(str(p) for p in frames_dir.glob("frame_*.jpg"))


def transcribe_audio(video_path: Path, out_dir: Path, model_size: str, language: str | None) -> str:
    audio_path = out_dir / "audio.wav"
    run([
        "ffmpeg", "-y", "-i", str(video_path),
        "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
        str(audio_path),
    ], check=False)

    if not audio_path.exists() or audio_path.stat().st_size < 1000:
        return "(No audio track detected)"

    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return "(faster-whisper not installed — run scripts/setup_venv.sh)"

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, info = model.transcribe(
        str(audio_path),
        language=language if language and language != "auto" else None,
        vad_filter=True,
    )
    lines = [f"[Detected language: {info.language} ({info.language_probability:.2f})]"]
    for seg in segments:
        lines.append(f"[{seg.start:05.1f}s - {seg.end:05.1f}s] {seg.text.strip()}")

    transcript = "\n".join(lines)
    (out_dir / "transcript.txt").write_text(transcript, encoding="utf-8")
    return transcript


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare Instagram video for AI scenario analysis")
    parser.add_argument("url", help="Instagram Reel or Post URL")
    parser.add_argument(
        "--browser",
        default=f"chromium:{Path.home() / '.config/net.imput.helium/Default'}",
        help="Browser for yt-dlp cookies (defaults to Helium profile)",
    )
    parser.add_argument("--whisper-model", default="small", help="faster-whisper model size (tiny, base, small, medium)")
    parser.add_argument("--lang", default="auto", help="Language code (fa, en, auto)")
    parser.add_argument("--max-frames", type=int, default=10, help="Max keyframes to extract")
    args = parser.parse_args()

    shortcode = extract_shortcode(args.url)
    out_dir = MEDIA_DIR / shortcode
    out_dir.mkdir(parents=True, exist_ok=True)

    video_path, info = download_video(args.url, out_dir, args.browser)
    frames = extract_keyframes(video_path, out_dir / "frames", args.max_frames)
    transcript = transcribe_audio(video_path, out_dir, args.whisper_model, args.lang)

    summary = {
        "shortcode": shortcode,
        "url": args.url,
        "uploader": info.get("uploader") or info.get("channel") or "",
        "duration_sec": info.get("duration"),
        "caption": info.get("description") or "",
        "video_path": str(video_path),
        "transcript_path": str(out_dir / "transcript.txt"),
        "transcript": transcript,
        "frames": frames,
    }
    summary_path = out_dir / "summary.json"
    summary_path.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
