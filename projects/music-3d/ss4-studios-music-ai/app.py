import asyncio
import base64
import json
import math
import os
import shutil
import struct
import time
import uuid
import wave
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, File, Form, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from studio_features import (
    STEMS_DIR,
    UPLOADS_DIR,
    blend_remix_audio,
    load_personas,
    run_stem_separation,
    save_personas,
    splice_audio_section,
)
from visuals import (
    VISUALS_DIR,
    load_visuals,
    render_visual_project,
    save_visuals,
)

BASE_DIR = Path(__file__).resolve().parent
STATIC_DIR = BASE_DIR / "static"
TRACKS_DIR = BASE_DIR / "tracks"
LIBRARY_FILE = TRACKS_DIR / "library.json"

TRACKS_DIR.mkdir(parents=True, exist_ok=True)
STATIC_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="SS4 Studios Music AI", version="1.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

executor = ThreadPoolExecutor(max_workers=3)
JOBS: Dict[str, Dict[str, Any]] = {}

ACE_STEP_JAM_URL = "https://victor-ace-step-jam.hf.space"


class GenerateRequest(BaseModel):
    mode: str = Field(default="simple", pattern="^(simple|custom)$")
    title: Optional[str] = ""
    description: Optional[str] = ""
    instrumental: bool = False
    tags: Optional[str] = ""
    bpm: int = Field(default=110, ge=60, le=200)
    duration: float = Field(default=30.0, ge=10.0, le=120.0)
    lyrics: Optional[str] = ""
    hf_token: Optional[str] = ""
    demo_mode: bool = False


class VisualRequest(BaseModel):
    track_id: str
    mode: str = Field(default="lyric_video", pattern="^(cover_art|lyric_video|ai_video)$")
    prompt: Optional[str] = ""
    aspect_ratio: str = Field(default="16:9", pattern="^(1:1|16:9|9:16)$")
    font_name: str = Field(default="Arial")
    font_color: str = Field(default="#ffffff")
    lyric_position: str = Field(default="bottom", pattern="^(top|center|bottom)$")
    clip_duration: float = Field(default=6.0, ge=5.0, le=15.0)
    extend_timeline: bool = True
    lyrics_override: Optional[str] = ""
    hf_token: Optional[str] = ""
    demo_mode: bool = False


class StemsRequest(BaseModel):
    hf_token: Optional[str] = ""
    demo_mode: bool = False


class EditLyricsRequest(BaseModel):
    lyrics: str
    start_sec: float = Field(default=0.0, ge=0.0)
    end_sec: float = Field(default=15.0, ge=1.0)
    prompt: Optional[str] = ""
    hf_token: Optional[str] = ""
    demo_mode: bool = False


class PersonaRequest(BaseModel):
    name: str
    tags: str = ""
    bpm: int = 110
    vocal_description: str = ""
    seed: str = "-1"
    source_track_id: Optional[str] = None


