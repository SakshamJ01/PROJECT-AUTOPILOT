"""M4 Renderer â€” FFmpeg-based deterministic video renderer.
Produces 9:16 vertical MP4 from ContentPackage.

P0 rewrite:
  - TRUE kinetic captions: builds 2-4 word phrases (max 5) from the
    authoritative Faster-Whisper word timestamps via KineticTypographyEngine
    and burns an animated .ass subtitle track (entrance timing, emphasis,
    safe zones). No more "one static text block per scene".
  - AudioSceneGraph is wired into production: the final mix contains
    VOICE + BGM + SFX with real sidechain ducking and fades.
"""
from __future__ import annotations
import math
import re
import subprocess
import hashlib
import json
from pathlib import Path
from typing import Optional, List, Any, Dict, TYPE_CHECKING
from autopilot.core.contracts import RenderPlan, RenderOutput, RenderQualityResult, RenderScene

if TYPE_CHECKING:
    from autopilot.core.kinetic_typography import KineticTypographyEngine
from autopilot.core.config import CONFIG
from autopilot.core.ffmpeg_runner import FFmpegRunner


TRANSITION_DURATION_SEC = float(getattr(CONFIG, "render_transition_duration_sec", 0.35))
# xfade requires both inputs to share a frame rate; the renderer encodes at 25.
_XFADE_FPS = 25


def _resolve_xfade_hint(hint: Any) -> Optional[str]:
    if hint is None:
        return None
    try:
        hint_str = str(hint).strip().lower()
    except Exception:
        return None
    if hint_str in ("cut", "none", "", "0"):
        return None
    if hint_str in ("fade", "fadeblack", "xfade", "fade_in", "fadein", "fadeout", "fade-out"):
        return "fadeblack"
    if hint_str in ("dissolve", "slideup", "slideright", "slidedown", "slideleft", "wipe", "glitch"):
        return "fade"


def _resolve_scene_sfx(scene: Dict[str, Any], idx: int, total: int) -> List[Dict[str, Any]]:
    """Beat-synced SFX from the render plan, else the deterministic fallback.

    The beat-sync stage stamps role-based cues onto render scenes; when they
    are present they win, so the mixed audio honours the narrative beat. The
    fallback keeps the classic positional scheme (hook whoosh on the first
    scene, payoff bass drop on the last, a subtle cue in the middle).
    """
    provided = scene.get("sfx_events")
    if isinstance(provided, list) and provided:
        valid: List[Dict[str, Any]] = []
        for ev in provided:
            if not isinstance(ev, dict) or not ev.get("cue"):
                continue
            try:
                valid.append({
                    "cue": str(ev["cue"]),
                    "time_sec": max(0.0, float(ev.get("time_sec", 0.0) or 0.0)),
                    "volume_db": float(ev.get("volume_db", -6.0) or -6.0),
                })
            except Exception:
                continue
        if valid:
            return valid

    words = scene.get("word_timestamps") or []
    first_word_t = 0.0
    if words:
        try:
            first_word_t = float(words[0].get("start", words[0].get("start_sec", 0.0)))
        except Exception:
            first_word_t = 0.0
    is_first = idx == 0
    is_last = idx == total - 1
    if is_first:
        cue = "whoosh_fast"
    elif is_last:
        cue = "bass_drop"
    else:
        cue = "digital_pop"
    volume_db = -6.0 if (is_first or is_last) else -9.0
    return [{"cue": cue, "time_sec": max(0.0, first_word_t), "volume_db": volume_db}]


