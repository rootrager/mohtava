"""Provider-agnostic interfaces for AI video generation."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional


@dataclass
class ModelProfile:
    model_id: str
    provider: str
    name: str
    resolutions: list[str] = field(default_factory=list)
    durations: list[int] = field(default_factory=list)
    aspect_ratios: list[str] = field(default_factory=list)
    audio_support: bool = False
    frame_images: list[str] = field(default_factory=list)
    pricing_skus: dict[str, str] = field(default_factory=dict)


@dataclass
class GenerationRequest:
    prompt: str
    model_id: str
    duration: int = 5
    resolution: str = "720p"
    aspect_ratio: str = "9:16"
    generate_audio: bool = False
    first_frame_path: Optional[Path] = None
    last_frame_path: Optional[Path] = None
    seed: Optional[int] = None


@dataclass
class JobStatus:
    job_id: str
    status: str  # pending | processing | completed | failed | cancelled | expired
    video_url: Optional[str] = None
    cost_usd: Optional[float] = None
    error: Optional[str] = None
    raw: dict = field(default_factory=dict)


class VideoProvider(ABC):
    """Abstract base class so OpenRouter, fal.ai, Higgsfield, or direct APIs plug in cleanly."""

    name: str = "base"

    @abstractmethod
    def list_models(self) -> list[ModelProfile]:
        """Fetch live video models and capabilities."""

    @abstractmethod
    def estimate_cost(self, profile: ModelProfile, req: GenerationRequest) -> Optional[float]:
        """Estimate USD cost before submitting a job (None if token-based/unknown)."""

    @abstractmethod
    def submit(self, req: GenerationRequest) -> JobStatus:
        """Submit an async video generation job."""

    @abstractmethod
    def poll(self, job_id: str) -> JobStatus:
        """Check status of an existing job."""

    @abstractmethod
    def download(self, video_url: str, out_path: Path) -> Path:
        """Download completed MP4 to local disk."""