def _load_library() -> List[Dict[str, Any]]:
    if not LIBRARY_FILE.exists():
        return []
    try:
        data = json.loads(LIBRARY_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def _save_library(items: List[Dict[str, Any]]) -> None:
    LIBRARY_FILE.write_text(json.dumps(items, indent=2), encoding="utf-8")


def _derive_title(req: GenerateRequest) -> str:
    if req.title and req.title.strip():
        return req.title.strip()[:60]
    source = (req.description or req.tags or "Untitled Track").strip()
    words = [w.strip(",.") for w in source.split() if w.strip(",.")]
    if not words:
        return "SS4 Studio Session"
    return " ".join(words[:5]).title()


def _build_ace_step_inputs(req: GenerateRequest) -> tuple[str, str]:
    if req.mode == "simple":
        desc = (req.description or "upbeat electronic pop").strip()
        tags = f"{desc}, {req.bpm} BPM, studio quality, rich arrangement"
        if req.instrumental:
            tags += ", instrumental, no vocals"
            lyrics = "[instrumental]"
        else:
            tags += ", vocals, lead singing"
            lyrics = (
                req.lyrics.strip()
                if req.lyrics and req.lyrics.strip()
                else (
                    "[verse]\n"
                    f"Chasing echoes of {desc[:40]}\n"
                    "Neon shadows dancing on the floor\n\n"
                    "[chorus]\n"
                    "Turn the signal up and let it play\n"
                    "SS4 Studios lighting up the way\n"
                )
            )
    else:
        raw_tags = (req.tags or "electronic, pop, melodic, synth").strip()
        tags = f"{raw_tags}, {req.bpm} BPM"
        if req.instrumental:
            tags += ", instrumental, no vocals"
            lyrics = "[instrumental]"
        else:
            if "vocal" not in raw_tags.lower() and "sing" not in raw_tags.lower():
                tags += ", vocals, clear singing"
            lyrics = (req.lyrics or "").strip() or "[instrumental]"
    return tags, lyrics


def _synthesize_demo_wav(
    out_path: Path, duration: float, bpm: int, tags: str
) -> None:
    """Pure-Python stereo 22.05kHz synth fallback when HF Space queue is busy."""
    sample_rate = 22050
    dur = max(10.0, min(float(duration), 45.0))
    total_samples = int(sample_rate * dur)
    beat_sec = 60.0 / max(60, min(bpm, 200))

    lower_tags = tags.lower()
    if any(k in lower_tags for k in ("dark", "trap", "metal", "sad", "minor", "lofi")):
        chords = [
            (220.00, 261.63, 329.63),
            (174.61, 220.00, 261.63),
            (261.63, 329.63, 392.00),
            (196.00, 246.94, 293.66),
        ]
    else:
        chords = [
            (261.63, 329.63, 392.00),
            (196.00, 246.94, 293.66),
            (220.00, 261.63, 329.63),
            (174.61, 220.00, 261.63),
        ]

    bar_sec = beat_sec * 4.0
    arp_step = beat_sec / 2.0

    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)

        chunk_size = 4096
        frames = bytearray()
        for i in range(total_samples):
            t = i / sample_rate
            bar_idx = int(t / bar_sec) % len(chords)
            chord = chords[bar_idx]

            pad = sum(math.sin(2.0 * math.pi * f * t) for f in chord) * 0.14
            bass_freq = chord[0] * 0.5
            beat_pos = (t % beat_sec) / beat_sec
            bass_env = math.exp(-beat_pos * 2.5)
            bass = math.sin(2.0 * math.pi * bass_freq * t) * 0.25 * bass_env

            arp_idx = int(t / arp_step) % len(chord)
            arp_pos = (t % arp_step) / arp_step
            arp_env = math.exp(-arp_pos * 5.0)
            arp = (
                math.sin(2.0 * math.pi * (chord[arp_idx] * 2.0) * t)
                * 0.16
                * arp_env
            )

            kick_env = math.exp(-beat_pos * 18.0)
            kick_freq = 48.0 + 95.0 * math.exp(-beat_pos * 30.0)
            kick = math.sin(2.0 * math.pi * kick_freq * t) * 0.35 * kick_env

            fade = 1.0
            if t < 0.15:
                fade = t / 0.15
            elif t > dur - 0.5:
                fade = max(0.0, (dur - t) / 0.5)

            left = (pad + bass + kick + arp * 0.7) * fade
            right = (pad + bass + kick + arp * 1.1) * fade

            l_int = max(-32767, min(32767, int(left * 32767)))
            r_int = max(-32767, min(32767, int(right * 32767)))
            frames.extend(struct.pack("<hh", l_int, r_int))

            if len(frames) >= chunk_size * 4:
                wf.writeframes(bytes(frames))
                frames.clear()

        if frames:
            wf.writeframes(bytes(frames))


