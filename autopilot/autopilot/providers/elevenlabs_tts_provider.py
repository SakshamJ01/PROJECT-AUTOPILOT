"""ElevenLabs TTS Provider — High-quality neural voice synthesis via ElevenLabs API."""
from __future__ import annotations

import hashlib
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Optional

from autopilot.core.config import CONFIG
from autopilot.providers.contracts import (
    CapabilityMetadata,
    CostUsageMetadata,
    ProviderErrorType,
    ProviderHealth,
    TTSProvenance,
    TTSProvider,
    write_tts_provenance,
)


class ElevenLabsTTSProvider(TTSProvider):
    provider_name = "elevenlabs"
    capability = CapabilityMetadata(
        max_resolution="1080p",
        supports_9_16=True,
        local_only=False,
        license_note="ElevenLabs cloud neural TTS; requires ELEVENLABS_API_KEY",
    )
    error_type = ProviderErrorType.UNCONFIGURED
    cost_meta = CostUsageMetadata(estimated_usd=0.01, provider_type="cloud_paid")

    # Default punchy narrator voice (Adam)
    DEFAULT_VOICE_ID = "pNInz6obpgDQGcFmaJgB"
    DEFAULT_MODEL_ID = "eleven_multilingual_v2"

    def __init__(
        self,
        api_key: Optional[str] = None,
        default_voice: Optional[str] = None,
        model_id: Optional[str] = None,
        timeout: float = 45.0,
    ) -> None:
        self.api_key = (
            api_key
            if api_key is not None
            else (
                os.getenv("ELEVENLABS_API_KEY")
                or os.getenv("AUTOPILOT_ELEVENLABS_API_KEY")
                or getattr(CONFIG, "elevenlabs_api_key", "")
                or ""
            )
        )
        self.default_voice = (
            default_voice
            or os.getenv("ELEVENLABS_VOICE_ID")
            or getattr(CONFIG, "elevenlabs_voice_id", None)
            or self.DEFAULT_VOICE_ID
        )
        self.model_id = (
            model_id
            or os.getenv("ELEVENLABS_MODEL_ID")
            or getattr(CONFIG, "elevenlabs_model_id", None)
            or self.DEFAULT_MODEL_ID
        )
        self.timeout = timeout

    def health_check(self) -> ProviderHealth:
        if not self.api_key:
            return ProviderHealth(
                healthy=False,
                provider_name=self.provider_name,
                error="ELEVENLABS_API_KEY is not configured.",
                details={"key_present": False},
            )
        req = urllib.request.Request(
            "https://api.elevenlabs.io/v1/user",
            headers={"xi-api-key": self.api_key, "Accept": "application/json"},
            method="GET",
        )
        try:
            with urllib.request.urlopen(req, timeout=8.0) as resp:
                ok = resp.status == 200
            return ProviderHealth(
                healthy=ok,
                provider_name=self.provider_name,
                details={"key_present": True, "voice_id": self.default_voice},
            )
        except Exception as exc:
            return ProviderHealth(
                healthy=False,
                provider_name=self.provider_name,
                error=f"ElevenLabs health check failed: {exc}",
                details={"key_present": True},
            )

    def synthesize(
        self,
        text: str,
        out_path: str,
        voice: Optional[str] = None,
        rate: str = "+0%",
        pitch: str = "+0Hz",
        volume: str = "+0%",
        requested_provider: Optional[str] = None,
    ) -> str:
        if not text or not text.strip():
            raise ValueError("ElevenLabs synthesis received empty text")
        if not self.api_key:
            raise RuntimeError("ELEVENLABS_API_KEY is not configured in .env or environment.")

        voice_id = self.default_voice
        if voice and not voice.startswith("en-") and len(voice.strip()) >= 12:
            voice_id = voice.strip()

        out_file = Path(out_path)
        if out_file.suffix.lower() not in (".mp3", ".wav"):
            out_file = out_file.with_suffix(".mp3")
        out_file.parent.mkdir(parents=True, exist_ok=True)

        t_start = time.time()
        url = f"https://api.elevenlabs.io/v1/text-to-speech/{voice_id}?output_format=mp3_44100_128"
        payload = {
            "text": text.strip(),
            "model_id": self.model_id,
            "voice_settings": {
                "stability": 0.45,
                "similarity_boost": 0.78,
                "style": 0.35,
                "use_speaker_boost": True,
            },
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "xi-api-key": self.api_key,
                "Content-Type": "application/json",
                "Accept": "audio/mpeg",
            },
            method="POST",
        )
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                audio_bytes = resp.read()
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore") if hasattr(exc, "read") else str(exc)
            raise RuntimeError(f"ElevenLabs API error ({exc.code}): {body[:300]}") from exc

        if not audio_bytes:
            raise RuntimeError("ElevenLabs returned empty audio bytes.")

        out_file.write_bytes(audio_bytes)
        latency = round(time.time() - t_start, 3)
        checksum = hashlib.sha256(audio_bytes).hexdigest()

        provenance = TTSProvenance(
            actual_provider=self.provider_name,
            actual_voice_id=voice_id,
            requested_provider=requested_provider or self.provider_name,
            requested_voice_id=voice or voice_id,
            prosody={"rate": rate, "pitch": pitch, "volume": volume},
            latency_sec=latency,
            audio_checksum_sha256=checksum,
            audio_path=str(out_file.resolve()),
            fallback_used=False,
        )
        try:
            write_tts_provenance(provenance)
        except Exception:
            pass
        out_file.with_suffix(out_file.suffix + ".provenance_meta").write_text(
            provenance.model_dump_json(), encoding="utf-8"
        )
        return str(out_file)
