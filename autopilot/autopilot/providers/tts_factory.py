"""TTS Provider Factory module."""
from __future__ import annotations
from typing import Optional

from autopilot.providers.contracts import TTSProvider
from autopilot.providers.mock_tts import MockTTSProvider
from autopilot.providers.kokoro_tts_provider import KokoroTTSProvider


def get_tts_provider(name: str = "edge_tts") -> Optional[TTSProvider]:
    """Factory helper to retrieve configured TTS provider.

    Production default is Edge TTS (real neural TTS). Mock is only ever
    returned when explicitly requested by name.

    Options:
      - 'none' / 'off' / 'disabled' -> None (no-TTS behavior)
      - 'edge_tts' (default) -> EdgeTTSProvider
      - 'mock' / 'mock_tts' -> MockTTSProvider (explicit opt-in only)
      - 'kokoro' -> KokoroTTSProvider
      - 'windows_sapi' / 'sapi' -> WindowsSAPITTSProvider
    """
    name_clean = (name or "edge_tts").lower().strip()
    if name_clean in ("none", "off", "disabled"):
        return None
    elif name_clean in ("mock", "mock_tts"):
        return MockTTSProvider()
    elif name_clean in ("kokoro", "kokoro-local", "kokoro_local"):
        return KokoroTTSProvider()
    elif name_clean in ("elevenlabs", "eleven-labs", "eleven_labs", "elevenlabs-neural"):
        from autopilot.providers.elevenlabs_tts_provider import ElevenLabsTTSProvider
        return ElevenLabsTTSProvider()
    elif name_clean in ("edge_tts", "edgetts", "edge", "edge-tts", "edge-tts (default)", "edge_tts (default)"):
        from autopilot.providers.edge_tts_provider import EdgeTTSProvider
        return EdgeTTSProvider()
    elif name_clean in ("windows_sapi", "windows-sapi", "windows_sapi (default)", "sapi", "windows"):
        from autopilot.providers.sapi_tts_provider import WindowsSAPITTSProvider
        return WindowsSAPITTSProvider()
    else:
        raise ValueError(
            f"Unknown TTS provider: '{name}'. Available: 'none', 'mock', 'kokoro', 'edge_tts', 'windows_sapi'"
        )
