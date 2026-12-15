# Viral AI Serial Drama — Trial Reels Playbook

This skill combines:
1. Reverse-engineering of 7 high-performing Instagram Trial Reels (`DfprQV_NlOe` 160K likes / 68K comments, `DepALVGNgtn` 151K likes / 48K comments, `DfguJP4xOwa` 131K likes / 24K comments, `DeMN5cTtlSi` 67K likes, `Df1H8NPtduk` 43K likes, `Df3oEpyOZLG` 33K likes, `Dgo7pfotF41` 14K likes).
2. Screenwriting & retention frameworks (Behind the Curtain, Kallaway, Bookfox, Daniel Bitton, Torsten Roscoe).
3. `ig-reel` / `ig-caption` / `ig-viral` rules from `skills/instagram-agent-skill/`.

---

## 1. Core Strategy: Instagram Trial Serials
- **Goal:** Maximize Watch Time (60–120s) and Comment velocity on non-follower Trial Reels.
- **Genre:** Turkish/Iranian-style moral & class-contrast micro-dramas (rich/powerful vs. humble/wronged).
- **Target Emotion (Lock at Top of Script):** Injustice anger + empathy/heartache + curiosity ("will justice happen?").

---

## 2. Scriptwriting Rules (Before Writing Any Scene)
1. **Structure Before Dialogue (Behind the Curtain):** Write one-line **Story Beats** (visual action + lighting/location shift + facial reaction) first. Dialogue is secondary; AI video excels at visual tension and micro-expressions, not long speeches.
2. **Enter Late, Leave Early (Bookfox):** Start directly inside the conflict (no greetings, no walking-in filler). Cut immediately at the climax/cliffhanger.
3. **Scene Engine (Bookfox):** Every scene needs a hidden driver — a lie, a secret identity, an unfair rule, or a dropped object (e.g., wallet, stolen food, forbidden tap water).
4. **Hook + Supporting Hook + Rehooks (Daniel Bitton & Kallaway):**
   - `0:00–0:03` **Visual Class-Contrast Hook:** Show both poles in frame 1 (luxury suit/mansion/bodyguard vs. shoe-shiner/maid/wheelchair child).
   - `0:03–0:07` **Supporting Hook:** Break the viewer's first assumption or raise the stakes.
   - **Rehook every 10–15s:** End each beat with a micro-question or visual reveal that pulls into the next beat.
5. **3-Question Survival Gate (Bookfox — Also Saves AI Budget):** Before generating any 5s AI clip, verify:
   - What breaks if this shot is removed?
   - What changed from start to end of this shot?
   - How does it push the plot forward?
   If weak, cut or merge the shot.
6. **Follow-Worthy Cliffhanger (NOT Just an Open Ending):**
   - An open ending alone makes viewers scroll away. To compel a **Follow** on a Trial Reel, the final 3–5 seconds MUST deliver a **Second Twist / Escalated Shock** + an **explicit spoken or on-screen Follow/Part-2 trigger** (e.g., *Arman doesn't just show the watch—he pulls out the hidden receipt with someone else's name on it, or Leila drops a shocking counter-secret: «اگه بدونی برای کی قرض گرفتم...»*, followed by a crisp cue: «قسمت ۲ فردا همینجا — فالو کن تا از دستت نره»).
   - Pair with a single comment keyword in the caption (`قسمت بعدی` or `به نظرت حق با کیه؟`) and max 5 relevant hashtags.

---

## 3. Structural Remix / Format Clone Mode (Link -> Clone with New Cast & Setting)
When the user provides a viral Reel URL and asks to recreate it (no need to invent a plot from scratch):
1. **Extract the Skeleton:** Download (`yt-dlp`), extract keyframes (`ffmpeg`), and capture beat timing, camera angles, emotional turns, and cliffhanger structure.
2. **Keep 100% of the Proven Mechanics:** Preserve the exact scene count, shot pacing, class/emotional contrast, reveal timing, and cliffhanger beat.
3. **Swap the Skin Completely:** Replace **characters** (new faces, ages, relationships), **setting/location** (e.g., mansion -> luxury clinic / restaurant / tailoring shop / car showroom), **object anchor** (e.g., watch -> ring / envelope / car key), and write fresh **natural Tehran Persian dialogue** + a **Follow-Worthy Cliffhanger**.
4. **Output Ready-to-Generate Prompts:** Deliver a locked Visual Bible + scene-by-scene 10s English prompts (with explicit Persian dialogue) ready for Google Flow Omni 1.2 Flash or OpenRouter.

## 4. Production & Model Mapping (Hybrid Workflow)

- **Visuals (AI Video via OpenRouter — Silent/Ambient):**
  - **Budget / Testing:** `google/veo-3.1-lite` (720p/1080p, `generate_audio=false`) or `x-ai/grok-imagine-video-1.5-lite` (720p, up to 15s).
  - **Character Consistency & Frame Control (`first_frame` / `last_frame`):** `google/gemini-omni-1.2-flash` or `bytedance/seedance-2.5`.
  - **Hero Close-ups / Night Lighting / Micro-expressions:** `google/veo-3.1-fast`.
- **Persian Audio & Subtitles (Coded Pipeline — Free & Accurate):**
  - Never rely on AI video models for Persian speech or Persian on-screen text.
  - Assemble clips, add Persian voiceover/TTS, emotional music, and clean Persian subtitles inside the safe zone (`1080×1920`, `y=230..1440`, right `230px` clear, ≤6 words/card) using `scripts/edit_reel.py` / FFmpeg / Hyperframes.
