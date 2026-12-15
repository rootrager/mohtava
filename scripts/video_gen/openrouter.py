"""OpenRouter Video Generation Provider (implements VideoProvider)."""

import base64
import json
import mimetypes
import os
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional

from .base import GenerationRequest, JobStatus, ModelProfile, VideoProvider

BASE_URL = "https://openrouter.ai/api/v1"


def _encode_image_data_uri(path: Path) -> str:
    mime, _ = mimetypes.guess_type(str(path))
    mime = mime or "image/jpeg"
    b64 = base64.b64encode(path.read_bytes()).decode("ascii")
    return f"data:{mime};base64,{b64}"


class OpenRouterProvider(VideoProvider):
    name = "openrouter"

    def __init__(self, api_key: Optional[str] = None, app_title: str = "Mohtava"):
        self.api_key = api_key or os.getenv("OPENROUTER_API_KEY", "")
        self.app_title = app_title

    def _headers(self, auth: bool = True) -> dict[str, str]:
        h = {
            "Content-Type": "application/json",
            "X-Title": self.app_title,
        }
        if auth:
            if not self.api_key:
                raise RuntimeError("OPENROUTER_API_KEY is missing. Set it in .env first.")
            h["Authorization"] = f"Bearer {self.api_key}"
        return h

    def _request_json(self, method: str, path: str, payload: Optional[dict] = None, auth: bool = True) -> dict:
        url = f"{BASE_URL}{path}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(url, data=data, headers=self._headers(auth=auth), method=method)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            raise RuntimeError(f"OpenRouter HTTP {e.code} on {method} {path}: {body}") from e

    def list_models(self) -> list[ModelProfile]:
        raw = self._request_json("GET", "/videos/models", auth=False)
        profiles: list[ModelProfile] = []
        for m in raw.get("data", []):
            profiles.append(
                ModelProfile(
                    model_id=m["id"],
                    provider=self.name,
                    name=m.get("name", m["id"]),
                    resolutions=m.get("supported_resolutions") or [],
                    durations=m.get("supported_durations") or [],
                    aspect_ratios=m.get("supported_aspect_ratios") or [],
                    audio_support=bool(m.get("generate_audio")),
                    frame_images=m.get("supported_frame_images") or [],
                    pricing_skus=m.get("pricing_skus") or {},
                )
            )
        return profiles

    def estimate_cost(self, profile: ModelProfile, req: GenerationRequest) -> Optional[float]:
        skus = profile.pricing_skus or {}
        if not skus:
            return None

        res = req.resolution.lower()
        audio_tag = "with_audio" if (req.generate_audio and profile.audio_support) else "without_audio"

        # Candidate keys from most specific to generic
        candidates = [
            f"duration_seconds_{audio_tag}_{res}",
            f"duration_seconds_{res}",
            f"duration_seconds_{audio_tag}",
            "duration_seconds",
            f"cents_per_video_output_second_{res}",
            f"cents_per_second_output_high_{res}",
            f"cents_per_second_output_low_{res}",
            f"cents_per_second_output_{res}",
            "cents_per_second_output",
        ]
        for key in candidates:
            if key in skus:
                val = float(skus[key])
                per_sec_usd = (val / 100.0) if key.startswith("cents_") else val
                return round(per_sec_usd * req.duration, 4)

        return None

    def submit(self, req: GenerationRequest) -> JobStatus:
        payload: dict = {
            "model": req.model_id,
            "prompt": req.prompt,
            "duration": req.duration,
            "resolution": req.resolution,
            "aspect_ratio": req.aspect_ratio,
        }
        if req.generate_audio is not None:
            payload["generate_audio"] = req.generate_audio
        if req.seed is not None:
            payload["seed"] = req.seed

        frame_images = []
        if req.first_frame_path:
            frame_images.append({
                "type": "image_url",
                "frame_type": "first_frame",
                "image_url": {"url": _encode_image_data_uri(req.first_frame_path)},
            })
        if req.last_frame_path:
            frame_images.append({
                "type": "image_url",
                "frame_type": "last_frame",
                "image_url": {"url": _encode_image_data_uri(req.last_frame_path)},
            })
        if frame_images:
            payload["frame_images"] = frame_images

        resp = self._request_json("POST", "/videos", payload=payload, auth=True)
        job_id = resp.get("id") or resp.get("job_id") or ""
        return JobStatus(
            job_id=job_id,
            status=resp.get("status", "pending"),
            raw=resp,
        )

    def poll(self, job_id: str) -> JobStatus:
        resp = self._request_json("GET", f"/videos/{job_id}", auth=True)
        status = (resp.get("status") or "unknown").lower()
        video_url = None
        # Handle common OpenRouter response shapes for output URLs
        outputs = resp.get("urls") or resp.get("unsigned_urls") or resp.get("outputs") or resp.get("data") or []
        if isinstance(outputs, list) and outputs:
            first = outputs[0]
            if isinstance(first, dict):
                video_url = first.get("url") or first.get("video_url")
            elif isinstance(first, str):
                video_url = first
        video_url = video_url or resp.get("video_url") or resp.get("url")

        usage = resp.get("usage") or {}
        cost = usage.get("cost") if isinstance(usage, dict) else resp.get("cost")
        err = resp.get("error")
        if isinstance(err, dict):
            err = err.get("message") or json.dumps(err)

        return JobStatus(
            job_id=job_id,
            status=status,
            video_url=video_url,
            cost_usd=float(cost) if cost is not None else None,
            error=str(err) if err else None,
            raw=resp,
        )

    def download(self, video_url: str, out_path: Path) -> Path:
        out_path.parent.mkdir(parents=True, exist_ok=True)
        headers = {"User-Agent": "Mohtava/1.0"}
        if "openrouter.ai" in video_url and self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        req = urllib.request.Request(video_url, headers=headers)
        with urllib.request.urlopen(req, timeout=180) as resp, open(out_path, "wb") as f:
            while True:
                chunk = resp.read(1 << 16)
                if not chunk:
                    break
                f.write(chunk)
        return out_path