def _generate_track_worker(job_id: str, req: GenerateRequest) -> None:
    job = JOBS[job_id]
    tags, lyrics = _build_ace_step_inputs(req)
    title = _derive_title(req)
    track_id = job_id
    out_file = TRACKS_DIR / f"{track_id}.wav"

    source_engine = "ace-step-jam-cloud"
    fallback_reason = None

    if req.demo_mode:
        job["status"] = "generating"
        job["stage"] = "Synthesizing in SS4 Demo Mode (instrumental)..."
        job["progress"] = 45
        time.sleep(0.8)
        _synthesize_demo_wav(out_file, req.duration, req.bpm, tags)
        source_engine = "ss4-demo-synth"
    else:
        try:
            job["status"] = "generating"
            job["stage"] = "Connecting to ACE-Step Cloud (victor/ace-step-jam)..."
            job["progress"] = 20

            from gradio_client import Client

            token = (req.hf_token or os.environ.get("HF_TOKEN") or "").strip() or None
            client = Client(ACE_STEP_JAM_URL, token=token)
            job["stage"] = "Composing vocals & music on ACE-Step cloud GPU..."
            job["progress"] = 50

            is_simple = (
                req.mode == "simple"
                and not (req.lyrics and req.lyrics.strip())
                and not req.instrumental
            )

            if is_simple:
                desc = (req.description or "upbeat electronic pop").strip()
                result = client.predict(
                    description=f"{desc}, {req.bpm} BPM, vocals, clear singing",
                    audio_duration=float(req.duration),
                    seed=-1,
                    community=False,
                    api_name="/create",
                )
            else:
                result = client.predict(
                    prompt=tags,
                    lyrics=lyrics,
                    audio_duration=float(req.duration),
                    infer_step=8,
                    guidance_scale=7.0,
                    seed=-1,
                    lora_name_or_path="",
                    lora_weight=0.8,
                    api_name="/generate",
                )

            audio_val = result[0] if isinstance(result, (list, tuple)) else result
            if isinstance(audio_val, dict):
                audio_val = audio_val.get("path") or audio_val.get("url")

            if not audio_val:
                raise RuntimeError("ACE-Step returned no audio data.")

            job["stage"] = "Finalizing track & saving to SS4 Library..."
            job["progress"] = 90

            audio_str = str(audio_val)
            if audio_str.startswith("data:audio/") and ";base64," in audio_str:
                header, b64_data = audio_str.split(";base64,", 1)
                ext = ".mp3" if "mpeg" in header or "mp3" in header else ".wav"
                out_file = TRACKS_DIR / f"{track_id}{ext}"
                out_file.write_bytes(base64.b64decode(b64_data))
            elif os.path.exists(audio_str):
                ext = Path(audio_str).suffix.lower() or ".wav"
                out_file = TRACKS_DIR / f"{track_id}{ext}"
                shutil.copyfile(audio_str, str(out_file))
            else:
                raise RuntimeError("Unexpected audio response format from ACE-Step.")
        except Exception as exc:
            err_msg = str(exc)
            fallback_reason = err_msg
            source_engine = "ss4-demo-fallback"
            if "ZeroGPU quota" in err_msg:
                job["stage"] = "HF ZeroGPU quota reached — using Demo Synth (add a free HF Token for cloud vocals)..."
            else:
                job["stage"] = "Cloud queue busy — generating via SS4 Demo Synth..."
            job["progress"] = 65
            _synthesize_demo_wav(out_file, req.duration, req.bpm, tags)

    track_meta = {
        "id": track_id,
        "title": title,
        "mode": req.mode,
        "tags": tags,
        "lyrics": lyrics,
        "bpm": req.bpm,
        "duration": req.duration,
        "instrumental": req.instrumental,
        "engine": source_engine,
        "fallback_reason": fallback_reason,
        "filename": out_file.name,
        "created_at": int(time.time()),
    }

    library = _load_library()
    library.insert(0, track_meta)
    _save_library(library)

    job["status"] = "completed"
    job["stage"] = (
        "Ready (Demo Synth fallback — add HF Token for cloud vocals)"
        if source_engine == "ss4-demo-fallback"
        else "Ready"
    )
    job["progress"] = 100
    job["track"] = track_meta


