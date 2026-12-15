# Mohtava — Instagram Content Creation Harness (Hermes Agent)

This workspace is a two-agent Harness built for **Hermes Agent** to turn saved Instagram Reels/videos into reusable production skills, Persian scenarios, and **Google Flow (Omni)** video generation prompts.

## Architecture

1. **Agent 1 (`ig-analyzer`)**:
   - Connects to the user's logged-in browser (`hermes browser` / Chrome profile) and opens Instagram Saved (`https://www.instagram.com/<username>/saved/`).
   - Collects new Reel/post URLs not yet listed in `state/analyzed_videos.json`.
   - Runs `.venv/bin/python scripts/analyze_media.py <url>` for each video to download the media (using browser cookies via `yt-dlp`), extract keyframes (`ffmpeg`), and transcribe audio (`faster-whisper`).
   - Inspects the keyframes + transcript + caption to break down the **3-second hook, scenario structure, pacing, visual direction, retention tricks, and CTA**.
   - Saves a detailed report to `outputs/analyses/<shortcode>.md`.
   - Synthesizes or updates reusable skill files in `skills/learned/<pattern-name>.md`.
   - Updates `state/analyzed_videos.json` only after both the analysis report and skill update are verified.

2. **Agent 2 (`ig-creator`)**:
   - Reads the user's topic/goal and loads relevant skills from `skills/learned/`, plus `skills/google-flow-omni/SKILL.md` and the installed `persian-writing` skill.
   - Produces:
     1. A natural, conversational **Persian Instagram Scenario** (Hook, Scene-by-Scene breakdown, Spoken Persian script, On-screen text, CTA).
     2. Copy-ready **Google Flow (Omni)** scene-by-scene English prompts (subject, setting, lighting, camera movement, continuity, audio/dialogue cues).
   - Saves the final output to `outputs/scenarios/<slug>.md`.

## Verification Gates
- **Agent 1** must never mark a video as `done` in `state/analyzed_videos.json` unless `outputs/analyses/<shortcode>.md` exists and at least one file in `skills/learned/` was created or updated.
- **Agent 2** must never deliver a scenario without: (a) natural spoken Persian (no robotic translation), (b) a 3-second visual+verbal hook, and (c) scene-by-scene Google Flow Omni prompts matching every scene.
