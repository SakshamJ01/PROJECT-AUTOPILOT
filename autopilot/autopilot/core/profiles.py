"""Format profiles — Phase 3.
Extensible profile mechanism for content formats.
"""
from __future__ import annotations
from pydantic import BaseModel, Field
from typing import List, Optional


class ProfileConfig(BaseModel):
    profile_id: str = "short_vertical"
    target_duration_sec: float = 35.0
    tone: str = "clear_direct"
    scene_expectations: int = 6
    cta_required: bool = True
    title_style: str = "direct"
    pacing_params: dict = Field(default_factory=lambda: {
        "max_scene_sec": 15.0,
        "voice_tempo": 1.12,
        "dead_air_padding_sec": 0.15,
        "wpm_target": 160,
    })
    allowed_scene_types: List[str] = Field(default_factory=lambda: ["talking_head", "broll", "text", "montage"])
    visual_policy: str = "real_video_only"  # Prohibits static 2D slide decks for viral shorts
    caption_engine: str = "kinetic_ass_highlight"  # Word-level highlight in safe zone (MarginV=420)
    bgm_ducking_volume: float = 0.18  # -15 dB ducked under speech


PROFILES = {
    "short_vertical": ProfileConfig(profile_id="short_vertical"),
    "viral_short_vertical": ProfileConfig(
        profile_id="viral_short_vertical",
        target_duration_sec=32.0,
        tone="high_energy_viral",
        scene_expectations=6,
        cta_required=True,
        title_style="hook_first",
        pacing_params={
            "max_scene_sec": 6.5,
            "voice_tempo": 1.15,
            "dead_air_padding_sec": 0.15,
            "wpm_target": 165,
        },
        visual_policy="real_video_only",
        caption_engine="kinetic_ass_highlight",
        bgm_ducking_volume=0.18,
    ),
}