def _find_track_file(track_id: str) -> tuple[Path, str]:
    library = _load_library()
    meta = next((t for t in library if t.get("id") == track_id), None)
    if meta and meta.get("filename"):
        p = TRACKS_DIR / meta["filename"]
        if p.exists():
            ext = p.suffix.lower()
            mime = "audio/mpeg" if ext == ".mp3" else "audio/flac" if ext == ".flac" else "audio/wav"
            return p, mime
    for ext, mime in ((".mp3", "audio/mpeg"), (".wav", "audio/wav"), (".flac", "audio/flac")):
        p = TRACKS_DIR / f"{track_id}{ext}"
        if p.exists():
            return p, mime
    raise HTTPException(status_code=404, detail="Audio file not found")


@app.get("/", response_class=HTMLResponse)
async def serve_index():
    index_file = STATIC_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Frontend not found")
    return HTMLResponse(index_file.read_text(encoding="utf-8"))


@app.get("/api/health")
async def health():
    return {"status": "ok", "studio": "SS4 Studios", "space": ACE_STEP_JAM_URL}


@app.post("/api/generate")
async def start_generation(req: GenerateRequest):
    job_id = uuid.uuid4().hex[:12]
    JOBS[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "stage": "Initializing SS4 generation pipeline...",
        "progress": 5,
        "started_at": time.time(),
        "track": None,
    }
    loop = asyncio.get_running_loop()
    loop.run_in_executor(executor, _generate_track_worker, job_id, req)
    return {"job_id": job_id, "status": "queued"}


@app.get("/api/status/{job_id}")
async def get_status(job_id: str):
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    elapsed = round(time.time() - job["started_at"], 1)
    return {**job, "elapsed_seconds": elapsed}


@app.get("/api/tracks")
async def list_tracks():
    return {"tracks": _load_library()}


@app.delete("/api/tracks/{track_id}")
async def delete_track(track_id: str):
    library = _load_library()
    meta = next((t for t in library if t.get("id") == track_id), None)
    if not meta:
        raise HTTPException(status_code=404, detail="Track not found")
    updated = [t for t in library if t.get("id") != track_id]
    _save_library(updated)
    for ext in (".wav", ".mp3", ".flac"):
        f = TRACKS_DIR / f"{track_id}{ext}"
        if f.exists():
            f.unlink()
    return {"deleted": track_id}


@app.get("/api/tracks/{track_id}/audio")
async def stream_track_audio(track_id: str):
    audio_file, media_type = _find_track_file(track_id)
    return FileResponse(
        path=audio_file,
        media_type=media_type,
        headers={"Accept-Ranges": "bytes"},
    )


@app.get("/api/tracks/{track_id}/download")
async def download_track(track_id: str, fmt: str = "wav"):
    audio_file, media_type = _find_track_file(track_id)

    library = _load_library()
    meta = next((t for t in library if t.get("id") == track_id), {})
    safe_title = "".join(
        c if c.isalnum() or c in (" ", "-", "_") else "_"
        for c in meta.get("title", f"ss4_{track_id}")
    ).strip().replace(" ", "_")

    ext = audio_file.suffix.lstrip(".") or "wav"
    target_path = audio_file

    if fmt.lower() != ext:
        ffmpeg_bin = shutil.which("ffmpeg")
        if ffmpeg_bin:
            converted = TRACKS_DIR / f"{track_id}.{fmt.lower()}"
            if not converted.exists():
                import subprocess

                subprocess.run(
                    [ffmpeg_bin, "-y", "-i", str(audio_file), str(converted)],
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    check=False,
                )
            if converted.exists():
                target_path = converted
                ext = fmt.lower()
                media_type = "audio/mpeg" if ext == "mp3" else "audio/wav"

    return FileResponse(
        path=target_path,
        media_type=media_type,
        filename=f"{safe_title or track_id}.{ext}",
    )


app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")


