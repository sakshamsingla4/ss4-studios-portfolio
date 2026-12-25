import json
import os
import shutil
import time
import uuid
import wave
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np

BASE_DIR = Path(__file__).resolve().parent
TRACKS_DIR = BASE_DIR / "tracks"
STEMS_DIR = TRACKS_DIR / "stems"
UPLOADS_DIR = TRACKS_DIR / "uploads"
PERSONAS_FILE = BASE_DIR / "personas.json"

STEMS_DIR.mkdir(parents=True, exist_ok=True)
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

DEMUCS_SPACE_URL = "https://nakas-demucs-playground.hf.space"


def load_personas() -> List[Dict[str, Any]]:
    if not PERSONAS_FILE.exists():
        return []
    try:
        data = json.loads(PERSONAS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_personas(items: List[Dict[str, Any]]) -> None:
    PERSONAS_FILE.write_text(json.dumps(items, indent=2), encoding="utf-8")


def _write_wav_float(out_path: Path, samples: np.ndarray, sr: int) -> None:
    """Write float32 [-1..1] (N, 2) or (N,) array to 16-bit stereo WAV."""
    if samples.ndim == 1:
        samples = np.stack([samples, samples], axis=1)
    clipped = np.clip(samples, -1.0, 1.0)
    pcm = (clipped * 32767.0).astype(np.int16)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


def _load_audio_array(audio_path: Path, target_sr: int = 22050) -> Tuple[np.ndarray, int]:
    from moviepy import AudioFileClip

    clip = AudioFileClip(str(audio_path))
    try:
        arr = clip.to_soundarray(fps=target_sr)
        if arr.ndim == 1:
            arr = np.stack([arr, arr], axis=1)
        return arr.astype(np.float32), target_sr
    finally:
        clip.close()


def _dsp_split_stems_fallback(audio_path: Path, out_dir: Path) -> Dict[str, Path]:
    """Fast pure-NumPy FFT + Mid/Side stem splitter fallback when Demucs Space is busy."""
    arr, sr = _load_audio_array(audio_path, target_sr=22050)
    n = len(arr)
    freqs = np.fft.rfftfreq(n, d=1.0 / sr)

    left = arr[:, 0]
    right = arr[:, 1]
    mid = 0.5 * (left + right)
    side = 0.5 * (left - right)

    spec_l = np.fft.rfft(left)
    spec_r = np.fft.rfft(right)
    spec_mid = np.fft.rfft(mid)
    spec_side = np.fft.rfft(side)

    # 1. Bass (< 220 Hz)
    bass_mask = (freqs < 220.0).astype(np.float32)
    bass = np.stack([np.fft.irfft(spec_l * bass_mask, n=n), np.fft.irfft(spec_r * bass_mask, n=n)], axis=1)

    # 2. Vocals (center-panned 260 Hz - 3800 Hz)
    vox_mask = ((freqs >= 260.0) & (freqs <= 3800.0)).astype(np.float32)
    vox_mono = np.fft.irfft(spec_mid * vox_mask, n=n)
    vocals = np.stack([vox_mono, vox_mono], axis=1)

    # 3. Drums (high-frequency transients > 4200 Hz + punchy mid-low 60-180 Hz)
    drum_mask = ((freqs > 4200.0) | ((freqs >= 60.0) & (freqs <= 160.0))).astype(np.float32)
    drums = np.stack([np.fft.irfft(spec_l * drum_mask, n=n) * 0.85, np.fft.irfft(spec_r * drum_mask, n=n) * 0.85], axis=1)

    # 4. Other / Instrumental (stereo side + harmonic residual)
    other_mask = ((freqs >= 220.0) & (freqs <= 4200.0)).astype(np.float32)
    other_s = np.fft.irfft(spec_side * other_mask, n=n)
    other = np.stack([other_s + vox_mono * 0.2, -other_s + vox_mono * 0.2], axis=1)

    paths = {}
    for name, data in (("vocals", vocals), ("drums", drums), ("bass", bass), ("other", other)):
        p = out_dir / f"{name}.wav"
        _write_wav_float(p, data, sr)
        paths[name] = p
    return paths


def run_stem_separation(
    track_id: str,
    audio_path: Path,
    hf_token: Optional[str],
    demo_mode: bool,
    progress_cb,
) -> Dict[str, Any]:
    out_dir = STEMS_DIR / track_id
    out_dir.mkdir(parents=True, exist_ok=True)
    engine_used = "ss4-dsp-splitter"

    if not demo_mode:
        try:
            progress_cb(25, "Connecting to Demucs Cloud Space (nakas/demucs_playground)...")
            from gradio_client import Client, handle_file

            client = Client(DEMUCS_SPACE_URL, token=hf_token or None)
            progress_cb(55, "Separating Vocals, Drums, Bass & Other via Demucs...")
            res = client.predict(input=handle_file(str(audio_path)), api_name="/predict")
            if isinstance(res, (list, tuple)) and len(res) >= 4:
                # nakas/demucs_playground returns (vocals, bass, drums, other)
                mapping = [("vocals", res[0]), ("bass", res[1]), ("drums", res[2]), ("other", res[3])]
                saved = {}
                for name, val in mapping:
                    src = val.get("path") if isinstance(val, dict) else str(val)
                    if src and os.path.exists(src):
                        dst = out_dir / f"{name}.wav"
                        shutil.copyfile(src, str(dst))
                        saved[name] = dst.name
                if len(saved) == 4:
                    engine_used = "demucs-cloud"
                    return {"engine": engine_used, "stems": saved}
        except Exception:
            pass

    progress_cb(65, "Splitting 4 stems via SS4 DSP Stem Engine...")
    paths = _dsp_split_stems_fallback(audio_path, out_dir)
    return {
        "engine": engine_used,
        "stems": {k: v.name for k, v in paths.items()},
    }


def splice_audio_section(
    original_audio: Path,
    new_section_audio: Path,
    start_sec: float,
    end_sec: float,
    out_path: Path,
) -> float:
    """Replace [start_sec..end_sec] of original_audio with new_section_audio using 150ms crossfades."""
    orig, sr = _load_audio_array(original_audio, target_sr=22050)
    rep, _ = _load_audio_array(new_section_audio, target_sr=sr)

    total_len = len(orig)
    s_idx = max(0, min(total_len, int(start_sec * sr)))
    e_idx = max(s_idx + sr, min(total_len, int(end_sec * sr)))
    target_seg_len = e_idx - s_idx

    if len(rep) >= target_seg_len:
        rep_seg = rep[:target_seg_len]
    else:
        reps = int(np.ceil(target_seg_len / max(1, len(rep))))
        rep_seg = np.tile(rep, (reps, 1))[:target_seg_len]

    # Smooth 150ms crossfade at boundaries
    fade = min(int(0.15 * sr), target_seg_len // 4)
    if fade > 0:
        ramp_in = np.linspace(0.0, 1.0, fade, dtype=np.float32)[:, None]
        ramp_out = 1.0 - ramp_in
        if s_idx >= fade:
            rep_seg[:fade] = orig[s_idx : s_idx + fade] * ramp_out + rep_seg[:fade] * ramp_in
        if e_idx + fade <= total_len:
            rep_seg[-fade:] = rep_seg[-fade:] * ramp_out + orig[e_idx - fade : e_idx] * ramp_in

    merged = np.concatenate([orig[:s_idx], rep_seg, orig[e_idx:]], axis=0)
    _write_wav_float(out_path, merged, sr)
    return round(len(merged) / sr, 1)


def blend_remix_audio(
    ref_audio: Path,
    gen_audio: Path,
    out_path: Path,
    mix_ratio: float = 0.72,
) -> float:
    """Blend generated remix with reference beat/melody groove."""
    ref, sr = _load_audio_array(ref_audio, target_sr=22050)
    gen, _ = _load_audio_array(gen_audio, target_sr=sr)

    n = len(gen)
    if len(ref) < n:
        reps = int(np.ceil(n / max(1, len(ref))))
        ref = np.tile(ref, (reps, 1))
    ref_seg = ref[:n]

    alpha = max(0.2, min(0.95, float(mix_ratio)))
    blended = gen * alpha + ref_seg * (1.0 - alpha)
    peak = float(np.max(np.abs(blended))) or 1.0
    if peak > 0.98:
        blended = blended * (0.95 / peak)

    _write_wav_float(out_path, blended, sr)
    return round(len(blended) / sr, 1)
