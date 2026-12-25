/**
 * Module 2: MediaForge Multimedia Processor Controller
 * SS4 Studios OmniTool Sovereign Suite
 */

window.MediaForgeUI = {
  batchImages: [],

  init() {
    this.checkFFmpeg();
  },

  async checkFFmpeg() {
    if (!window.eel) return;
    try {
      const status = await eel.mf_get_ffmpeg_status()();
      const badge = document.getElementById('mf-vid-accel-badge');
      if (badge && status && status.acceleration) {
        const accel = status.acceleration;
        badge.innerHTML = `Hardware: <strong>${accel.primary}</strong> &bull; ${accel.cpu_threads} CPU cores`;
      }
      if (!status.is_available) {
        console.warn("FFmpeg binary not detected:", status.error);
      }
    } catch (e) {}
  },

  // --- VIDEO COMPRESSION ---
  async browseVideoSource() {
    const files = await eel.browse_files("Select Video File", [["Video Files", "*.mp4;*.mkv;*.webm;*.avi;*.mov"]], false)();
    if (files && files[0]) document.getElementById('mf-vid-source').value = files[0];
  },
  async browseVideoOutput() {
    const path = await eel.browse_save_file("Save Compressed Video", "compressed_video.mp4", [["MP4 Video", "*.mp4"]])();
    if (path) document.getElementById('mf-vid-output').value = path;
  },
  async runVideoCompress() {
    const src = document.getElementById('mf-vid-source').value;
    const out = document.getElementById('mf-vid-output').value;
    const crf = parseInt(document.getElementById('mf-vid-crf').value);
    const scale = document.getElementById('mf-vid-scale').value;
    const audio = document.getElementById('mf-vid-audio').value;
    const speedMode = document.getElementById('mf-vid-speed') ? document.getElementById('mf-vid-speed').value : 'auto';
    const resBox = document.getElementById('mf-vid-result');

    if (!src || !out) {
      alert("Please select source and destination paths.");
      return;
    }
    resBox.className = "result-box";
    resBox.classList.remove('hidden');
    resBox.innerText = `Compressing video (${speedMode === 'auto' ? 'Auto GPU / Turbo' : speedMode})...`;

    try {
      const res = await eel.mf_compress_video(src, out, crf, "veryfast", scale, audio, speedMode)();
      if (res.success) {
        resBox.className = "result-box success";
        resBox.innerHTML = `&check; Video Compression Complete!<br>Engine Used: <strong>${res.encoder_used || 'Turbo Engine'}</strong><br>Original: <strong>${res.original_size_mb} MB</strong> &rarr; Compressed: <strong>${res.new_size_mb} MB</strong> (Saved <strong>${res.reduction_percent}%</strong>)<br>Saved: <code>${res.output_path}</code>`;
        App.showToast("Video Compressed");
      } else {
        resBox.className = "result-box error";
        resBox.innerText = `Error: ${res.error}`;
      }
    } catch (e) {
      resBox.className = "result-box error";
      resBox.innerText = `Transcoding error: ${e}`;
    }
  },

  // --- AUDIO CONVERTER ---
  async browseAudioSource() {
    const files = await eel.browse_files("Select Audio or Video File", [["Media Files", "*.mp3;*.wav;*.aac;*.ogg;*.flac;*.mp4;*.m4a;*.mkv"]], false)();
    if (files && files[0]) document.getElementById('mf-aud-source').value = files[0];
  },
  async browseAudioOutput() {
    const fmt = document.getElementById('mf-aud-format').value;
    const path = await eel.browse_save_file("Save Converted Audio", `converted_audio.${fmt}`, [[`${fmt.toUpperCase()} Audio`, `*.${fmt}`]])();
    if (path) document.getElementById('mf-aud-output').value = path;
  },
  async runAudioConvert() {
    const src = document.getElementById('mf-aud-source').value;
    const out = document.getElementById('mf-aud-output').value;
    const fmt = document.getElementById('mf-aud-format').value;
    const bitrate = document.getElementById('mf-aud-bitrate').value;
    const resBox = document.getElementById('mf-aud-result');

    if (!src || !out) {
      alert("Please specify input file and output destination.");
      return;
    }
    resBox.className = "result-box";
    resBox.classList.remove('hidden');
    resBox.innerText = "Transcoding audio...";

    try {
      const res = await eel.mf_convert_audio(src, out, fmt, bitrate)();
      if (res.success) {
        resBox.className = "result-box success";
        resBox.innerHTML = `&check; Audio successfully encoded to <strong>${res.format.toUpperCase()}</strong> (${res.output_size_mb} MB).<br>Saved: <code>${res.output_path}</code>`;
        App.showToast("Audio Conversion Complete");
      } else {
        resBox.className = "result-box error";
        resBox.innerText = `Error: ${res.error}`;
      }
    } catch (e) {
      resBox.className = "result-box error";
      resBox.innerText = `Error: ${e}`;
    }
  },

  // --- GIF STUDIO ---
  async browseGifSource() {
    const files = await eel.browse_files("Select Video for GIF", [["Video Files", "*.mp4;*.mkv;*.webm;*.mov;*.avi"]], false)();
    if (files && files[0]) document.getElementById('mf-gif-source').value = files[0];
  },
  async browseGifOutput() {
    const path = await eel.browse_save_file("Save Animated GIF", "animation.gif", [["GIF Image", "*.gif"]])();
    if (path) document.getElementById('mf-gif-output').value = path;
  },
  async runGifGenerate() {
    const src = document.getElementById('mf-gif-source').value;
    const out = document.getElementById('mf-gif-output').value;
    const start = document.getElementById('mf-gif-start').value.trim() || null;
    const duration = document.getElementById('mf-gif-duration').value.trim() || null;
    const fps = parseInt(document.getElementById('mf-gif-fps').value);
    const width = parseInt(document.getElementById('mf-gif-width').value);
    const resBox = document.getElementById('mf-gif-result');

    if (!src || !out) {
      alert("Please specify video input and destination GIF.");
      return;
    }
    resBox.className = "result-box";
    resBox.classList.remove('hidden');
    resBox.innerText = "Generating high-frame-rate animated GIF with 256-color palette...";

    try {
      const res = await eel.mf_generate_gif(src, out, fps, width, start, duration)();
      if (res.success) {
        resBox.className = "result-box success";
        resBox.innerHTML = `&check; Animated GIF created successfully (${res.output_size_mb} MB).<br>Saved: <code>${res.output_path}</code>`;
        App.showToast("GIF Generated");
      } else {
        resBox.className = "result-box error";
        resBox.innerText = `Error: ${res.error}`;
      }
    } catch (e) {
      resBox.className = "result-box error";
      resBox.innerText = `Error: ${e}`;
    }
  },

  // --- BATCH IMAGES ---
  async selectBatchImages() {
    const files = await eel.browse_files("Select Images to Process", [["Image Files", "*.png;*.jpg;*.jpeg;*.webp;*.bmp;*.tiff"]], true)();
    if (files && files.length > 0) {
      this.batchImages = [...this.batchImages, ...files];
      this.renderBatchImages();
    }
  },
  clearBatchImages() {
    this.batchImages = [];
    this.renderBatchImages();
  },
  renderBatchImages() {
    const listEl = document.getElementById('mf-img-file-list');
    if (!listEl) return;
    listEl.innerHTML = '';
    if (this.batchImages.length === 0) {
      listEl.innerHTML = '<li class="empty-msg">No images selected. Click "Choose Images..." to start.</li>';
      return;
    }
    this.batchImages.forEach((f, idx) => {
      const li = document.createElement('li');
      li.innerHTML = `<span><strong>#${idx + 1}</strong> ${f}</span> <button class="btn btn-xs btn-ghost" onclick="MediaForgeUI.removeBatchImage(${idx})">&times;</button>`;
      listEl.appendChild(li);
    });
  },
  removeBatchImage(idx) {
    this.batchImages.splice(idx, 1);
    this.renderBatchImages();
  },
  async browseImageOutputDir() {
    const dir = await eel.browse_folder("Select Destination Directory for Processed Images")();
    if (dir) document.getElementById('mf-img-output-dir').value = dir;
  },
  async runBatchImages() {
    const outDir = document.getElementById('mf-img-output-dir').value;
    const fmt = document.getElementById('mf-img-format').value;
    const resizeMode = document.getElementById('mf-img-resize-mode').value;
    const resizeVal = parseInt(document.getElementById('mf-img-resize-val').value) || 100;
    const rotate = parseInt(document.getElementById('mf-img-rotate').value);
    const stripExif = document.getElementById('mf-img-strip-exif').checked;
    const grayscale = document.getElementById('mf-img-grayscale').checked;
    const resBox = document.getElementById('mf-img-result');

    if (this.batchImages.length === 0 || !outDir) {
      alert("Please select images and choose an output directory.");
      return;
    }
    resBox.className = "result-box";
    resBox.classList.remove('hidden');
    resBox.innerText = `Processing ${this.batchImages.length} images offline...`;

    try {
      const res = await eel.mf_batch_process_images(
        this.batchImages,
        outDir,
        fmt,
        resizeMode,
        resizeVal,
        null,
        grayscale,
        rotate,
        stripExif,
        85
      )();
      if (res.success) {
        resBox.className = "result-box success";
        resBox.innerHTML = `&check; Processed <strong>${res.processed_count}</strong> images.<br>Saved to folder: <code>${res.output_dir}</code>`;
        App.showToast("Batch Images Processed");
      } else {
        resBox.className = "result-box error";
        resBox.innerText = `Error: ${res.error}`;
      }
    } catch (e) {
      resBox.className = "result-box error";
      resBox.innerText = `Error: ${e}`;
    }
  }
};