def _visual_worker(job_id: str, req: VisualRequest) -> None:
    job = JOBS[job_id]
    try:
        audio_file, _ = _find_track_file(req.track_id)
        library = _load_library()
        meta = next((t for t in library if t.get("id") == req.track_id), {})
        track_title = meta.get("title", "SS4 Track")
        lyrics = req.lyrics_override.strip() if req.lyrics_override and req.lyrics_override.strip() else meta.get("lyrics", "")
        prompt = req.prompt.strip() if req.prompt and req.prompt.strip() else f"{meta.get('tags', 'neon music studio')}, {track_title}"
        token = (req.hf_token or os.environ.get("HF_TOKEN") or "").strip() or None

        def _prog(pct: int, msg: str) -> None:
            job["status"] = "generating"
            job["progress"] = pct
            job["stage"] = msg

        result = render_visual_project(
            visual_id=job_id,
            audio_path=audio_file,
            track_title=track_title,
            lyrics=lyrics,
            mode=req.mode,
            prompt=prompt,
            aspect_ratio=req.aspect_ratio,
            font_name=req.font_name,
            font_color=req.font_color,
            lyric_position=req.lyric_position,
            clip_duration=req.clip_duration,
            extend_timeline=req.extend_timeline,
            hf_token=token,
            demo_mode=req.demo_mode,
            progress_cb=_prog,
        )
        result["track_id"] = req.track_id
        result["title"] = track_title
        result["created_at"] = int(time.time())

        all_v = load_visuals()
        all_v.insert(0, result)
        save_visuals(all_v)

        job["status"] = "completed"
        job["progress"] = 100
        job["stage"] = "Visual Ready"
        job["visual"] = result
    except Exception as exc:
        job["status"] = "failed"
        job["stage"] = f"Visual failed: {exc}"


@app.post("/api/visuals/generate")
async def start_visual_generation(req: VisualRequest):
    _find_track_file(req.track_id)
    job_id = uuid.uuid4().hex[:12]
    JOBS[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "stage": "Initializing SS4 Visuals Studio...",
        "progress": 5,
        "started_at": time.time(),
        "visual": None,
    }
    loop = asyncio.get_running_loop()
    loop.run_in_executor(executor, _visual_worker, job_id, req)
    return {"job_id": job_id, "status": "queued"}


@app.get("/api/visuals")
async def get_visuals():
    return {"visuals": load_visuals()}


@app.get("/api/visuals/{visual_id}/video")
async def stream_visual_video(visual_id: str):
    mp4 = VISUALS_DIR / f"{visual_id}.mp4"
    if not mp4.exists():
        raise HTTPException(status_code=404, detail="Visual MP4 not found")
    return FileResponse(path=mp4, media_type="video/mp4", headers={"Accept-Ranges": "bytes"})


@app.get("/api/visuals/{visual_id}/cover")
async def get_visual_cover(visual_id: str):
    png = VISUALS_DIR / f"{visual_id}_cover.png"
    if not png.exists():
        raise HTTPException(status_code=404, detail="Cover art not found")
    return FileResponse(path=png, media_type="image/png")


@app.get("/api/visuals/{visual_id}/download")
async def download_visual(visual_id: str):
    mp4 = VISUALS_DIR / f"{visual_id}.mp4"
    if not mp4.exists():
        raise HTTPException(status_code=404, detail="Visual MP4 not found")
    return FileResponse(path=mp4, media_type="video/mp4", filename=f"ss4_visual_{visual_id}.mp4")


