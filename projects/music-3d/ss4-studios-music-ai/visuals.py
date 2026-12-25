import json
import math
import os
import shutil
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

BASE_DIR = Path(__file__).resolve().parent
VISUALS_DIR = BASE_DIR / "visuals"
VISUALS_FILE = VISUALS_DIR / "visuals.json"
VISUALS_DIR.mkdir(parents=True, exist_ok=True)

FLUX_URL = "https://black-forest-labs-flux-1-schnell.hf.space"
LTX_VIDEO_URL = "https://lightricks-ltx-video-distilled.hf.space"

WINDOWS_FONTS = {
    "Impact": "C:/Windows/Fonts/impact.ttf",
    "Arial": "C:/Windows/Fonts/arialbd.ttf",
    "Georgia": "C:/Windows/Fonts/georgiab.ttf",
    "Courier New": "C:/Windows/Fonts/courbd.ttf",
    "Segoe UI": "C:/Windows/Fonts/segoeuib.ttf",
}


def load_visuals() -> List[Dict[str, Any]]:
    if not VISUALS_FILE.exists():
        return []
    try:
        data = json.loads(VISUALS_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_visuals(items: List[Dict[str, Any]]) -> None:
    VISUALS_FILE.write_text(json.dumps(items, indent=2), encoding="utf-8")


def _hex_to_rgb(hex_color: str) -> Tuple[int, int, int]:
    h = (hex_color or "#ffffff").lstrip("#")
    if len(h) != 6:
        return (255, 255, 255)
    try:
        return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))
    except ValueError:
        return (255, 255, 255)


