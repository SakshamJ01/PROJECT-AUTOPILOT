"""Configuration loader — Phase 0.
Environment variables + sensible local defaults.
No secrets in source.
"""
from __future__ import annotations
import os
from pathlib import Path
from typing import Optional
from pydantic import BaseModel, Field

try:
    from dotenv import load_dotenv
    for _env_candidate in [
        Path.cwd() / ".env",
        Path(__file__).resolve().parent.parent.parent.parent / ".env",
        Path(__file__).resolve().parent.parent.parent / ".env",
    ]:
        if _env_candidate.is_file():
            load_dotenv(_env_candidate)
            break
except Exception:
    pass


# Fields whose values must never be shown by repr()/str()/logs.
_SECRET_CONFIG_FIELDS = frozenset(
    {
        "gemini_api_key",
        "openrouter_api_key",
        "pexels_api_key",
        "pixabay_api_key",
        "postiz_api_key",
        "youtube_access_token",
        "atria_api_key",
    }
)


class Config(BaseModel):
    def __repr__(self) -> str:
        rendered = {}
        for name in type(self).model_fields:
            value = getattr(self, name, None)
            rendered[name] = "[REDACTED]" if (name in _SECRET_CONFIG_FIELDS and value) else value
        return f"Config({rendered!r})"

    def __str__(self) -> str:
        return self.__repr__()

    project_root: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent.parent)
    artifacts_dir: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent.parent / "artifacts")
    db_path: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent.parent / "artifacts" / "autopilot.db")
    log_level: str = "INFO"
    provider_default_llm: str = "local_stub"
    provider_default_tts: str = "edge_tts"
    provider_default_asr: str = "faster_whisper"
    provider_default_asset: str = "pexels"
    provider_default_publisher: str = "local_stub"
    max_render_resolution: str = "1080p"
    render_transition_duration_sec: float = 0.35
    target_aspect_ratio: str = "9:16"
    synthetic_smoke_enabled: bool = True
    # P0: the native ffmpeg engine is the production default because it is the
    # only engine that renders the CLIP-verified assets, the real Edge TTS
    # segments, and the word-synced kinetic captions we actually produced.
    # moneyprinterturbo remains available explicitly, but it re-fetches its own
    # footage/voice and would invalidate all asset/voice QA evidence.
    default_production_engine: str = "ffmpeg"
    moneyprinter_endpoint: str = "http://127.0.0.1:8080"
    moneyprinter_cli_path: Optional[str] = None
    # MoneyPrinterTurbo local API lifecycle (desktop runtime). Autopilot probes
    # the API first and only starts the local service when it is not already
    # running, so a manually-started service is never duplicated.
    moneyprinter_home: Optional[str] = None
    moneyprinter_autostart: bool = True
    moneyprinter_startup_timeout_seconds: float = 60.0
    whisper_model_size: str = "base"
    # Royalty-free BGM library (Phase 4 / plan 3.1): directory of music files
    # (mp3/wav/m4a/aac/ogg/flac/opus). Defaults to the project library that
    # `autopilot bgm fill` populates; when populated the audio graph resolves a
    # deterministic mood-matched bed per topic, and when missing/empty the
    # procedural mood pad remains the fallback. Override with BGM_LIBRARY_DIR.
    bgm_library_dir: Optional[Path] = Field(
        default_factory=lambda: Path(__file__).resolve().parent.parent.parent / "artifacts" / "bgm_library"
    )

    # Generative (Gemini) thumbnail backend (Round-2 upgrade #7). When enabled
    # and a Gemini key is configured, the thumbnail stage first tries a
    # model-generated 1280x720 image; on any failure it falls back to the
    # deterministic PIL composite so publication is never blocked.
    thumbnail_generative: bool = False
    thumbnail_generative_model: str = "gemini-2.5-flash-image"

    # LLM & Local Ollama configurations
    ollama_endpoint: str = "http://localhost:11434"
    ollama_model: Optional[str] = None
    ollama_think: bool = False
    ollama_timeout: float = 180.0
    ollama_idle_timeout: float = 60.0
    ollama_num_predict: int = 1024
    openai_endpoint: str = "http://localhost:11434/v1"
    openai_model: Optional[str] = None

    # Cloud LLM: Gemini & OpenRouter configurations
    gemini_api_key: Optional[str] = None
    gemini_model: Optional[str] = "gemini-2.5-flash"
    gemini_endpoint: str = "https://generativelanguage.googleapis.com/v1beta/openai"
    gemini_thinking_budget: Optional[int] = None

    openrouter_api_key: Optional[str] = None
    openrouter_model: Optional[str] = None
    openrouter_endpoint: str = "https://openrouter.ai/api/v1"

    # Atria (OpenAI-compatible) LLM. The provider reads these via
    # getattr(CONFIG, "atria_*"), which silently returned its own defaults while
    # the fields did not exist — so `.env` config and the error message pointed
    # at a setting that could not be set. Declared now.
    atria_api_key: Optional[str] = None
    atria_endpoint: str = "https://api.atria-asi.ai/v1"
    atria_model: str = "Atria-Dawn-Preview"

    # ElevenLabs TTS
    elevenlabs_api_key: Optional[str] = None
    elevenlabs_voice_id: str = "pNInz6obpgDQGcFmaJgB"
    elevenlabs_model_id: str = "eleven_multilingual_v2"

    # Asset Engine & Openverse configurations
    openverse_enabled: bool = True
    openverse_base_url: str = "https://api.openverse.org/v1/"
    openverse_timeout: float = 10.0
    openverse_max_results: int = 5
    pexels_api_key: Optional[str] = None
    pexels_timeout: float = 10.0
    pixabay_api_key: Optional[str] = None
    pixabay_timeout: float = 10.0

    # P0 Visual-Semantic Verification (local CLIP gate on downloaded pixels)
    visual_semantic_enabled: bool = True
    visual_semantic_min_similarity: float = 0.21  # cosine; validated on real match (0.256) vs decoy (0.177)
    visual_semantic_strong_threshold: float = 0.28  # below this, a second-chance broader query search is attempted
    visual_semantic_model: str = "ViT-B-32"
    visual_semantic_pretrained: str = "laion2b_s34b_b79k"
    visual_semantic_max_video_frames: int = 3

    # P0 Asset type discipline: preferred provider cascade for B-roll
    asset_provider_cascade: str = "pexels,pixabay,openverse,archive_org,wikimedia_commons,infographics"
    asset_video_preferred: bool = True
    asset_cache_dir: Path = Field(default_factory=lambda: Path(__file__).resolve().parent.parent.parent / "artifacts" / "asset_cache")
    asset_target_width: int = 1080
    asset_target_height: int = 1920
    asset_max_download_bytes: int = 50 * 1024 * 1024  # 50 MB
    asset_max_redirects: int = 5
    rights_policy_allow_partial: bool = False

    # QA Engine & Quality Gates configurations
    qa_loudness_target_lufs: float = -14.0
    qa_loudness_min_lufs: float = -24.0
    qa_loudness_max_lufs: float = -10.0
    qa_max_silence_duration_sec: float = 2.0
    qa_silence_threshold_db: float = -50.0
    qa_max_black_duration_sec: float = 1.0
    qa_max_freeze_duration_sec: float = 3.0
    qa_duration_tolerance_sec: float = 1.5
    qa_duration_tolerance_pct: float = 0.20
    qa_strict_mode: bool = False
    qa_fps_target: float = 25.0
    qa_caption_max_line_length: int = 40
    qa_caption_max_lines: int = 2

    # Publishing & YouTube configurations
    publish_default_visibility: str = "private"
    publish_default_platform: str = "youtube"
    publish_dry_run_default: bool = False
    publish_max_retries: int = 3
    publish_timeout_seconds: float = 60.0
    publish_chunk_size_bytes: int = 1024 * 1024 * 5  # 5 MB chunks for resumable upload
    youtube_client_secrets_path: Optional[Path] = None
    youtube_token_path: Optional[Path] = None
    youtube_access_token: Optional[str] = None
    postiz_endpoint: str = "http://127.0.0.1:3000"
    postiz_api_key: Optional[str] = None

    # Milestone 7 / M7 Queue, Worker & Batch configurations
    queue_default_priority: int = 2
    queue_max_attempts: int = 3
    queue_lease_duration_seconds: float = 300.0
    queue_poll_interval_seconds: float = 2.0
    queue_retry_backoff_base_seconds: float = 2.0
    queue_max_concurrency: int = 1
    queue_max_queued_jobs: int = 1000

    # Milestone 8 / M8 Analytics & Performance Intelligence configurations
    analytics_default_provider: str = "youtube"
    analytics_sync_interval_hours: int = 24
    analytics_cache_ttl_seconds: int = 3600
    analytics_batch_size: int = 25

    # Milestone 9 / M9 Autonomous Ideation & Feedback Loop configurations
    autonomy_level: int = 0  # 0=manual, 1=discovery, 2=proposal, 3=auto_queue, 4=auto_produce
    autonomy_max_ideas_per_cycle: int = 10
    autonomy_max_auto_queue_per_cycle: int = 3
    autonomy_max_daily_jobs: int = 10
    autonomy_topic_cooldown_days: int = 14
    autonomy_similarity_threshold: float = 0.70
    autonomy_min_score_threshold: float = 0.60
    autonomy_trend_provider: str = "mock"
    autonomy_auto_publish: bool = False

    # Milestone 11 / M11 Analytics-Driven Feedback & Strategy Learning.
    # Single authoritative source of truth for every learning bound.
    # These cap how much one learning cycle may change; they are deliberately
    # conservative so a single short-lived signal cannot redefine strategy.
    learning_min_samples: int = 5                 # total valid observations required
    learning_min_category_observations: int = 2  # per-category floor
    learning_window_days: int = 30               # analytics observation window
    learning_recency_weight: float = 0.6         # exponential recency weighting
    learning_full_confidence_samples: int = 6    # observations for confidence=1.0
    strategy_max_weight_delta: float = 0.15      # max change per parameter per run
    strategy_max_params_per_update: int = 3      # max dimensions changed per run
    strategy_weight_floor: float = 0.3           # exploration floor (no collapse)
    strategy_weight_ceiling: float = 1.5         # absolute cap
    strategy_min_age_days: int = 2               # min content age before learning
    strategy_influence_scale: float = 0.25       # bounded scorer bonus scale

    def __init__(self, **data):
        # Auto-load .env files if present
        # Deliberately do NOT read Path.cwd()/.env: an attacker-controlled working
        # directory could otherwise inject configuration/secrets silently.
        for env_path in (
            Path(__file__).resolve().parent.parent.parent / ".env",
            Path(__file__).resolve().parent.parent.parent.parent / ".env",
        ):
            if env_path.exists():
                try:
                    with open(env_path, "r", encoding="utf-8") as f:
                        for line in f:
                            line = line.strip()
                            if line and not line.startswith("#") and "=" in line:
                                k, v = line.split("=", 1)
                                k = k.strip()
                                v = v.strip().strip("'\"")
                                if k and k not in os.environ:
                                    os.environ[k] = v
                except Exception:
                    pass

        # Apply env overrides before validation
        env_map = {
            "AUTOPILOT_ARTIFACTS_DIR": "artifacts_dir",
            "AUTOPILOT_DB_PATH": "db_path",
            "AUTOPILOT_LOG_LEVEL": "log_level",
            "AUTOPILOT_PROVIDER_DEFAULT_LLM": "provider_default_llm",
            "AUTOPILOT_PROVIDER_DEFAULT_ASSET": "provider_default_asset",
            "OPENVERSE_ENABLED": "openverse_enabled",
            "OPENVERSE_BASE_URL": "openverse_base_url",
            "OPENVERSE_TIMEOUT": "openverse_timeout",
            "OPENVERSE_MAX_RESULTS": "openverse_max_results",
            "ASSET_CACHE_DIR": "asset_cache_dir",
            "ASSET_TARGET_WIDTH": "asset_target_width",
            "ASSET_TARGET_HEIGHT": "asset_target_height",
            "ASSET_MAX_DOWNLOAD_BYTES": "asset_max_download_bytes",
            "ASSET_MAX_REDIRECTS": "asset_max_redirects",
            "RIGHTS_POLICY_ALLOW_PARTIAL": "rights_policy_allow_partial",
            "AUTOPILOT_QA_STRICT_MODE": "qa_strict_mode",
            "AUTOPILOT_QA_LOUDNESS_TARGET": "qa_loudness_target_lufs",
            "AUTOPILOT_QA_MAX_SILENCE": "qa_max_silence_duration_sec",
            "AUTOPILOT_PUBLISH_DEFAULT_VISIBILITY": "publish_default_visibility",
            "AUTOPILOT_PUBLISH_DEFAULT_PLATFORM": "publish_default_platform",
            "AUTOPILOT_PUBLISH_DRY_RUN": "publish_dry_run_default",
            "AUTOPILOT_PUBLISH_MAX_RETRIES": "publish_max_retries",
            "AUTOPILOT_PUBLISH_TIMEOUT_SECONDS": "publish_timeout_seconds",
            "AUTOPILOT_PUBLISH_CHUNK_SIZE_BYTES": "publish_chunk_size_bytes",
            "YOUTUBE_CLIENT_SECRETS_PATH": "youtube_client_secrets_path",
            "YOUTUBE_TOKEN_PATH": "youtube_token_path",
            "YOUTUBE_ACCESS_TOKEN": "youtube_access_token",
            "AUTOPILOT_QUEUE_DEFAULT_PRIORITY": "queue_default_priority",
            "AUTOPILOT_QUEUE_MAX_ATTEMPTS": "queue_max_attempts",
            "AUTOPILOT_QUEUE_LEASE_DURATION": "queue_lease_duration_seconds",
            "AUTOPILOT_QUEUE_POLL_INTERVAL": "queue_poll_interval_seconds",
            "AUTOPILOT_QUEUE_RETRY_BACKOFF_BASE": "queue_retry_backoff_base_seconds",
            "AUTOPILOT_QUEUE_MAX_CONCURRENCY": "queue_max_concurrency",
            "AUTOPILOT_QUEUE_MAX_QUEUED_JOBS": "queue_max_queued_jobs",
            "AUTOPILOT_ANALYTICS_DEFAULT_PROVIDER": "analytics_default_provider",
            "AUTOPILOT_ANALYTICS_SYNC_INTERVAL_HOURS": "analytics_sync_interval_hours",
            "AUTOPILOT_ANALYTICS_CACHE_TTL_SECONDS": "analytics_cache_ttl_seconds",
            "AUTOPILOT_ANALYTICS_BATCH_SIZE": "analytics_batch_size",
            "AUTOPILOT_AUTONOMY_LEVEL": "autonomy_level",
            "AUTOPILOT_AUTONOMY_MAX_IDEAS": "autonomy_max_ideas_per_cycle",
            "AUTOPILOT_AUTONOMY_MAX_AUTO_QUEUE": "autonomy_max_auto_queue_per_cycle",
            "AUTOPILOT_AUTONOMY_MAX_DAILY_JOBS": "autonomy_max_daily_jobs",
            "AUTOPILOT_AUTONOMY_TOPIC_COOLDOWN_DAYS": "autonomy_topic_cooldown_days",
            "AUTOPILOT_AUTONOMY_SIMILARITY_THRESHOLD": "autonomy_similarity_threshold",
            "AUTOPILOT_AUTONOMY_MIN_SCORE_THRESHOLD": "autonomy_min_score_threshold",
            "AUTOPILOT_AUTONOMY_TREND_PROVIDER": "autonomy_trend_provider",
            "AUTOPILOT_AUTONOMY_AUTO_PUBLISH": "autonomy_auto_publish",
            "AUTOPILOT_LEARNING_MIN_SAMPLES": "learning_min_samples",
            "AUTOPILOT_LEARNING_MIN_CATEGORY_OBSERVATIONS": "learning_min_category_observations",
            "AUTOPILOT_LEARNING_WINDOW_DAYS": "learning_window_days",
            "AUTOPILOT_LEARNING_RECENCY_WEIGHT": "learning_recency_weight",
            "AUTOPILOT_LEARNING_FULL_CONFIDENCE_SAMPLES": "learning_full_confidence_samples",
            "AUTOPILOT_STRATEGY_MAX_WEIGHT_DELTA": "strategy_max_weight_delta",
            "AUTOPILOT_STRATEGY_MAX_PARAMS_PER_UPDATE": "strategy_max_params_per_update",
            "AUTOPILOT_STRATEGY_WEIGHT_FLOOR": "strategy_weight_floor",
            "AUTOPILOT_STRATEGY_WEIGHT_CEILING": "strategy_weight_ceiling",
            "AUTOPILOT_STRATEGY_MIN_AGE_DAYS": "strategy_min_age_days",
            "AUTOPILOT_STRATEGY_INFLUENCE_SCALE": "strategy_influence_scale",
            "AUTOPILOT_PRODUCTION_ENGINE": "default_production_engine",
            "BGM_LIBRARY_DIR": "bgm_library_dir",
        "AUTOPILOT_THUMBNAIL_GENERATIVE": "thumbnail_generative",
            "MONEYPRINTER_ENDPOINT": "moneyprinter_endpoint",
            "MONEYPRINTER_CLI_PATH": "moneyprinter_cli_path",
            "MONEYPRINTER_HOME": "moneyprinter_home",
            "MONEYPRINTER_AUTOSTART": "moneyprinter_autostart",
            "MONEYPRINTER_STARTUP_TIMEOUT_SECONDS": "moneyprinter_startup_timeout_seconds",
            "AUTOPILOT_WHISPER_MODEL_SIZE": "whisper_model_size",
            "OLLAMA_ENDPOINT": "ollama_endpoint",
            "OLLAMA_BASE_URL": "ollama_endpoint",
            "AUTOPILOT_OLLAMA_ENDPOINT": "ollama_endpoint",
            "OLLAMA_MODEL": "ollama_model",
            "OLLAMA_THINK": "ollama_think",
            "AUTOPILOT_OLLAMA_THINK": "ollama_think",
            "OLLAMA_TIMEOUT": "ollama_timeout",
            "AUTOPILOT_OLLAMA_TIMEOUT": "ollama_timeout",
            "OLLAMA_IDLE_TIMEOUT": "ollama_idle_timeout",
            "OLLAMA_NUM_PREDICT": "ollama_num_predict",
            "AUTOPILOT_OLLAMA_NUM_PREDICT": "ollama_num_predict",
            "OPENAI_BASE_URL": "openai_endpoint",
            "AUTOPILOT_LLM_ENDPOINT": "openai_endpoint",
            "OPENAI_MODEL": "openai_model",
            "GEMINI_API_KEY": "gemini_api_key",
            "AUTOPILOT_GEMINI_API_KEY": "gemini_api_key",
            "GEMINI_MODEL": "gemini_model",
            "AUTOPILOT_GEMINI_MODEL": "gemini_model",
            "GEMINI_ENDPOINT": "gemini_endpoint",
            "GEMINI_BASE_URL": "gemini_endpoint",
            "GEMINI_THINKING_BUDGET": "gemini_thinking_budget",
            "OPENROUTER_API_KEY": "openrouter_api_key",
            "AUTOPILOT_OPENROUTER_API_KEY": "openrouter_api_key",
            "OPENROUTER_KEY": "openrouter_api_key",
            "ATRIA_API_KEY": "atria_api_key",
            "AUTOPILOT_ATRIA_API_KEY": "atria_api_key",
            "ATRIA_ENDPOINT": "atria_endpoint",
            "ATRIA_BASE_URL": "atria_endpoint",
            "ATRIA_MODEL": "atria_model",
            "AUTOPILOT_ATRIA_MODEL": "atria_model",
            "OPENROUTER_MODEL": "openrouter_model",
            "AUTOPILOT_OPENROUTER_MODEL": "openrouter_model",
            "OPENROUTER_BASE_URL": "openrouter_endpoint",
            "OPENROUTER_ENDPOINT": "openrouter_endpoint",
            "PEXELS_API_KEY": "pexels_api_key",
            "AUTOPILOT_PEXELS_API_KEY": "pexels_api_key",
            "PEXELS_TIMEOUT": "pexels_timeout",
            "PIXABAY_API_KEY": "pixabay_api_key",
            "AUTOPILOT_PIXABAY_API_KEY": "pixabay_api_key",
            "PIXABAY_TIMEOUT": "pixabay_timeout",
            "VISUAL_SEMANTIC_ENABLED": "visual_semantic_enabled",
            "VISUAL_SEMANTIC_MIN_SIMILARITY": "visual_semantic_min_similarity",
            "VISUAL_SEMANTIC_STRONG_THRESHOLD": "visual_semantic_strong_threshold",
            "VISUAL_SEMANTIC_MODEL": "visual_semantic_model",
            "VISUAL_SEMANTIC_PRETRAINED": "visual_semantic_pretrained",
            "VISUAL_SEMANTIC_MAX_VIDEO_FRAMES": "visual_semantic_max_video_frames",
            "ASSET_PROVIDER_CASCADE": "asset_provider_cascade",
            "ASSET_VIDEO_PREFERRED": "asset_video_preferred",
            "RENDER_TRANSITION_DURATION_SEC": "render_transition_duration_sec",
        }
        for env_key, field_name in env_map.items():
            val = os.environ.get(env_key)
            if val is not None:
                if field_name in ("openverse_enabled", "rights_policy_allow_partial", "synthetic_smoke_enabled", "qa_strict_mode", "publish_dry_run_default", "autonomy_auto_publish", "ollama_think", "moneyprinter_autostart", "visual_semantic_enabled", "asset_video_preferred", "thumbnail_generative"):
                    data[field_name] = val.lower() in ("1", "true", "yes")
                elif field_name in ("openverse_max_results", "asset_target_width", "asset_target_height", "asset_max_download_bytes", "asset_max_redirects", "qa_caption_max_line_length", "qa_caption_max_lines", "publish_max_retries", "publish_chunk_size_bytes", "queue_default_priority", "queue_max_attempts", "queue_max_concurrency", "queue_max_queued_jobs", "analytics_sync_interval_hours", "analytics_cache_ttl_seconds", "analytics_batch_size", "autonomy_level", "autonomy_max_ideas_per_cycle", "autonomy_max_auto_queue_per_cycle", "autonomy_max_daily_jobs", "autonomy_topic_cooldown_days", "ollama_num_predict", "learning_min_samples", "learning_min_category_observations", "learning_window_days", "learning_full_confidence_samples", "strategy_max_params_per_update", "strategy_min_age_days", "visual_semantic_max_video_frames"):
                    data[field_name] = int(val)
                elif field_name in ("openverse_timeout", "qa_loudness_target_lufs", "qa_max_silence_duration_sec", "qa_silence_threshold_db", "qa_max_black_duration_sec", "qa_max_freeze_duration_sec", "qa_duration_tolerance_sec", "qa_duration_tolerance_pct", "qa_fps_target", "publish_timeout_seconds", "queue_lease_duration_seconds", "queue_poll_interval_seconds", "queue_retry_backoff_base_seconds", "autonomy_similarity_threshold", "autonomy_min_score_threshold", "ollama_timeout", "ollama_idle_timeout", "learning_recency_weight", "strategy_max_weight_delta", "strategy_weight_floor", "strategy_weight_ceiling", "strategy_influence_scale", "moneyprinter_startup_timeout_seconds", "visual_semantic_min_similarity", "visual_semantic_strong_threshold", "render_transition_duration_sec"):
                    data[field_name] = float(val)
                else:
                    data[field_name] = val
        # Convert Path strings if needed
        for k in ("artifacts_dir", "db_path", "project_root", "asset_cache_dir", "youtube_client_secrets_path", "youtube_token_path", "bgm_library_dir"):
            if isinstance(data.get(k), str):
                data[k] = Path(data[k])
        super().__init__(**data)

    def get_artifacts_dir(self) -> Path:
        d = self.artifacts_dir
        d.mkdir(parents=True, exist_ok=True)
        return d

    def get_asset_cache_dir(self) -> Path:
        d = self.asset_cache_dir
        d.mkdir(parents=True, exist_ok=True)
        return d


# Default instance (re-read from env at import time; safe because env not hardcoded)
CONFIG = Config()