# --- 1. Stem Separation ("Split Stems") ---
def _stems_worker(job_id: str, track_id: str, req: StemsRequest) -> None:
    job = JOBS[job_id]
    try:
        audio_file, _ = _find_track_file(track_id)
        token = (req.hf_token or os.environ.get("HF_TOKEN") or "").strip() or None

        def _prog(pct: int, msg: str) -> None:
            job["status"] = "generating"
            job["progress"] = pct
            job["stage"] = msg

        res = run_stem_separation(track_id, audio_file, token, req.demo_mode, _prog)
        library = _load_library()
        for t in library:
            if t.get("id") == track_id:
                t["stems"] = res
                break
        _save_library(library)

        job["status"] = "completed"
        job["progress"] = 100
        job["stage"] = f"Stems Ready ({res['engine']})"
        job["stems"] = res
    except Exception as exc:
        job["status"] = "failed"
        job["stage"] = f"Stem split failed: {exc}"


@app.post("/api/tracks/{track_id}/stems")
async def split_track_stems(track_id: str, req: StemsRequest):
    _find_track_file(track_id)
    job_id = uuid.uuid4().hex[:12]
    JOBS[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "stage": "Preparing 4-stem separation...",
        "progress": 5,
        "started_at": time.time(),
        "stems": None,
    }
    loop = asyncio.get_running_loop()
    loop.run_in_executor(executor, _stems_worker, job_id, track_id, req)
    return {"job_id": job_id, "status": "queued"}


@app.get("/api/tracks/{track_id}/stems/{stem_name}/audio")
async def stream_stem_audio(track_id: str, stem_name: str):
    if stem_name not in ("vocals", "drums", "bass", "other"):
        raise HTTPException(status_code=400, detail="Invalid stem name")
    p = STEMS_DIR / track_id / f"{stem_name}.wav"
    if not p.exists():
        raise HTTPException(status_code=404, detail="Stem not found")
    return FileResponse(path=p, media_type="audio/wav", headers={"Accept-Ranges": "bytes"})


@app.get("/api/tracks/{track_id}/stems/{stem_name}/download")
async def download_stem_audio(track_id: str, stem_name: str):
    if stem_name not in ("vocals", "drums", "bass", "other"):
        raise HTTPException(status_code=400, detail="Invalid stem name")
    p = STEMS_DIR / track_id / f"{stem_name}.wav"
    if not p.exists():
        raise HTTPException(status_code=404, detail="Stem not found")
    return FileResponse(path=p, media_type="audio/wav", filename=f"{track_id}_{stem_name}.wav")


# --- 2. Edit Lyrics (Section Repaint / Regenerate) ---
def _edit_lyrics_worker(job_id: str, orig_track_id: str, req: EditLyricsRequest) -> None:
    job = JOBS[job_id]
    try:
        orig_file, _ = _find_track_file(orig_track_id)
        library = _load_library()
        orig_meta = next((t for t in library if t.get("id") == orig_track_id), {})
        bpm = int(orig_meta.get("bpm", 110))
        tags = (req.prompt or "").strip() or orig_meta.get("tags", "pop, vocals, clear singing")
        section_dur = max(5.0, min(60.0, float(req.end_sec) - float(req.start_sec)))

        temp_section = TRACKS_DIR / f"{job_id}_section.wav"
        out_wav = TRACKS_DIR / f"{job_id}.wav"
        engine_used = "ace-step-jam-repaint"

        if req.demo_mode:
            job["status"] = "generating"
            job["stage"] = "Synthesizing replacement section (Demo Mode)..."
            job["progress"] = 45
            _synthesize_demo_wav(temp_section, section_dur, bpm, tags)
            engine_used = "ss4-demo-repaint"
        else:
            try:
                job["status"] = "generating"
                job["stage"] = f"Regenerating vocal section ({req.start_sec:.1f}s–{req.end_sec:.1f}s) on ACE-Step..."
                job["progress"] = 40
                from gradio_client import Client

                token = (req.hf_token or os.environ.get("HF_TOKEN") or "").strip() or None
                client = Client(ACE_STEP_JAM_URL, token=token)
                res = client.predict(
                    prompt=f"{tags}, vocals, clear singing",
                    lyrics=req.lyrics,
                    audio_duration=section_dur,
                    infer_step=8,
                    guidance_scale=7.0,
                    seed=-1,
                    lora_name_or_path="",
                    lora_weight=0.8,
                    api_name="/generate",
                )
                audio_val = res[0] if isinstance(res, (list, tuple)) else res
                audio_str = str(audio_val.get("path") if isinstance(audio_val, dict) else audio_val)
                if audio_str.startswith("data:audio/") and ";base64," in audio_str:
                    _, b64_data = audio_str.split(";base64,", 1)
                    temp_section.write_bytes(base64.b64decode(b64_data))
                elif os.path.exists(audio_str):
                    shutil.copyfile(audio_str, str(temp_section))
                else:
                    raise RuntimeError("No section audio returned")
            except Exception:
                engine_used = "ss4-demo-repaint-fallback"
                _synthesize_demo_wav(temp_section, section_dur, bpm, tags)

        job["stage"] = "Splicing new vocal section into track..."
        job["progress"] = 80
        new_dur = splice_audio_section(orig_file, temp_section, req.start_sec, req.end_sec, out_wav)
        if temp_section.exists():
            temp_section.unlink(missing_ok=True)

        base_title = orig_meta.get("title", "Track").split(" (Edit")[0]
        new_meta = {
            "id": job_id,
            "title": f"{base_title} (Edited)",
            "mode": "custom",
            "tags": tags,
            "lyrics": req.lyrics,
            "bpm": bpm,
            "duration": new_dur,
            "instrumental": False,
            "engine": engine_used,
            "fallback_reason": None,
            "filename": out_wav.name,
            "created_at": int(time.time()),
        }
        library = _load_library()
        library.insert(0, new_meta)
        _save_library(library)

        job["status"] = "completed"
        job["progress"] = 100
        job["stage"] = "Edited Version Ready"
        job["track"] = new_meta
    except Exception as exc:
        job["status"] = "failed"
        job["stage"] = f"Lyric edit failed: {exc}"