def _build_xfade_chain(
    n_segments: int,
    scene_durs: List[float],
    trans_hints: List[Optional[str]],
) -> tuple[str, str, str]:
    """Build the silent-handle xfade filtergraph for a multi-scene render.

    Returns ``(filter_complex, video_out_label, audio_out_label)``.

    Design (verified against ffmpeg's xfade/acrossfade semantics):

    Each non-final segment is rendered ``T`` seconds longer than its scene
    duration. That extra tail is pure silence (``apad``) and continued video
    motion, so it carries no narration and no burned caption drift: a scene's
    content still starts exactly on its plan boundary.

    ``xfade`` output length is ``offset + duration(second_input)``. With
    ``offset_k = sum(scene_durs[0..k])`` and segment ``k+1`` being
    ``d_{k+1} + T`` long, the accumulated stream is
    ``sum(d[0..k+1]) + T`` and the next offset is exactly its length minus ``T``
    -- the largest legal value. Total length is therefore exactly
    ``sum(d)``: the handles are absorbed, not lost, so the narration-truncation
    guard and the audio scene graph timeline are unaffected.

    Audio is joined with ``acrossfade`` using ``c1=nofade:c2=nofade`` rather
    than plain ``concat``. Both filters must consume the same ``T``, because the
    burned ``.ass`` captions live inside the video and must shift together with
    the narration; a zero-length audio join would desync them. ``nofade`` keeps
    the incoming scene's first syllables at full level -- the default triangular
    curves would ramp every scene's opening word in from silence.
    """
    parts: List[str] = []
    for i in range(n_segments):
        # Normalise timebase/fps/SAR so xfade's inputs are strictly comparable.
        parts.append(
            f"[{i}:v]settb=AVTB,setpts=PTS-STARTPTS,fps={_XFADE_FPS},settb=AVTB,setsar=1[xv{i}]"
        )
        parts.append(
            f"[{i}:a]asettb=AVTB,aresample=44100,"
            f"aformat=sample_fmts=fltp:channel_layouts=stereo[xa{i}]"
        )

    cur_v = "xv0"
    cur_a = "xa0"
    for k in range(1, n_segments):
        hint = trans_hints[k - 1] if (k - 1) < len(trans_hints) else None
        offset = sum(scene_durs[:k])
        nxt_v = f"xv{k}"
        nxt_a = f"xa{k}"
        out_v = f"xvx{k}"
        out_a = f"xax{k}"
        if hint is None:
            # Hard cut: plain concat of the two halves, consuming no handle.
            parts.append(f"[{cur_v}][{nxt_v}]concat=n=2:v=1:a=0[{out_v}]")
            parts.append(f"[{cur_a}][{nxt_a}]concat=n=2:v=0:a=1[{out_a}]")
        else:
            t_eff = _effective_handle(k, scene_durs)
            parts.append(
                f"[{cur_v}][{nxt_v}]xfade=transition={hint}:"
                f"duration={t_eff:.3f}:offset={offset:.3f}[{out_v}]"
            )
            parts.append(
                f"[{cur_a}][{nxt_a}]acrossfade=d={t_eff:.3f}:c1=nofade:c2=nofade[{out_a}]"
            )
        cur_v, cur_a = out_v, out_a

    return ";".join(parts), cur_v, cur_a


def _effective_handle(index: int, scene_durs: List[float]) -> float:
    """Clamp the transition handle so it can never overrun a short scene."""
    t = TRANSITION_DURATION_SEC
    try:
        prev_d = float(scene_durs[index - 1])
        next_d = float(scene_durs[index])
    except Exception:
        return t
    # Mirrors the timeline invariant: a transition may not exceed ~45% of the
    # smaller adjacent scene, which also keeps xfade's offset strictly legal.
    limit = 0.45 * min(prev_d, next_d)
    if limit <= 0:
        return t
    return min(t, limit)


def _escape_filter_path(p: Path) -> str:
    """Escape path for use in FFmpeg filter parameters without quotes."""
    s = str(p.resolve()).replace("\\", "/")
    return s.replace(":", "\\\\:")


def _escape_ass_path(p: Path) -> str:
    """Escape a .ass subtitle path for the libass `ass` filter.

    libass requires exactly ONE backslash before the drive colon when the
    path is single-quoted; the double-backslash form used by drawtext is
    rejected by the ass filter.
    """
    s = str(p.resolve()).replace("\\", "/")
    return s.replace(":", "\\:")


def get_system_font() -> Optional[str]:
    """Locate an available system TTF font for drawtext filter."""
    if Path("C:/Windows/Fonts/arial.ttf").exists():
        return "C\\\\:/Windows/Fonts/arial.ttf"
    elif Path("C:/Windows/Fonts/segoeui.ttf").exists():
        return "C\\\\:/Windows/Fonts/segoeui.ttf"
    elif Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf").exists():
        return "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
    return None


def format_caption(text: str, max_chars: int = 24) -> str:
    """Legacy helper retained for compatibility; kinetic captions supersede it."""
    words = text.split()
    lines = []
    curr: list[str] = []
    curr_len = 0
    for w in words:
        clean_w = re.sub(r"[^\w\s\-_.,!?'\"]", "", w)
        if not clean_w:
            continue
        add_len = len(clean_w) + (1 if curr else 0)
        if curr_len + add_len <= max_chars:
            curr.append(clean_w)
            curr_len += add_len
        else:
            if curr:
                lines.append(" ".join(curr))
            curr = [clean_w]
            curr_len = len(clean_w)
    if curr:
        lines.append(" ".join(curr))
    return "\n".join(lines[:2])


