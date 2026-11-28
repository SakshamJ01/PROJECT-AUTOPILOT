"""Pytest suite for Milestone 3 (M3) GTA 6 Short Video Deliverables."""
from __future__ import annotations
import json
import os
import subprocess
from pathlib import Path
import pytest


REPO_ROOT = Path(__file__).resolve().parent.parent.parent


@pytest.fixture(scope="module")
def repo_root() -> Path:
    return REPO_ROOT


@pytest.mark.parametrize(
    "job_id,output_filename,expected_dur_range",
    [
        ("gta6_topic1", "gta6_topic1_lucia_jason.mp4", (24.0, 28.0)),
        ("gta6_topic2", "gta6_topic2_vice_city_map.mp4", (24.0, 28.0)),
        ("gta6_topic3", "gta6_topic3_roadmap_realism.mp4", (24.0, 28.0)),
    ],
)
def test_m3_deliverable_video_integrity(repo_root: Path, job_id: str, output_filename: str, expected_dur_range: tuple[float, float]):
    video_path = repo_root / "output" / output_filename
    assert video_path.exists(), f"Deliverable video missing: {video_path}"
    assert video_path.stat().st_size > 5_000_000, f"Video suspiciously small: {video_path.stat().st_size} bytes"

    cmd = [
        "ffprobe", "-v", "error",
        "-show_streams", "-show_format",
        "-of", "json",
        str(video_path),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, check=True)
    data = json.loads(res.stdout)

    v_stream = next((s for s in data["streams"] if s["codec_type"] == "video"), None)
    a_stream = next((s for s in data["streams"] if s["codec_type"] == "audio"), None)
    fmt = data["format"]

    assert v_stream is not None, "Missing video stream"
    assert a_stream is not None, "Missing audio stream"

    # Strictly 1080x1920 (9:16 vertical shorts format)
    assert int(v_stream["width"]) == 1080
    assert int(v_stream["height"]) == 1920

    # Strictly 25 fps
    fps_eval = eval(v_stream["r_frame_rate"])
    assert fps_eval == 25.0

    # Strictly between 24.0s and 28.0s
    duration = float(fmt["duration"])
    assert expected_dur_range[0] <= duration <= expected_dur_range[1]

    # Video codec H.264
    assert v_stream["codec_name"] == "h264"
    assert v_stream.get("pix_fmt") == "yuv420p"

    # Audio codec AAC stereo 44100Hz
    assert a_stream["codec_name"] == "aac"
    assert int(a_stream["sample_rate"]) == 44100
    assert int(a_stream["channels"]) == 2

    # Check subtitles track exists
    sub_path = repo_root / "artifacts" / "jobs" / job_id / "transcription" / "captions.ass"
    assert sub_path.exists(), f"Captions ASS file missing: {sub_path}"
    sub_text = sub_path.read_text(encoding="utf-8")
    assert "[Script Info]" in sub_text
    assert "[V4+ Styles]" in sub_text
    assert "[Events]" in sub_text
    assert "Dialogue:" in sub_text


def test_m3_temp_hygiene():
    """Verify that no render segment directories are left leaking in %TEMP%."""
    temp_dir = Path(os.environ.get("TEMP", os.environ.get("TMP", "C:\\temp")))
    leaked = list(temp_dir.glob("render_seg_*"))
    assert len(leaked) == 0, f"Leaked render segment directories in %TEMP%: {leaked}"


def test_m3_zero_cost_manifest(repo_root: Path):
    """Verify $0.00 cost across all 3 videos in the summary manifest."""
    manifest_file = repo_root / "artifacts" / "jobs" / "m3_rendering_manifest.json"
    assert manifest_file.exists(), f"M3 manifest missing: {manifest_file}"
    manifest = json.loads(manifest_file.read_text(encoding="utf-8"))
    assert manifest["total_deliverables"] == 3
    assert manifest["cost_usd"] == 0.0
    assert manifest["temp_dirs_leaked"] == 0