@app.post("/api/tracks/{track_id}/edit-lyrics")
async def edit_track_lyrics(track_id: str, req: EditLyricsRequest):
    _find_track_file(track_id)
    job_id = uuid.uuid4().hex[:12]
    JOBS[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "stage": "Preparing vocal section edit...",
        "progress": 5,
        "started_at": time.time(),
        "track": None,
    }
    loop = asyncio.get_running_loop()
    loop.run_in_executor(executor, _edit_lyrics_worker, job_id, track_id, req)
    return {"job_id": job_id, "status": "queued"}


# --- 3. Reference Audio Upload / Remix ---
def _remix_worker(
    job_id: str,
    ref_path: Path,
    style_prompt: str,
    lyrics: str,
    bpm: int,
    duration: float,
    remix_strength: float,
    hf_token: Optional[str],
    demo_mode: bool,
) -> None:
    job = JOBS[job_id]
    try:
        gen_path = TRACKS_DIR / f"{job_id}_gen.wav"
        out_wav = TRACKS_DIR / f"{job_id}.wav"
        engine_used = "ace-step-remix-cloud"
        tags = f"{style_prompt}, {bpm} BPM"

        if demo_mode:
            job["status"] = "generating"
            job["stage"] = "Synthesizing remix layer (Demo Mode)..."
            job["progress"] = 45
            _synthesize_demo_wav(gen_path, duration, bpm, tags)
            engine_used = "ss4-demo-remix"
        else:
            try:
                job["status"] = "generating"
                job["stage"] = "Generating remix arrangement on ACE-Step Cloud..."
                job["progress"] = 45
                from gradio_client import Client

                client = Client(ACE_STEP_JAM_URL, token=hf_token or None)
                res = client.predict(
                    prompt=tags,
                    lyrics=lyrics.strip() or "[instrumental]",
                    audio_duration=float(duration),
                    infer_step=8,
                    guidance_scale=7.0,
                    seed=-1,
                    lora_name_or_path="",
                    lora_weight=0.8,
                    api_name="/generate",
                )
                audio_val = res[0] if isinstance(res, (list, tuple)) else res
                audio_str = str(audio_val.get("path") if isinstance(audio_val, dict) else audio_val)
                if audio_str.startswith("data:audio/") and ";base64," in audio_str:
                    _, b64_data = audio_str.split(";base64,", 1)
                    gen_path.write_bytes(base64.b64decode(b64_data))
                elif os.path.exists(audio_str):
                    shutil.copyfile(audio_str, str(gen_path))
                else:
                    raise RuntimeError("No remix audio returned")
            except Exception:
                engine_used = "ss4-demo-remix-fallback"
                _synthesize_demo_wav(gen_path, duration, bpm, tags)

        job["stage"] = "Blending reference melody/beat with remix..."
        job["progress"] = 85
        final_dur = blend_remix_audio(ref_path, gen_path, out_wav, mix_ratio=remix_strength)
        if gen_path.exists():
            gen_path.unlink(missing_ok=True)

        track_meta = {
            "id": job_id,
            "title": f"Remix: {' '.join(style_prompt.split()[:4]).title() or 'Session'}",
            "mode": "custom",
            "tags": tags,
            "lyrics": lyrics or "[instrumental]",
            "bpm": bpm,
            "duration": final_dur,
            "instrumental": not bool(lyrics.strip()),
            "engine": engine_used,
            "fallback_reason": None,
            "filename": out_wav.name,
            "created_at": int(time.time()),
        }
        library = _load_library()
        library.insert(0, track_meta)
        _save_library(library)

        job["status"] = "completed"
        job["progress"] = 100
        job["stage"] = "Remix Ready"
        job["track"] = track_meta
    except Exception as exc:
        job["status"] = "failed"
        job["stage"] = f"Remix failed: {exc}"