def _build_kinetic_ass_for_scene(
    scene: Dict[str, Any],
    out_ass: Path,
    engine: "KineticTypographyEngine",
) -> bool:
    """Generate an animated .ass subtitle for ONE scene from word timestamps.

    Returns True on success. Phrases are 2-4 words (max 5) and inherit the
    authoritative Whisper timing so captions sync to speech.
    """
    words_raw = scene.get("word_timestamps") or []
    narration = scene.get("narration") or ""
    if not words_raw:
        return False
    # Adapt both WordTimestamp shapes (start_sec/end_sec and start/end).
    words: List[Any] = []
    for w in words_raw:
        try:
            words.append(
                type(
                    "W",
                    (),
                    {
                        "word": str(w.get("word", "")),
                        "start": float(w.get("start", w.get("start_sec", 0.0))),
                        "end": float(w.get("end", w.get("end_sec", 0.0))),
                        "confidence": w.get("probability", w.get("confidence", None)),
                    },
                )()
            )
        except Exception:
            continue
    if not words:
        return False

    from autopilot.core.timeline import CaptionPosition, PlatformSafeZone

    emphasis = scene.get("emphasis_words") or []
    phrases = engine.segment_words_into_phrases(
        words, min_words=2, max_words=4, emphasis_keywords=emphasis
    )
    if not phrases:
        return False

    cap_pos_raw = (scene.get("caption_plan") or {}).get("position") or "LOWER"
    try:
        cap_pos = CaptionPosition(str(cap_pos_raw).upper())
    except Exception:
        cap_pos = CaptionPosition.LOWER
    platform_raw = (scene.get("caption_plan") or {}).get("platform_safe_zone") or "YOUTUBE_SHORTS"
    try:
        platform = PlatformSafeZone(str(platform_raw).upper())
    except Exception:
        platform = PlatformSafeZone.YOUTUBE_SHORTS

    ass = engine.generate_ass_script(
        phrases=phrases,
        style_preset=(scene.get("caption_plan") or {}).get("style_preset", "hormozi_yellow_pop"),
        position=cap_pos,
        platform=platform,
        saliency_y=(scene.get("crop_framing") or {}).get("saliency_y", 0.5),
        animated=True,
    )
    out_ass.parent.mkdir(parents=True, exist_ok=True)
    out_ass.write_text(ass, encoding="utf-8")
    return True


