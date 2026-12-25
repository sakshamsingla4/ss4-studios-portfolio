"""
Module 2: MediaForge Multimedia Converter & Processor
SS4 Studios OmniTool Sovereign Suite
Architect: Saksham Singla
Brand: SS4 Studios

Local media processing powerhouse:
- Heavy video compression with custom CRF, resolution scaling, and bitrate
- Audio conversion and extraction across MP3, WAV, AAC, OGG, FLAC, M4A
- High-frame-rate animated GIF generation from videos and image series
- Batch image processing: format conversion, smart resizing, EXIF privacy stripping, and filters
Uses bundled offline FFmpeg binary and Pillow.
"""

import os
import shutil
import subprocess
import glob
from typing import List, Dict, Any, Optional
from PIL import Image, ImageOps

try:
    import imageio_ffmpeg
    BUNDLED_FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:
    BUNDLED_FFMPEG = None

class MediaForgeProcessor:
    """Core multimedia transcoding and image optimization engine."""

    @staticmethod
    def get_ffmpeg_path() -> str:
        """Resolve the active FFmpeg binary (bundled imageio_ffmpeg or system PATH)."""
        if BUNDLED_FFMPEG and os.path.isfile(BUNDLED_FFMPEG):
            return BUNDLED_FFMPEG
        sys_ffmpeg = shutil.which("ffmpeg")
        if sys_ffmpeg:
            return sys_ffmpeg
        raise RuntimeError("FFmpeg binary not detected on this system.")

    _cached_acceleration: Optional[Dict[str, Any]] = None

    @classmethod
    def detect_hardware_acceleration(cls) -> Dict[str, Any]:
        """Detect available hardware video encoders (NVENC, QSV, AMF, MF)."""
        if cls._cached_acceleration is not None:
            return cls._cached_acceleration

        try:
            ffmpeg = cls.get_ffmpeg_path()
        except Exception:
            return {"has_gpu": False, "primary": "CPU Only", "encoders": {}, "cpu_threads": os.cpu_count() or 4}

        encoders = {"nvenc": False, "qsv": False, "amf": False, "mf": False}
        candidates = [
            ("nvenc", "h264_nvenc"),
            ("qsv", "h264_qsv"),
            ("amf", "h264_amf"),
            ("mf", "h264_mf")
        ]

        for key, enc_name in candidates:
            try:
                cmd = [ffmpeg, "-y", "-f", "lavfi", "-i", "nullsrc=s=64x64:d=0.1", "-vcodec", enc_name, "-f", "null", "-"]
                res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=3)
                if res.returncode == 0:
                    encoders[key] = True
            except Exception:
                pass

        primary = "CPU Multi-Core"
        if encoders["nvenc"]:
            primary = "NVIDIA NVENC (GPU Hardware Accelerated)"
        elif encoders["qsv"]:
            primary = "Intel QuickSync (QSV Hardware Accelerated)"
        elif encoders["amf"]:
            primary = "AMD AMF (GPU Hardware Accelerated)"
        elif encoders["mf"]:
            primary = "Windows Media Foundation (GPU/Hardware)"

        cls._cached_acceleration = {
            "has_gpu": any(encoders.values()),
            "primary": primary,
            "encoders": encoders,
            "cpu_threads": os.cpu_count() or 4
        }
        return cls._cached_acceleration

    @classmethod
    def compress_video(
        cls,
        input_path: str,
        output_path: str,
        crf: int = 28,
        preset: str = "veryfast",
        scale: Optional[str] = None, # e.g. "1280:-2" or "720:-2"
        audio_bitrate: str = "128k",
        speed_mode: str = "auto" # "auto", "gpu", "ultrafast", "veryfast", "fast", "medium"
    ) -> Dict[str, Any]:
        """
        Compress video using hardware acceleration or high-speed multi-threaded H.264.
        """
        if not os.path.isfile(input_path):
            raise FileNotFoundError(f"Video file not found: {input_path}")
            
        ffmpeg = cls.get_ffmpeg_path()
        original_size = os.path.getsize(input_path)
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        accel = cls.detect_hardware_acceleration()
        used_encoder = "libx264"
        cmd = None

        # 1. Attempt Hardware Acceleration if requested or auto-detected
        if speed_mode in ("auto", "gpu") and accel.get("has_gpu"):
            encs = accel.get("encoders", {})
            if encs.get("nvenc"):
                used_encoder = "NVIDIA NVENC"
                cmd = [
                    ffmpeg, "-y", "-i", input_path,
                    "-vcodec", "h264_nvenc",
                    "-preset", "p4",
                    "-cq", str(crf)
                ]
            elif encs.get("qsv"):
                used_encoder = "Intel QuickSync (QSV)"
                cmd = [
                    ffmpeg, "-y", "-i", input_path,
                    "-vcodec", "h264_qsv",
                    "-preset", "veryfast",
                    "-global_quality", str(crf)
                ]
            elif encs.get("amf"):
                used_encoder = "AMD AMF"
                cmd = [
                    ffmpeg, "-y", "-i", input_path,
                    "-vcodec", "h264_amf",
                    "-quality", "speed"
                ]
            elif encs.get("mf"):
                used_encoder = "Windows Media Foundation"
                cmd = [
                    ffmpeg, "-y", "-i", input_path,
                    "-vcodec", "h264_mf"
                ]

        # 2. Software Fallback / Multi-Core CPU encoding
        if cmd is None:
            actual_preset = preset
            if speed_mode in ("ultrafast", "superfast", "veryfast", "faster", "fast", "medium"):
                actual_preset = speed_mode
            elif actual_preset not in ("ultrafast", "superfast", "veryfast", "faster", "fast", "medium"):
                actual_preset = "veryfast"

            used_encoder = f"CPU libx264 ({actual_preset})"
            cmd = [
                ffmpeg, "-y", "-i", input_path,
                "-vcodec", "libx264",
                "-crf", str(crf),
                "-preset", actual_preset,
                "-threads", "0",
                "-pix_fmt", "yuv420p"
            ]

        if scale and scale.lower() != "original":
            cmd.extend(["-vf", f"scale={scale}"])
            
        cmd.extend(["-acodec", "aac", "-b:a", audio_bitrate, output_path])

        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        
        # If hardware encoder failed on this particular video file, fallback to CPU veryfast
        if proc.returncode != 0 and "CPU libx264" not in used_encoder:
            actual_preset = "veryfast"
            used_encoder = f"CPU libx264 (Fallback: {actual_preset})"
            fallback_cmd = [
                ffmpeg, "-y", "-i", input_path,
                "-vcodec", "libx264",
                "-crf", str(crf),
                "-preset", actual_preset,
                "-threads", "0",
                "-pix_fmt", "yuv420p"
            ]
            if scale and scale.lower() != "original":
                fallback_cmd.extend(["-vf", f"scale={scale}"])
            fallback_cmd.extend(["-acodec", "aac", "-b:a", audio_bitrate, output_path])
            proc = subprocess.run(fallback_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)

        if proc.returncode != 0:
            raise RuntimeError(f"FFmpeg compression failed: {proc.stderr[-400:]}")

        new_size = os.path.getsize(output_path)
        reduction_pct = round(((original_size - new_size) / original_size) * 100, 2) if original_size > 0 else 0

        return {
            "success": True,
            "output_path": output_path,
            "original_size_mb": round(original_size / (1024 * 1024), 2),
            "new_size_mb": round(new_size / (1024 * 1024), 2),
            "reduction_percent": max(0.0, reduction_pct),
            "encoder_used": used_encoder
        }

    @classmethod
    def convert_audio(
        cls,
        input_path: str,
        output_path: str,
        target_format: str = "mp3",
        bitrate: str = "192k"
    ) -> Dict[str, Any]:
        """
        Extract or convert audio to MP3, WAV, AAC, OGG, FLAC.
        """
        if not os.path.isfile(input_path):
            raise FileNotFoundError(f"Input file not found: {input_path}")

        ffmpeg = cls.get_ffmpeg_path()
        fmt = target_format.lower().strip('.')
        
        cmd = [ffmpeg, "-y", "-i", input_path, "-vn"]
        
        if fmt == "mp3":
            cmd.extend(["-acodec", "libmp3lame", "-b:a", bitrate])
        elif fmt == "wav":
            cmd.extend(["-acodec", "pcm_s16le"])
        elif fmt == "aac" or fmt == "m4a":
            cmd.extend(["-acodec", "aac", "-b:a", bitrate])
        elif fmt == "ogg":
            cmd.extend(["-acodec", "libvorbis", "-b:a", bitrate])
        elif fmt == "flac":
            cmd.extend(["-acodec", "flac"])
        else:
            cmd.extend(["-b:a", bitrate])

        cmd.append(output_path)
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"Audio conversion failed: {proc.stderr[-400:]}")

        return {
            "success": True,
            "output_path": output_path,
            "output_size_mb": round(os.path.getsize(output_path) / (1024 * 1024), 2),
            "format": fmt
        }

    @classmethod
    def generate_gif(
        cls,
        input_path: str,
        output_path: str,
        fps: int = 15,
        scale_width: int = 480,
        start_time: Optional[str] = None, # e.g. "00:00:02"
        duration: Optional[str] = None     # e.g. "5"
    ) -> Dict[str, Any]:
        """
        Generate high quality animated GIF with optimized 256-color palette.
        """
        if not os.path.isfile(input_path):
            raise FileNotFoundError(f"Video file not found: {input_path}")

        ffmpeg = cls.get_ffmpeg_path()
        
        filter_str = f"fps={fps},scale={scale_width}:-1:flags=lanczos,split[s0][s1];[s0]palettegen[p];[s1][p]paletteuse"
        cmd = [ffmpeg, "-y"]
        
        if start_time:
            cmd.extend(["-ss", start_time])
        if duration:
            cmd.extend(["-t", str(duration)])
            
        cmd.extend(["-i", input_path, "-vf", filter_str, output_path])
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

        proc = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        if proc.returncode != 0:
            raise RuntimeError(f"GIF generation failed: {proc.stderr[-400:]}")

        return {
            "success": True,
            "output_path": output_path,
            "output_size_mb": round(os.path.getsize(output_path) / (1024 * 1024), 2)
        }

    @staticmethod
    def batch_process_images(
        file_paths: List[str],
        output_dir: str,
        target_format: str = "PNG",
        resize_mode: str = "none", # "none", "percent", "fixed"
        resize_value: int = 100,    # percent or width
        height_value: Optional[int] = None,
        grayscale: bool = False,
        rotate_deg: int = 0,
        strip_exif: bool = True,
        quality: int = 85
    ) -> Dict[str, Any]:
        """
        Batch convert, resize, filter, and strip metadata from images.
        """
        if not file_paths:
            raise ValueError("No images selected for batch processing.")

        os.makedirs(output_dir, exist_ok=True)
        fmt = target_format.upper().replace(".", "")
        if fmt == "JPG":
            fmt = "JPEG"

        processed_files = []

        for p in file_paths:
            if not os.path.isfile(p):
                continue
            try:
                with Image.open(p) as img:
                    # Strip EXIF metadata by loading raw data
                    if strip_exif:
                        data = list(img.getdata())
                        clean_img = Image.new(img.mode, img.size)
                        clean_img.putdata(data)
                        img = clean_img

                    # Grayscale
                    if grayscale:
                        img = ImageOps.grayscale(img)

                    # Rotation
                    if rotate_deg in (90, 180, 270):
                        img = img.rotate(-rotate_deg, expand=True)

                    # Resizing
                    w, h = img.size
                    if resize_mode == "percent" and resize_value > 0 and resize_value != 100:
                        nw = max(1, int(w * (resize_value / 100.0)))
                        nh = max(1, int(h * (resize_value / 100.0)))
                        img = img.resize((nw, nh), Image.Resampling.LANCZOS)
                    elif resize_mode == "fixed" and resize_value > 0:
                        nw = resize_value
                        if height_value and height_value > 0:
                            nh = height_value
                        else:
                            # Keep aspect ratio
                            nh = max(1, int(h * (nw / w)))
                        img = img.resize((nw, nh), Image.Resampling.LANCZOS)

                    base_name = os.path.splitext(os.path.basename(p))[0]
                    ext = fmt.lower()
                    if ext == "jpeg":
                        ext = "jpg"
                    out_filename = f"{base_name}_processed.{ext}"
                    out_path = os.path.join(output_dir, out_filename)

                    save_kwargs = {}
                    if fmt in ("JPEG", "WEBP"):
                        save_kwargs["quality"] = quality
                        if img.mode in ("RGBA", "P"):
                            img = img.convert("RGB")
                    elif fmt == "PNG":
                        save_kwargs["optimize"] = True

                    img.save(out_path, format=fmt, **save_kwargs)
                    processed_files.append({
                        "file_name": out_filename,
                        "path": out_path,
                        "size_kb": round(os.path.getsize(out_path) / 1024, 2),
                        "dimensions": f"{img.width}x{img.height}"
                    })
            except Exception as e:
                print(f"Error processing image {p}: {e}")

        return {
            "success": True,
            "processed_count": len(processed_files),
            "files": processed_files,
            "output_dir": output_dir
        }