@app.post("/api/remix")
async def upload_and_remix(
    audio: UploadFile = File(...),
    style_prompt: str = Form("cyberpunk synthwave, punchy drums"),
    lyrics: str = Form(""),
    bpm: int = Form(110),
    duration: float = Form(25.0),
    remix_strength: float = Form(0.72),
    hf_token: str = Form(""),
    demo_mode: bool = Form(False),
):
    job_id = uuid.uuid4().hex[:12]
    ext = Path(audio.filename or "ref.wav").suffix.lower() or ".wav"
    ref_path = UPLOADS_DIR / f"{job_id}{ext}"
    ref_path.write_bytes(await audio.read())

    JOBS[job_id] = {
        "job_id": job_id,
        "status": "queued",
        "stage": "Uploaded reference audio — preparing remix...",
        "progress": 10,
        "started_at": time.time(),
        "track": None,
    }
    token = (hf_token or os.environ.get("HF_TOKEN") or "").strip() or None
    loop = asyncio.get_running_loop()
    loop.run_in_executor(
        executor,
        _remix_worker,
        job_id,
        ref_path,
        style_prompt,
        lyrics,
        bpm,
        duration,
        remix_strength,
        token,
        demo_mode,
    )
    return {"job_id": job_id, "status": "queued"}


# --- 4. Vocal Personas (personas.json) ---
@app.get("/api/personas")
async def get_personas():
    return {"personas": load_personas()}


@app.post("/api/personas")
async def create_persona(req: PersonaRequest):
    personas = load_personas()
    persona = {
        "id": uuid.uuid4().hex[:10],
        "name": req.name.strip() or "SS4 Artist",
        "tags": req.tags.strip(),
        "bpm": req.bpm,
        "vocal_description": req.vocal_description.strip(),
        "seed": req.seed,
        "source_track_id": req.source_track_id,
        "created_at": int(time.time()),
    }
    personas.insert(0, persona)
    save_personas(personas)
    return {"persona": persona}


@app.delete("/api/personas/{persona_id}")
async def remove_persona(persona_id: str):
    personas = load_personas()
    updated = [p for p in personas if p.get("id") != persona_id]
    if len(updated) == len(personas):
        raise HTTPException(status_code=404, detail="Persona not found")
    save_personas(updated)
    return {"deleted": persona_id}
