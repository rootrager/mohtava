#!/usr/bin/env python3
"""
Reusable Instagram Reels Auto-Editor for Google Flow (Omni) clips:
- Sorts clips naturally (scene1, scene2, ...)
- Stitches with cinematic short crossfade (video + audio)
- Normalizes audio to Instagram Reels standard (-14 LUFS)
- Upscales cleanly to 1080x1920 (9:16)
- Auto-generates RTL Persian subtitles (.ass with Vazirmatn Bold) via faster-whisper
- Burns subtitles with libass and exports Reels-ready H.264 MP4
"""

import argparse
import re
import shutil
import subprocess
import sys
from pathlib import Path


def natural_key(path: Path):
    return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", path.name)]


def get_duration(path: Path) -> float:
    out = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path)
    ], text=True).strip()
    return float(out)


def fmt_ass_time(sec: float) -> str:
    h = int(sec // 3600)
    m = int((sec % 3600) // 60)
    s = sec % 60
    return f"{h}:{m:02d}:{s:05.2f}"


def stitch_clips(
    clips: list[Path],
    out_path: Path,
    fade: float = 0.25,
    grade: bool = True,
    endcard_dur: float = 0.0,
    endcard_title: str = "ادامهٔ داستان در قسمت ۲",
    endcard_cta: str = "فالو کن تا قسمت بعدی رو از دست ندی",
    endcard_sub: str = "کامنت کن: قسمت بعدی",
    font: str = "Noto Sans Arabic",
) -> None:
    durations = [get_duration(c) for c in clips]
    cmd = ["ffmpeg", "-y", "-loglevel", "warning"]
    for c in clips:
        cmd += ["-i", str(c)]

    grade_f = ",eq=contrast=1.04:saturation=1.05:brightness=-0.01,unsharp=5:5:0.4:5:5:0.0" if grade else ""
    n = len(clips)

    v_filters = []
    a_filters = []
    for i in range(n):
        v_filters.append(f"[{i}:v]scale=1080:1920:flags=lanczos,fps=30,settb=AVTB{grade_f},format=yuv420p[v{i}]")
        a_filters.append(f"[{i}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo[a{i}]")

    if n == 1:
        v_prev = "v0"
        a_prev = "a0"
        total_dur = durations[0]
    else:
        v_prev = "v0"
        a_prev = "a0"
        offset = 0.0
        for i in range(1, n):
            offset += durations[i - 1] - fade
            v_next = f"vx{i}"
            a_next = f"ax{i}"
            v_filters.append(f"[{v_prev}][v{i}]xfade=transition=fade:duration={fade:.3f}:offset={offset:.3f}[{v_next}]")
            a_filters.append(f"[{a_prev}][a{i}]acrossfade=d={fade:.3f}:c1=tri:c2=tri[{a_next}]")
            v_prev = v_next
            a_prev = a_next
        total_dur = sum(durations) - fade * (n - 1)

    endcard_ass = None
    if endcard_dur > 0:
        endcard_ass = out_path.with_suffix(".endcard.ass")
        ass_content = f"""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: EndTitle,{font},74,&H0038D0FF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,4,3,5,80,80,0,1
Style: EndCTA,{font},58,&H00FFFFFF,&H0000FFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,3,2,5,80,80,0,1
Style: EndSub,{font},46,&H00C8C8D2,&H0000FFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,2,1,5,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:00.15,{fmt_ass_time(endcard_dur)},EndTitle,,0,0,0,,{{\\pos(540,780)\\fad(250,250)}}{endcard_title}
Dialogue: 0,0:00:00.40,{fmt_ass_time(endcard_dur)},EndCTA,,0,0,0,,{{\\pos(540,940)\\fad(300,250)}}{endcard_cta}
Dialogue: 0,0:00:00.70,{fmt_ass_time(endcard_dur)},EndSub,,0,0,0,,{{\\pos(540,1090)\\fad(300,250)}}{endcard_sub}
"""
        endcard_ass.write_text(ass_content, encoding="utf-8")
        escaped_ass = str(endcard_ass).replace("\\", "/").replace(":", "\\:")

        # Dark cinematic card + subtle bass impact sting
        v_filters.append(
            f"color=c=#0B0B10:s=1080x1920:r=30:d={endcard_dur:.3f},settb=AVTB,"
            f"ass='{escaped_ass}',format=yuv420p[vend]"
        )
        ec_offset = max(0.0, total_dur - fade)
        v_filters.append(
            f"[{v_prev}][vend]xfade=transition=fade:duration={fade:.3f}:offset={ec_offset:.3f}[vout]"
        )
        # Synthesize a soft low cinematic bass boom (55Hz decaying sine) for the cliffhanger sting
        a_filters.append(
            f"aevalsrc=0.35*sin(2*PI*55*t)*exp(-2.8*t):s=48000:c=stereo:d={endcard_dur:.3f}[aend]"
        )
        a_filters.append(
            f"[{a_prev}][aend]acrossfade=d={fade:.3f}:c1=tri:c2=tri,loudnorm=I=-14:TP=-1.5:LRA=11[aout]"
        )
    else:
        fade_out_st = max(0.0, total_dur - 0.4)
        v_filters.append(f"[{v_prev}]fade=t=out:st={fade_out_st:.3f}:d=0.4[vout]")
        a_filters.append(f"[{a_prev}]afade=t=out:st={fade_out_st:.3f}:d=0.4,loudnorm=I=-14:TP=-1.5:LRA=11[aout]")

    filter_complex = ";".join(v_filters + a_filters)
    cmd += [
        "-filter_complex", filter_complex,
        "-map", "[vout]", "-map", "[aout]",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "18",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        str(out_path),
    ]
    subprocess.run(cmd, check=True)
    if endcard_ass:
        endcard_ass.unlink(missing_ok=True)


def generate_persian_ass(video_path: Path, ass_path: Path, model_size: str = "small") -> list[tuple[float, float, str]]:
    from faster_whisper import WhisperModel

    wav_path = ass_path.with_suffix(".wav")
    subprocess.run([
        "ffmpeg", "-y", "-i", str(video_path),
        "-vn", "-acodec", "pcm_s16le", "-ar", "16000", "-ac", "1",
        str(wav_path),
    ], check=True, capture_output=True)

    import wave
    import numpy as np

    with wave.open(str(wav_path), "rb") as wf:
        pcm = wf.readframes(wf.getnframes())
    audio_np = np.frombuffer(pcm, dtype=np.int16).astype(np.float32) / 32768.0

    model = WhisperModel(model_size, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio_np, language="fa", vad_filter=True)
    subs = [(seg.start, seg.end, seg.text.strip()) for seg in segments if seg.text.strip()]
    wav_path.unlink(missing_ok=True)

    header = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: ReelsFA,Noto Sans Arabic,64,&H00FFFFFF,&H0000FFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,4,2,2,80,80,340,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = [header]
    for start, end, text in subs:
        # Clean punctuation & wrap cleanly for vertical 9:16
        clean = text.replace("\n", " ").strip()
        lines.append(f"Dialogue: 0,{fmt_ass_time(start)},{fmt_ass_time(end)},ReelsFA,,0,0,0,,{clean}\n")

    ass_path.write_text("".join(lines), encoding="utf-8")
    return subs


def burn_subtitles(video_in: Path, ass_path: Path, video_out: Path) -> None:
    escaped = str(ass_path).replace("\\", "/").replace(":", "\\:")
    subprocess.run([
        "ffmpeg", "-y", "-i", str(video_in),
        "-vf", f"ass='{escaped}'",
        "-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "18",
        "-c:a", "copy",
        "-movflags", "+faststart",
        str(video_out),
    ], check=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Auto-edit Omni clips into a Reels-ready Persian video")
    parser.add_argument("input_dir", help="Folder containing scene MP4 clips")
    parser.add_argument("--out", default=None, help="Output MP4 path (default: <input_dir>/reel_final.mp4)")
    parser.add_argument("--fade", type=float, default=0.25, help="Crossfade duration in seconds (default: 0.25)")
    parser.add_argument("--no-subs", action="store_true", help="Skip Persian auto-subtitles")
    parser.add_argument("--no-grade", action="store_true", help="Skip cinematic color grade & sharpen")
    parser.add_argument("--no-endcard", action="store_true", help="Disable Follow-Hook endcard")
    parser.add_argument("--endcard-dur", type=float, default=2.8, help="Follow-Hook endcard duration in seconds (default: 2.8)")
    parser.add_argument("--endcard-title", default="ادامهٔ داستان در قسمت ۲", help="Endcard main Persian headline")
    parser.add_argument("--endcard-cta", default="فالو کن تا قسمت بعدی رو از دست ندی", help="Endcard follow CTA line")
    parser.add_argument("--endcard-sub", default="کامنت کن: قسمت بعدی", help="Endcard secondary comment CTA")
    parser.add_argument("--whisper-model", default="small", help="faster-whisper model size")
    args = parser.parse_args()

    in_dir = Path(args.input_dir).resolve()
    clips = sorted(
        [p for p in in_dir.glob("*.mp4") if not p.name.startswith("reel_")],
        key=natural_key,
    )
    if not clips:
        print(f"No .mp4 clips found in {in_dir}", file=sys.stderr)
        sys.exit(1)

    out_path = Path(args.out).resolve() if args.out else (in_dir / "reel_final.mp4")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    stitched_path = in_dir / "reel_stitched_nosubs.mp4"

    endcard_dur = 0.0 if args.no_endcard else args.endcard_dur
    print(f"🎬 Stitching {len(clips)} clips: {[c.name for c in clips]} (endcard={endcard_dur}s)")
    stitch_clips(
        clips,
        stitched_path,
        fade=args.fade,
        grade=not args.no_grade,
        endcard_dur=endcard_dur,
        endcard_title=args.endcard_title,
        endcard_cta=args.endcard_cta,
        endcard_sub=args.endcard_sub,
    )

    if args.no_subs:
        shutil.move(str(stitched_path), str(out_path))
        print(f"✅ Done (no subs): {out_path}")
        return

    ass_path = in_dir / "reel_subtitles.ass"
    print("🗣️ Transcribing Persian audio with faster-whisper...")
    subs = generate_persian_ass(stitched_path, ass_path, model_size=args.whisper_model)
    print(f"📝 Generated {len(subs)} Persian subtitle lines:")
    for s, e, t in subs:
        print(f"   [{s:05.2f}s - {e:05.2f}s] {t}")

    if subs:
        print("🔥 Burning Persian subtitles...")
        burn_subtitles(stitched_path, ass_path, out_path)
        stitched_path.unlink(missing_ok=True)
    else:
        print("⚠️ No speech detected — keeping stitched video without subtitles.")
        shutil.move(str(stitched_path), str(out_path))

    print(f"✅ Final Reels video ready: {out_path}")


if __name__ == "__main__":
    main()