def _load_font(font_name: str, size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    path = WINDOWS_FONTS.get(font_name, WINDOWS_FONTS["Arial"])
    if os.path.exists(path):
        try:
            return ImageFont.truetype(path, size)
        except Exception:
            pass
    for fallback in WINDOWS_FONTS.values():
        if os.path.exists(fallback):
            try:
                return ImageFont.truetype(fallback, size)
            except Exception:
                pass
    return ImageFont.load_default()


def _parse_lyric_lines(lyrics: str, total_duration: float) -> List[Tuple[float, float, str]]:
    """Split lyrics into timed (start, end, line) segments."""
    raw_lines = []
    for line in (lyrics or "").splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("[") and s.endswith("]"):
            # Skip section headers like [verse], [chorus], [instrumental]
            continue
        raw_lines.append(s)

    if not raw_lines:
        return []

    dur = max(1.0, total_duration)
    step = dur / len(raw_lines)
    return [(i * step, (i + 1) * step, txt) for i, txt in enumerate(raw_lines)]


def _procedural_cover(width: int, height: int, prompt: str, accent_hex: str = "#8b5cf6") -> Image.Image:
    """High-contrast procedural studio artwork fallback if FLUX queue is busy."""
    img = Image.new("RGB", (width, height), (10, 11, 18))
    draw = ImageDraw.Draw(img)
    r, g, b = _hex_to_rgb(accent_hex)

    # Radial glow orbs
    for cx, cy, rad, col in [
        (int(width * 0.28), int(height * 0.30), int(min(width, height) * 0.42), (r, g, b)),
        (int(width * 0.74), int(height * 0.68), int(min(width, height) * 0.38), (236, 72, 153)),
    ]:
        orb = Image.new("RGB", (width, height), (0, 0, 0))
        odraw = ImageDraw.Draw(orb)
        odraw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), fill=col)
        orb = orb.filter(ImageFilter.GaussianBlur(radius=max(24, min(width, height) // 10)))
        img = Image.blend(img, orb, 0.45)

    # Subtle geometric rings
    draw = ImageDraw.Draw(img)
    cx, cy = width // 2, height // 2
    for mult in (0.18, 0.28, 0.38):
        rad = int(min(width, height) * mult)
        draw.ellipse((cx - rad, cy - rad, cx + rad, cy + rad), outline=(255, 255, 255, 60), width=2)

    return img


def _generate_flux_image(
    prompt: str,
    width: int,
    height: int,
    hf_token: Optional[str],
    out_path: Path,
    accent_hex: str = "#8b5cf6",
) -> Tuple[Path, str]:
    """Generate image via black-forest-labs/FLUX.1-schnell, falling back to procedural art."""
    try:
        from gradio_client import Client

        # FLUX.1-schnell prefers multiples of 16
        w = max(256, min(1280, (width // 16) * 16))
        h = max(256, min(1280, (height // 16) * 16))
        client = Client(FLUX_URL, token=hf_token or None)
        res = client.predict(
            prompt=prompt,
            seed=0,
            randomize_seed=True,
            width=w,
            height=h,
            num_inference_steps=4,
            api_name="/infer",
        )
        img_info = res[0] if isinstance(res, (list, tuple)) else res
        local_path = img_info.get("path") if isinstance(img_info, dict) else str(img_info)
        if local_path and os.path.exists(local_path):
            im = Image.open(local_path).convert("RGB").resize((width, height), Image.Resampling.LANCZOS)
            im.save(out_path, format="PNG")
            return out_path, "flux-1-schnell"
    except Exception:
        pass

    im = _procedural_cover(width, height, prompt, accent_hex)
    im.save(out_path, format="PNG")
    return out_path, "ss4-procedural-art"


def _generate_ltx_clip(
    prompt: str,
    width: int,
    height: int,
    clip_seconds: float,
    hf_token: Optional[str],
    out_path: Path,
) -> Tuple[Optional[Path], str]:
    """Generate 5-15s AI video clip via Lightricks/ltx-video-distilled."""
    try:
        from gradio_client import Client

        # LTX-Video uses multiples of 32
        w = max(256, min(768, (width // 32) * 32))
        h = max(256, min(768, (height // 32) * 32))
        dur = max(2.0, min(float(clip_seconds), 8.0))
        client = Client(LTX_VIDEO_URL, token=hf_token or None)
        res = client.predict(
            prompt=prompt,
            negative_prompt="worst quality, inconsistent motion, blurry, jittery, distorted",
            input_image_filepath=None,
            input_video_filepath=None,
            height_ui=h,
            width_ui=w,
            mode="text-to-video",
            duration_ui=dur,
            ui_frames_to_use=9,
            seed_ui=42,
            randomize_seed=True,
            ui_guidance_scale=1,
            improve_texture_flag=True,
            api_name="/text_to_video",
        )
        vid_info = res[0] if isinstance(res, (list, tuple)) else res
        local_path = vid_info.get("video") if isinstance(vid_info, dict) else str(vid_info)
        if local_path and os.path.exists(local_path):
            shutil.copyfile(local_path, str(out_path))
            return out_path, "ltx-video-distilled"
    except Exception:
        pass
    return None, "fallback"


def _compute_audio_energy(audio_clip, fps: int, duration: float) -> np.ndarray:
    """Compute normalized per-frame RMS energy [0..1] for beat-reactive visuals."""
    n_frames = max(1, int(math.ceil(duration * fps)))
    try:
        samples = audio_clip.to_soundarray(fps=22050)
        if samples.ndim > 1:
            mono = samples.mean(axis=1)
        else:
            mono = samples
        chunk = max(1, len(mono) // n_frames)
        energies = np.zeros(n_frames, dtype=np.float32)
        for i in range(n_frames):
            seg = mono[i * chunk : (i + 1) * chunk]
            if len(seg) > 0:
                energies[i] = float(np.sqrt(np.mean(seg * seg)))
        max_e = float(np.max(energies)) or 1.0
        return np.clip(energies / max_e, 0.0, 1.0)
    except Exception:
        return np.full(n_frames, 0.35, dtype=np.float32)


def _draw_lyric_overlay(
    frame_img: Image.Image,
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    color_rgb: Tuple[int, int, int],
    position: str,
    title_badge: str = "",
) -> np.ndarray:
    if not text and not title_badge:
        return np.array(frame_img)

    img = frame_img.convert("RGBA")
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    w, h = img.size

    if title_badge:
        small_font = _load_font("Segoe UI", max(16, w // 48))
        draw.text((28, 22), title_badge, font=small_font, fill=(255, 255, 255, 180))

    if text:
        bbox = draw.multiline_textbbox((0, 0), text, font=font, align="center")
        tw = bbox[2] - bbox[0]
        th = bbox[3] - bbox[1]
        tx = (w - tw) // 2
        if position == "top":
            ty = int(h * 0.14)
        elif position == "center":
            ty = (h - th) // 2
        else:
            ty = int(h * 0.78) - th // 2

        pad_x, pad_y = 26, 14
        draw.rounded_rectangle(
            (tx - pad_x, ty - pad_y, tx + tw + pad_x, ty + th + pad_y),
            radius=16,
            fill=(10, 11, 18, 175),
        )
        draw.multiline_text(
            (tx, ty),
            text,
            font=font,
            fill=(color_rgb[0], color_rgb[1], color_rgb[2], 255),
            align="center",
        )

    composed = Image.alpha_composite(img, overlay).convert("RGB")
    return np.array(composed)


def render_visual_project(
    visual_id: str,
    audio_path: Path,
    track_title: str,
    lyrics: str,
    mode: str,
    prompt: str,
    aspect_ratio: str,
    font_name: str,
    font_color: str,
    lyric_position: str,
    clip_duration: float,
    extend_timeline: bool,
    hf_token: Optional[str],
    demo_mode: bool,
    progress_cb,
) -> Dict[str, Any]:
    from moviepy import AudioFileClip, VideoClip, VideoFileClip, concatenate_videoclips

    # Determine resolution
    if mode == "cover_art":
        width, height = 720, 720
    elif aspect_ratio == "9:16":
        width, height = 720, 1280
    else:
        width, height = 1280, 720

    audio_clip = AudioFileClip(str(audio_path))
    song_dur = float(audio_clip.duration or 15.0)
    target_dur = song_dur if (mode != "ai_video" or extend_timeline) else min(song_dur, max(5.0, float(clip_duration)))
    fps = 20

    out_mp4 = VISUALS_DIR / f"{visual_id}.mp4"
    cover_png = VISUALS_DIR / f"{visual_id}_cover.png"

    engine_used = "ss4-procedural-art"
    color_rgb = _hex_to_rgb(font_color)
    font_size = max(28, width // 26)
    font = _load_font(font_name, font_size)

    try:
        progress_cb(20, "Generating base artwork via FLUX.1-schnell..." if not demo_mode else "Generating procedural studio artwork...")
        if demo_mode:
            im = _procedural_cover(width, height, prompt, font_color)
            im.save(cover_png, format="PNG")
        else:
            _, engine_used = _generate_flux_image(
                prompt=f"{prompt}, album cover art, cinematic lighting, high detail, no text",
                width=width,
                height=height,
                hf_token=hf_token,
                out_path=cover_png,
                accent_hex=font_color,
            )

        base_img = Image.open(cover_png).convert("RGB").resize((width, height), Image.Resampling.LANCZOS)
        timed_lyrics = _parse_lyric_lines(lyrics, target_dur) if mode in ("lyric_video", "ai_video") else []

        if mode == "ai_video" and not demo_mode:
            progress_cb(45, "Generating AI video clip via LTX-Video...")
            raw_clip_path = VISUALS_DIR / f"{visual_id}_raw.mp4"
            ltx_path, vid_engine = _generate_ltx_clip(
                prompt=prompt,
                width=width,
                height=height,
                clip_seconds=clip_duration,
                hf_token=hf_token,
                out_path=raw_clip_path,
            )
            if ltx_path and ltx_path.exists():
                engine_used = vid_engine
                progress_cb(70, "Extending timeline & syncing audio/lyrics...")
                vclip = VideoFileClip(str(ltx_path)).resized((width, height))
                if extend_timeline and vclip.duration < target_dur:
                    # Seamless boomerang loop to match song duration
                    from moviepy import vfx

                    rev = vclip.with_effects([vfx.TimeMirror()])
                    pair = concatenate_videoclips([vclip, rev])
                    reps = max(1, int(math.ceil(target_dur / max(0.5, pair.duration))))
                    extended = concatenate_videoclips([pair] * reps).subclipped(0, target_dur)
                else:
                    extended = vclip.subclipped(0, min(vclip.duration, target_dur))

                def _overlay_fn(get_frame, t):
                    arr = get_frame(t)
                    pil = Image.fromarray(arr)
                    line = next((txt for s, e, txt in timed_lyrics if s <= t < e), "")
                    return _draw_lyric_overlay(pil, line, font, color_rgb, lyric_position, f"SS4 STUDIOS · {track_title}")

                final_clip = extended.transform(_overlay_fn)
                final_clip = final_clip.with_audio(audio_clip.subclipped(0, final_clip.duration))
                final_clip.write_videofile(
                    str(out_mp4),
                    fps=fps,
                    codec="libx264",
                    audio_codec="aac",
                    ffmpeg_params=["-preset", "ultrafast", "-pix_fmt", "yuv420p"],
                    logger=None,
                )
                vclip.close()
                if raw_clip_path.exists():
                    raw_clip_path.unlink(missing_ok=True)
                return {
                    "id": visual_id,
                    "mode": mode,
                    "engine": engine_used,
                    "mp4": out_mp4.name,
                    "cover": cover_png.name,
                    "width": width,
                    "height": height,
                    "duration": round(target_dur, 1),
                }

        # Beat-reactive motion + synced lyric rendering (used for Cover Art, Lyric Video, and AI Video fallback)
        progress_cb(55, "Analyzing audio beats & rendering synced MP4...")
        energies = _compute_audio_energy(audio_clip, fps, target_dur)

        def make_frame(t: float) -> np.ndarray:
            idx = min(len(energies) - 1, max(0, int(t * fps)))
            pulse = float(energies[idx])

            # Subtle beat-reactive zoom (1.00 to 1.07)
            zoom = 1.0 + 0.06 * pulse + 0.02 * math.sin(t * 0.6)
            zw, zh = int(width * zoom), int(height * zoom)
            zoomed = base_img.resize((zw, zh), Image.Resampling.BILINEAR)
            left = (zw - width) // 2
            top = (zh - height) // 2
            cropped = zoomed.crop((left, top, left + width, top + height))

            line = next((txt for s, e, txt in timed_lyrics if s <= t < e), "")
            badge = f"SS4 STUDIOS · {track_title}" if mode != "cover_art" else ""
            return _draw_lyric_overlay(cropped, line, font, color_rgb, lyric_position, badge)

        video_clip = VideoClip(make_frame, duration=target_dur)
        final_clip = video_clip.with_audio(audio_clip.subclipped(0, target_dur))
        progress_cb(80, "Encoding MP4 via FFmpeg...")
        final_clip.write_videofile(
            str(out_mp4),
            fps=fps,
            codec="libx264",
            audio_codec="aac",
            ffmpeg_params=["-preset", "ultrafast", "-pix_fmt", "yuv420p"],
            logger=None,
        )
        return {
            "id": visual_id,
            "mode": mode,
            "engine": engine_used,
            "mp4": out_mp4.name,
            "cover": cover_png.name,
            "width": width,
            "height": height,
            "duration": round(target_dur, 1),
        }
    finally:
        audio_clip.close()