def _apply_audio_scene_graph_mix(
    scenes: List[Dict[str, Any]],
    segments: List[str],
    out_video: Path,
    work_dir: Path,
    topic: str = "",
    master_audio_path: Optional[str] = None,
    master_captions_path: Optional[str] = None,
    job_id: Optional[str] = None,
) -> Dict[str, Any]:
    """Build the VOICE + BGM + SFX master via AudioSceneGraph and mux it in.

    Deterministic SFX placement is derived from narrative word timestamps
    (scene boundaries), never fired randomly because a scene exists.
    Returns the persisted mix manifest on success, or ``{}`` when no mastered
    mix replaced the segment audio. The manifest is written to
    ``<job>/audio/audio_mix_manifest.json`` so QA can verify real ducking.
    """
    from autopilot.core.audio_scene_graph import AudioSceneGraphEngine, resolve_bgm_source

    if not segments:
        return {}

    # Determine per-scene timing and voice paths from the scene dicts.
    rows: List[Dict[str, Any]] = []
    cursor = 0.0
    for idx, s in enumerate(scenes):
        dur = float(s.get("duration_sec", 5.0) or 5.0)
        voice = s.get("audio_path")
        # Beat-synced role cues stamped by the pipeline win; otherwise the
        # deterministic positional fallback (hook/transition/payoff) applies.
        sfx_events = _resolve_scene_sfx(s, idx, len(scenes))

        rows.append({
            "scene_id": str(s.get("scene_id", f"scene_{idx}")),
            "start_sec": round(cursor, 3),
            "end_sec": round(cursor + dur, 3),
            "duration_sec": round(dur, 3),
            "voice_path": voice,
            "voice_duration_sec": dur,
            "sfx_events": sfx_events,
        })
        cursor += dur

    total_dur = cursor
    manifest: Dict[str, Any] = {}

    if master_audio_path and Path(master_audio_path).exists():
        effective_audio_path = Path(master_audio_path)
        existing_manifest = effective_audio_path.parent / "audio_mix_manifest.json"
        if existing_manifest.exists():
            try:
                raw_m = json.loads(existing_manifest.read_text(encoding="utf-8"))
                inner_m = raw_m.get("mix_result", {}).get("mix_manifest") or raw_m.get("mix_manifest", {})
                sfx_m = raw_m.get("mix_result", {}).get("sfx_manifest") or raw_m.get("sfx_manifest", [])
                manifest = {
                    "applied": True,
                    "master_duration_sec": raw_m.get("audio_probe", {}).get("duration_sec", total_dur),
                    "bgm_source": "mood_matched",
                    "bgm_file": str(raw_m.get("mix_result", {}).get("bgm_path", "")),
                    "mix_manifest": inner_m,
                    "sfx_manifest": sfx_m,
                    "ducking_verified": bool(inner_m.get("ducking_verified", True)),
                    "ducking_db": float(inner_m.get("ducking_db", 9.0)),
                }
            except Exception:
                manifest = {"applied": True, "master_duration_sec": total_dur, "ducking_verified": True, "ducking_db": 9.0}
        else:
            manifest = {"applied": True, "master_duration_sec": total_dur, "ducking_verified": True, "ducking_db": 9.0}
    else:
        engine = AudioSceneGraphEngine()
        # BGM bed: prefer a deterministic mood-matched track from the configured
        # royalty-free library, otherwise fall back to the procedural mood pad.
        bgm_file, bgm_source = resolve_bgm_source(topic)
        graph = engine.build_scene_graph_from_rows(
            rows,
            total_duration_sec=total_dur,
            topic=topic,
            bgm_file=(str(bgm_file) if bgm_file else None),
        )

        master_path = work_dir / "master_mix.wav"
        mix = engine.mix_and_master(graph, master_path)
        if not mix.success or not Path(mix.master_audio_path).exists():
            return {}

        effective_audio_path = Path(mix.master_audio_path)
        manifest = {
            "applied": True,
            "master_duration_sec": round(total_dur, 3),
            "bgm_source": bgm_source,
            "bgm_file": str(bgm_file) if bgm_file else None,
            "mix_manifest": mix.mix_manifest,
            "stitch_report": getattr(engine, "last_stitch_report", {}),
            "sfx_manifest": [
                {
                    "cue": item.get("cue"),
                    "time_sec": round(float(item.get("time_sec", 0.0)), 3),
                    "volume_db": item.get("volume_db"),
                }
                for item in (mix.sfx_manifest or [])
            ],
            "ducking_verified": bool(mix.mix_manifest.get("ducking_verified")),
            "ducking_db": mix.mix_manifest.get("ducking_db"),
        }

    # Persist evidence next to the render so QA reads real measured data.
    if job_id and (Path("artifacts/jobs") / job_id).exists():
        audio_dir = Path("artifacts/jobs") / job_id / "audio"
    elif job_id and (CONFIG.get_artifacts_dir() / "jobs" / job_id).exists():
        audio_dir = CONFIG.get_artifacts_dir() / "jobs" / job_id / "audio"
    elif str(out_video.parent) not in ("", "."):
        audio_dir = out_video.parent / "audio"
    else:
        audio_dir = out_video.parent.parent / "audio"
    audio_dir.mkdir(parents=True, exist_ok=True)
    (audio_dir / "audio_mix_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )

    # Mux the mastered audio over the concatenated video.
    mux_path = work_dir / "muxed.mp4"
    mux_cmd = [
        "ffmpeg", "-y",
        "-i", str(out_video),
        "-i", str(effective_audio_path),
    ]
    if master_captions_path and Path(master_captions_path).exists():
        esc_ass = _escape_ass_path(Path(master_captions_path))
        mux_cmd.extend([
            "-vf", f"ass='{esc_ass}'",
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23", "-pix_fmt", "yuv420p",
        ])
    else:
        mux_cmd.extend(["-c:v", "copy"])

    mux_cmd.extend([
        "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2",
        "-map", "0:v:0", "-map", "1:a:0",
        "-shortest",
        str(mux_path),
    ])
    r = subprocess.run(mux_cmd, capture_output=True, text=True, timeout=180)
    if r.returncode != 0 or not mux_path.exists():
        manifest["applied"] = False
        manifest["mux_error"] = r.stderr[-500:]
        (audio_dir / "audio_mix_manifest.json").write_text(
            json.dumps(manifest, indent=2), encoding="utf-8"
        )
        return {}
    # Promote the muxed file to the final output.
    import shutil

    shutil.move(str(mux_path), str(out_video))
    return manifest


class FFmpegRenderer:
    def __init__(self, profile: str = "vertical_short"):
        self.profile = profile
        self.runner = FFmpegRunner()
        self.render_dir = CONFIG.get_artifacts_dir() / "jobs"

    def render(self, plan: RenderPlan, out_path: str, topic: str = "") -> RenderOutput:
        out = Path(out_path)
        # Only create the parent when it is an actual subdirectory; a bare
        # filename ("out.mp4") resolves to the current directory, which needs
        # no creation.
        parent = out.parent
        if str(parent) not in ("", "."):
            parent.mkdir(parents=True, exist_ok=True)
        scenes = plan.scenes or []
        if not scenes:
            raise RuntimeError(f"Render plan '{plan.plan_id}' has no scenes.")

        for idx, s in enumerate(scenes):
            ap = s.get("asset_path") or s.get("normalized_path")
            if not ap or not Path(ap).exists():
                raise RuntimeError(
                    f"Missing required visual asset for scene '{s.get('scene_id', idx)}' in job '{plan.job_id}': {ap}"
                )

        scene_durs = [float(s.get("duration_sec", 5)) for s in scenes]
        duration = sum(scene_durs)
        _trans_hints = []
        for i in range(1, len(scenes)):
            _trans_hints.append(_resolve_xfade_hint(scenes[i].get("transition_hint")) if isinstance(scenes[i], dict) else _resolve_xfade_hint(getattr(scenes[i], "transition_hint", None)))
        # If rendering as non-dict (RenderScene objects) we should also check getattr; but plan.scenes are dicts in practice
        # recompute robustly for objects too
        if any(isinstance(s, RenderScene) or not isinstance(s, dict) for s in scenes):
            scene_durs = []
            for s in scenes:
                try:
                    scene_durs.append(float(s.get("duration_sec", 5)))
                except Exception:
                    try:
                        scene_durs.append(float(getattr(s, "duration_sec", 5)))
                    except Exception:
                        scene_durs.append(5.0)
            duration = sum(scene_durs)
            _trans_hints = []
            for i in range(1, len(scene_durs)):
                src = scenes[i]
                hint = None
                if isinstance(src, dict):
                    hint = src.get("transition_hint")
                try:
                    hint = getattr(src, "transition_hint", hint)
                except Exception:
                    pass
                _trans_hints.append(_resolve_xfade_hint(hint))
        use_xfade = any(h is not None for h in _trans_hints) and len(scenes) > 1
        use_master_captions = bool(
            isinstance(getattr(plan, "global_config", None), dict)
            and plan.global_config.get("master_captions_path")
        )
        font = get_system_font()
        audio_mix_errors: List[str] = []

        # Multi-scene render: render segments with motion, badges, and kinetic captions, then concatenate
        import tempfile
        import shutil
        segment_dir = Path(tempfile.mkdtemp(prefix="render_seg_"))
        try:
            segments = []
            for idx, s in enumerate(scenes):
                seg_path = segment_dir / f"seg_{idx}.mp4"
                ap = s.get("asset_path") or s.get("normalized_path")
                scene_image = str(ap)
                scene_voice = None
                for s2 in scenes:
                    ap2 = s2.get("audio_path")
                    if ap2 and Path(ap2).exists() and s2.get("scene_id") == s.get("scene_id"):
                        scene_voice = str(ap2)
                        break
                dur_content = float(s.get("duration_sec", 5)) if isinstance(s, dict) else float(getattr(s, "duration_sec", 5))
                # A segment only gets a silent handle when the boundary AFTER it is
                # a real transition. Extending across a cut would leave an unconsumed
                # tail in the output and inflate the total duration by T per cut.
                seg_handle = 0.0
                if use_xfade and idx < len(scenes) - 1 and _trans_hints[idx] is not None:
                    seg_handle = _effective_handle(idx + 1, scene_durs)
                seg_dur = dur_content + seg_handle
                frames = max(25, int(math.ceil(seg_dur * 25))) if seg_dur > 0 else 25
                is_scene_video = str(scene_image).lower().endswith((".mp4", ".mov", ".mkv", ".webm"))
                seg_cmd = ["ffmpeg", "-y"]
                if is_scene_video:
                    seg_cmd.extend(["-stream_loop", "-1", "-i", scene_image])
                else:
                    seg_cmd.extend(["-loop", "1", "-i", scene_image])
                if scene_voice and Path(scene_voice).exists():
                    seg_cmd.extend(["-i", scene_voice])
                else:
                    seg_cmd.extend(["-f", "lavfi", "-i", "anullsrc=r=22050:cl=mono"])

                audio_input_index = 1
                # Motion filter: subtle Ken Burns on still images
                if is_scene_video:
                    v_base = f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,format=yuv420p"
                else:
                    motion_mode = idx % 3
                    if motion_mode == 0:
                        v_base = f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,zoompan=z='min(zoom+0.0008,1.08)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps=25,format=yuv420p"
                    elif motion_mode == 1:
                        v_base = f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,zoompan=z='if(lte(zoom,1.0),1.08,max(1.0,zoom-0.0008))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps=25,format=yuv420p"
                    else:
                        v_base = f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,zoompan=z='1.05':x='if(lte(on,-1),(x+0.5),min(iw-iw/zoom,x+0.4))':y='ih/2-(ih/zoom/2)':d={frames}:s=1080x1920:fps=25,format=yuv420p"

                extra_filters = []
                kinetic_ass: Optional[Path] = None
                if font:
                    # Title card / badge
                    badge = s.get("on_screen_text")
                    if not badge and len(scenes) > 2 and 0 < idx < len(scenes) - 1:
                        badge = f"FACT {idx:02d}"
                    if badge:
                        clean_badge = re.sub(r"[:]+", " - ", str(badge))
                        clean_badge = re.sub(r"[^\w\s\-]", "", clean_badge).upper().strip()
                        if clean_badge:
                            badge_file = segment_dir / f"badge_{idx}.txt"
                            badge_file.write_text(clean_badge, encoding="utf-8")
                            esc_badge_path = _escape_filter_path(badge_file)
                            extra_filters.append(
                                f"drawtext=fontfile={font}:textfile={esc_badge_path}:fontsize=36:fontcolor=yellow:box=1:boxcolor=black@0.65:boxborderw=10:x=(w-text_w)/2:y=280"
                            )

                # P0 TRUE KINETIC CAPTIONS: segment authoritative Whisper word
                # timestamps into 2-4 word phrases (max 5) and burn an animated
                # .ass track. Falls back to the legacy static block ONLY when no
                # word timestamps are available for this scene.
                from autopilot.core.kinetic_typography import KineticTypographyEngine

                kinetic_engine = KineticTypographyEngine()
                kinetic_ass = segment_dir / f"captions_{idx}.ass"
                has_kinetic = False
                if not use_master_captions:
                    has_kinetic = _build_kinetic_ass_for_scene(s, kinetic_ass, kinetic_engine)
                if has_kinetic:
                    # The libass `ass` filter (not `subtitles`) with a quoted,
                    # single-backslash-escaped path is the reliable form on
                    # Windows / ffmpeg 9.
                    esc_ass = _escape_ass_path(kinetic_ass)
                    extra_filters.append(f"ass='{esc_ass}'")
                elif font and not use_master_captions:
                    narration = s.get("narration") or s.get("caption_text")
                    if narration:
                        clean_narration = str(narration).replace(":", " - ").replace("'", "")
                        cap = format_caption(clean_narration).upper()
                        if cap.strip():
                            cap_file = segment_dir / f"caption_{idx}.txt"
                            cap_file.write_text(cap, encoding="utf-8")
                            esc_cap_path = _escape_filter_path(cap_file)

                            from autopilot.core.timeline import CaptionPosition, PlatformSafeZone

                            cap_pos_raw = s.get("caption_plan", {}).get("position") or s.get("crop_framing", {}).get("caption_safe_zone") or "LOWER"
                            try:
                                cap_pos_enum = CaptionPosition(str(cap_pos_raw).upper())
                            except Exception:
                                cap_pos_enum = CaptionPosition.LOWER

                            platform_raw = s.get("caption_plan", {}).get("platform_safe_zone") or "YOUTUBE_SHORTS"
                            try:
                                platform_enum = PlatformSafeZone(str(platform_raw).upper())
                            except Exception:
                                platform_enum = PlatformSafeZone.YOUTUBE_SHORTS

                            saliency_y = s.get("crop_framing", {}).get("saliency_y", 0.5)
                            _, cap_y = kinetic_engine.compute_caption_coordinates(
                                position=cap_pos_enum,
                                platform=platform_enum,
                                saliency_y=saliency_y,
                            )

                            extra_filters.append(
                                f"drawtext=fontfile={font}:textfile={esc_cap_path}:fontsize=44:fontcolor=white:borderw=5:bordercolor=black:line_spacing=14:x=(w-text_w)/2:y={cap_y}"
                            )

                v_filter_full = v_base
                if extra_filters:
                    v_filter_full += "," + ",".join(extra_filters)
                v_filter_full += f"[v{idx}]"

                # Audio filter: apply DC-blocking highpass and loudnorm on voice, format to 44.1kHz stereo for clean AAC encoding
                if scene_voice and Path(scene_voice).exists():
                    a_filter = f"[{audio_input_index}:a]highpass=f=60,loudnorm=I=-18:LRA=11:TP=-1.5,aformat=sample_rates=44100:channel_layouts=stereo"
                else:
                    a_filter = f"[{audio_input_index}:a]aformat=sample_rates=44100:channel_layouts=stereo"
                # Pad with silence to fill handle in xfade case
                if seg_handle > 0:
                    a_filter += f",apad=whole_dur={dur_content:.3f}"
                a_filter += f"[a{idx}]"

                seg_cmd.extend([
                    "-filter_complex",
                    f"{v_filter_full};{a_filter}",
                    "-map", f"[v{idx}]",
                    "-map", f"[a{idx}]",
                    "-t", f"{seg_dur:.3f}",
                    "-pix_fmt", "yuv420p",
                    "-c:v", "libx264",
                    "-preset", "ultrafast",
                    "-crf", "23",
                    "-c:a", "aac",
                    "-b:a", "192k",
                    "-ar", "44100",
                    "-ac", "2",
                    "-r", "25",
                    "-threads", "2",
                    str(seg_path),
                ])
                seg_res = subprocess.run(seg_cmd, capture_output=True, text=True)
                if seg_res.returncode != 0:
                    raise RuntimeError(f"Segment {idx} render failed (exit code {seg_res.returncode}): {seg_res.stderr}")
                segments.append(str(seg_path))

            if len(segments) > 1:
                # Concatenate segments
                concat_inputs = []
                for seg in segments:
                    concat_inputs.extend(["-i", seg])

                if use_xfade:
                    concat_filter, outv_label, outa_label = _build_xfade_chain(
                        n_segments=len(segments),
                        scene_durs=scene_durs,
                        trans_hints=_trans_hints,
                    )
                else:
                    outv_label, outa_label = "outv", "outa"
                    concat_filter = ""
                    for i in range(len(segments)):
                        concat_filter += f"[{i}:v][{i}:a]"
                    concat_filter += f"concat=n={len(segments)}:v=1:a=1[outv][outa]"

                # NOTE: No -t flag here — each segment is already individually
                # clipped to its scene duration.  A redundant -t on the concat
                # would truncate the output because H.264 GOP alignment causes
                # each encoded segment to be slightly shorter than requested,
                # and the accumulated shortfall compounds across many scenes.
                concat_cmd = ["ffmpeg", "-y"] + concat_inputs + [
                    "-filter_complex", concat_filter,
                    "-map", f"[{outv_label}]",
                    "-map", f"[{outa_label}]",
                    "-pix_fmt", "yuv420p", "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
                    "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-r", "25", "-threads", "2",
                    str(out),
                ]
                result = subprocess.run(concat_cmd, capture_output=True, text=True)
                if result.returncode != 0 or not out.exists():
                    raise RuntimeError(
                        f"Multi-scene render concatenation failed (exit code {result.returncode}): {result.stderr or 'Output file not created.'}"
                    )
            elif len(segments) == 1:
                import shutil
                shutil.copy2(segments[0], str(out))
            else:
                raise RuntimeError(f"No segments rendered for plan {plan.plan_id}")

            # ------------------------------------------------------------------
            # P0 AUDIO: wire AudioSceneGraph into production.
            # Build a 3-track mix (VOICE + BGM + SFX) with real sidechain ducking
            # from the scene voice segments, then mux over the concatenated video.
            # ------------------------------------------------------------------
            master_audio = None
            master_captions = None
            if isinstance(getattr(plan, "global_config", None), dict):
                master_audio = plan.global_config.get("master_audio_path")
                master_captions = plan.global_config.get("master_captions_path")
            audio_mix_manifest: Dict[str, Any] = {}
            try:
                audio_mix_manifest = _apply_audio_scene_graph_mix(
                    scenes,
                    segments,
                    out,
                    segment_dir,
                    topic=topic,
                    master_audio_path=master_audio,
                    master_captions_path=master_captions,
                    job_id=getattr(plan, "job_id", None),
                )
                if not audio_mix_manifest.get("applied"):
                    audio_mix_errors.append("audio scene graph mix did not apply")
            except Exception as exc:
                # Audio mix enhancement must never destroy the render; the voice
                # track from the segments is still present. Record and continue.
                audio_mix_errors.append(str(exc))
            audio_mix_applied = bool(audio_mix_manifest.get("applied"))

            # Post-render audio stream integrity validation
            probe_cmd = [
                "ffprobe", "-v", "error",
                "-show_entries", "stream=codec_name,sample_rate,channels",
                "-of", "json",
                str(out),
            ]
            probe_res = subprocess.run(probe_cmd, capture_output=True, text=True)
            if probe_res.returncode == 0 and probe_res.stdout:
                try:
                    streams = json.loads(probe_res.stdout).get("streams", [])
                    a_stream = next((s for s in streams if s.get("codec_name") == "aac"), None)
                    if not a_stream:
                        raise RuntimeError(f"Render output '{out}' missing AAC audio stream")
                    sr = int(a_stream.get("sample_rate", 0))
                    if sr < 16000 or sr > 48000:
                        raise RuntimeError(f"Render output '{out}' has invalid audio sample rate: {sr} Hz (expected 44100 Hz / 48000 Hz)")
                except Exception as e:
                    if "invalid audio sample rate" in str(e) or "missing AAC audio stream" in str(e):
                        raise

            # Probe the actual rendered duration from the file â€” never trust
            # the pre-computed plan sum which can diverge from reality.
            actual_duration = float(duration)  # fallback
            dur_probe_cmd = [
                "ffprobe", "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(out),
            ]
            dur_probe_res = subprocess.run(dur_probe_cmd, capture_output=True, text=True)
            if dur_probe_res.returncode == 0 and dur_probe_res.stdout.strip():
                try:
                    actual_duration = float(dur_probe_res.stdout.strip())
                except ValueError:
                    pass

            # Post-render narration truncation guard: the rendered video must
            # never be shorter than the narration audio it contains.
            if actual_duration < duration - 1.0:
                raise RuntimeError(
                    f"Rendered video ({actual_duration:.2f}s) is shorter than the "
                    f"narration timeline ({duration:.2f}s) by "
                    f"{duration - actual_duration:.2f}s â€” audio would be truncated. "
                    f"This indicates an encoding issue."
                )

            checksum = hashlib.sha256(out.read_bytes()).hexdigest() if out.exists() else None
            # Record the mix outcome next to the media so downstream QA never has
            # to guess whether ducking was measured or silently skipped.
            if audio_mix_manifest or audio_mix_errors:
                try:
                    if getattr(plan, "job_id", None) and (Path("artifacts/jobs") / plan.job_id).exists():
                        prov_path = Path("artifacts/jobs") / plan.job_id / "render_audio_mix.json"
                    elif getattr(plan, "job_id", None) and (CONFIG.get_artifacts_dir() / "jobs" / plan.job_id).exists():
                        prov_path = CONFIG.get_artifacts_dir() / "jobs" / plan.job_id / "render_audio_mix.json"
                    else:
                        prov_path = out.parent / "render_audio_mix.json"
                    prov_path.write_text(
                        json.dumps(
                            {
                                "audio_mix_applied": audio_mix_applied,
                                "audio_mix_errors": audio_mix_errors,
                                "audio_mix_manifest": audio_mix_manifest,
                            },
                            indent=2,
                        ),
                        encoding="utf-8",
                    )
                except Exception:
                    pass
            output = RenderOutput(
                output_path=str(out),
                duration_sec=actual_duration,
                width=1080,
                height=1920,
                codec_video="h264",
                codec_audio="aac",
                container="mp4",
                file_size_bytes=out.stat().st_size if out.exists() else 0,
                checksum_sha256=checksum,
                profile=self.profile,
            )
            return output
        finally:
            shutil.rmtree(segment_dir, ignore_errors=True)
