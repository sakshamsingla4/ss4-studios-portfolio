const state = {
  mode: "simple",
  visualMode: "cover_art",
  tracks: [],
  personas: [],
  activeTrackId: null,
  editingTrackId: null,
  waveformPeaks: [],
  pollTimer: null,
  visualPollTimer: null,
};

const el = {
  tabSimple: document.getElementById("tabSimple"),
  tabCustom: document.getElementById("tabCustom"),
  tabRemix: document.getElementById("tabRemix"),
  paneSimple: document.getElementById("paneSimple"),
  paneCustom: document.getElementById("paneCustom"),
  paneRemix: document.getElementById("paneRemix"),
  remixFile: document.getElementById("remixFile"),
  remixPrompt: document.getElementById("remixPrompt"),
  remixStrength: document.getElementById("remixStrength"),
  remixStrengthVal: document.getElementById("remixStrengthVal"),
  remixBpm: document.getElementById("remixBpm"),
  remixBpmVal: document.getElementById("remixBpmVal"),
  remixLyrics: document.getElementById("remixLyrics"),
  personaSelect: document.getElementById("personaSelect"),
  deletePersonaBtn: document.getElementById("deletePersonaBtn"),
  editLyricsModal: document.getElementById("editLyricsModal"),
  closeEditModal: document.getElementById("closeEditModal"),
  editModalTrackName: document.getElementById("editModalTrackName"),
  editStartSec: document.getElementById("editStartSec"),
  editEndSec: document.getElementById("editEndSec"),
  editLyricsText: document.getElementById("editLyricsText"),
  submitEditLyricsBtn: document.getElementById("submitEditLyricsBtn"),
  simpleDesc: document.getElementById("simpleDesc"),
  customTitle: document.getElementById("customTitle"),
  customTags: document.getElementById("customTags"),
  bpmSlider: document.getElementById("bpmSlider"),
  bpmValue: document.getElementById("bpmValue"),
  durationSlider: document.getElementById("durationSlider"),
  durationValue: document.getElementById("durationValue"),
  customLyrics: document.getElementById("customLyrics"),
  lyricsGroup: document.getElementById("lyricsGroup"),
  instrumentalToggle: document.getElementById("instrumentalToggle"),
  demoModeToggle: document.getElementById("demoModeToggle"),
  hfTokenInput: document.getElementById("hfTokenInput"),
  generateBtn: document.getElementById("generateBtn"),
  statusCard: document.getElementById("statusCard"),
  statusStage: document.getElementById("statusStage"),
  statusElapsed: document.getElementById("statusElapsed"),
  statusProgress: document.getElementById("statusProgress"),
  trackList: document.getElementById("trackList"),
  trackCount: document.getElementById("trackCount"),
  audioEl: document.getElementById("audioEl"),
  playPauseBtn: document.getElementById("playPauseBtn"),
  skipBackBtn: document.getElementById("skipBackBtn"),
  skipFwdBtn: document.getElementById("skipFwdBtn"),
  currentTime: document.getElementById("currentTime"),
  totalTime: document.getElementById("totalTime"),
  waveformCanvas: document.getElementById("waveformCanvas"),
  waveformWrap: document.getElementById("waveformWrap"),
  volumeSlider: document.getElementById("volumeSlider"),
  playerTitle: document.getElementById("playerTitle"),
  playerSub: document.getElementById("playerSub"),
  downloadWavBtn: document.getElementById("downloadWavBtn"),
  downloadMp3Btn: document.getElementById("downloadMp3Btn"),
  navMusic: document.getElementById("navMusic"),
  navVisuals: document.getElementById("navVisuals"),
  musicStudioView: document.getElementById("musicStudioView"),
  visualsStudioView: document.getElementById("visualsStudioView"),
  visualTrackSelect: document.getElementById("visualTrackSelect"),
  vTabCover: document.getElementById("vTabCover"),
  vTabLyric: document.getElementById("vTabLyric"),
  vTabVideo: document.getElementById("vTabVideo"),
  visualPrompt: document.getElementById("visualPrompt"),
  aspectRow: document.getElementById("aspectRow"),
  visualAspect: document.getElementById("visualAspect"),
  clipDurGroup: document.getElementById("clipDurGroup"),
  clipDurSlider: document.getElementById("clipDurSlider"),
  clipDurValue: document.getElementById("clipDurValue"),
  lyricStyleRow: document.getElementById("lyricStyleRow"),
  visualFont: document.getElementById("visualFont"),
  visualPos: document.getElementById("visualPos"),
  visualColor: document.getElementById("visualColor"),
  visualLyricsGroup: document.getElementById("visualLyricsGroup"),
  visualLyrics: document.getElementById("visualLyrics"),
  extendTimelineRow: document.getElementById("extendTimelineRow"),
  extendTimelineToggle: document.getElementById("extendTimelineToggle"),
  generateVisualBtn: document.getElementById("generateVisualBtn"),
  visualStatusCard: document.getElementById("visualStatusCard"),
  visualStatusStage: document.getElementById("visualStatusStage"),
  visualStatusElapsed: document.getElementById("visualStatusElapsed"),
  visualStatusProgress: document.getElementById("visualStatusProgress"),
  videoPreviewCard: document.getElementById("videoPreviewCard"),
  previewTitle: document.getElementById("previewTitle"),
  downloadVisualBtn: document.getElementById("downloadVisualBtn"),
  visualVideoEl: document.getElementById("visualVideoEl"),
};

function fmtTime(sec) {
  if (!Number.isFinite(sec) || sec < 0) return "0:00";
  const m = Math.floor(sec / 60);
  const s = Math.floor(sec % 60);
  return `${m}:${s.toString().padStart(2, "0")}`;
}

function setMode(mode) {
  state.mode = mode;
  el.tabSimple.classList.toggle("active", mode === "simple");
  el.tabCustom.classList.toggle("active", mode === "custom");
  el.tabRemix.classList.toggle("active", mode === "remix");
  el.paneSimple.classList.toggle("active", mode === "simple");
  el.paneCustom.classList.toggle("active", mode === "custom");
  el.paneRemix.classList.toggle("active", mode === "remix");
  el.generateBtn.querySelector("span:last-child").textContent =
    mode === "remix" ? "Remix Uploaded Audio" : "Generate Track";
}

el.tabSimple.addEventListener("click", () => setMode("simple"));
el.tabCustom.addEventListener("click", () => setMode("custom"));
el.tabRemix.addEventListener("click", () => setMode("remix"));

el.remixStrength.addEventListener("input", () => {
  el.remixStrengthVal.textContent = `${el.remixStrength.value}%`;
});
el.remixBpm.addEventListener("input", () => {
  el.remixBpmVal.textContent = `${el.remixBpm.value} BPM`;
});

document.querySelectorAll(".chip").forEach((btn) => {
  btn.addEventListener("click", () => {
    el.simpleDesc.value = btn.dataset.prompt;
    el.simpleDesc.focus();
  });
});

document.querySelectorAll(".tag-insert").forEach((btn) => {
  btn.addEventListener("click", () => {
    const tag = btn.dataset.tag;
    const ta = el.customLyrics;
    const pos = ta.selectionStart ?? ta.value.length;
    const prefix = pos > 0 && ta.value[pos - 1] !== "\n" ? "\n\n" : "";
    const insertion = `${prefix}${tag}\n`;
    ta.value = ta.value.slice(0, pos) + insertion + ta.value.slice(pos);
    ta.focus();
    ta.selectionStart = ta.selectionEnd = pos + insertion.length;
  });
});

el.bpmSlider.addEventListener("input", () => {
  el.bpmValue.textContent = `${el.bpmSlider.value} BPM`;
});

el.durationSlider.addEventListener("input", () => {
  el.durationValue.textContent = `${el.durationSlider.value}s`;
});

el.instrumentalToggle.addEventListener("change", () => {
  el.lyricsGroup.style.opacity = el.instrumentalToggle.checked ? "0.45" : "1";
});

function generateWaveformPeaks(seedStr, bars = 72) {
  let seed = 0;
  for (let i = 0; i < seedStr.length; i++) {
    seed = (seed * 31 + seedStr.charCodeAt(i)) >>> 0;
  }
  const peaks = [];
  for (let i = 0; i < bars; i++) {
    seed = (seed * 1664525 + 1013904223) >>> 0;
    const val = 0.22 + ((seed % 780) / 1000);
    peaks.push(val);
  }
  return peaks;
}

function drawWaveform(progress = 0) {
  const canvas = el.waveformCanvas;
  const ctx = canvas.getContext("2d");
  const w = canvas.width;
  const h = canvas.height;
  ctx.clearRect(0, 0, w, h);

  const peaks = state.waveformPeaks.length ? state.waveformPeaks : Array(72).fill(0.25);
  const barW = w / peaks.length;
  const gap = 2;

  peaks.forEach((p, idx) => {
    const barH = Math.max(4, p * (h - 6));
    const x = idx * barW;
    const y = (h - barH) / 2;
    const ratio = idx / peaks.length;
    ctx.fillStyle = ratio <= progress ? "#a78bfa" : "#2f354a";
    ctx.fillRect(x, y, Math.max(2, barW - gap), barH);
  });
}

async function loadTracks() {
  try {
    const res = await fetch("/api/tracks");
    const data = await res.json();
    state.tracks = data.tracks || [];
    renderTracks();
  } catch (err) {
    console.error("Failed to load tracks", err);
  }
}

function renderTracks() {
  el.trackCount.textContent = `${state.tracks.length} track${state.tracks.length === 1 ? "" : "s"}`;
  if (!state.tracks.length) {
    el.trackList.innerHTML = `
      <div class="empty-state">
        <p>No tracks yet.</p>
        <p class="muted">Describe a song or switch to Custom Mode to create your first track.</p>
      </div>`;
    return;
  }

  el.trackList.innerHTML = "";
  state.tracks.forEach((t) => {
    const wrap = document.createElement("div");
    wrap.className = "track-card-wrap";

    const item = document.createElement("div");
    item.className = `track-item ${t.id === state.activeTrackId ? "active" : ""}`;
    const isDemo = !t.engine.startsWith("ace-step");
    item.innerHTML = `
      <div class="track-info">
        <div class="track-title">${escapeHtml(t.title)}</div>
        <div class="track-meta">
          <span class="badge ${isDemo ? "demo" : ""}">${isDemo ? "Demo Synth" : "Cloud AI"}</span>
          ${t.bpm} BPM · ${Math.round(t.duration)}s · ${escapeHtml(t.tags)}
        </div>
        <div class="track-actions-row">
          <button class="mini-btn vis" data-vis="${t.id}" title="Open in Visuals Studio">✦ Visual</button>
          <button class="mini-btn" data-stems="${t.id}" title="Split into 4 stems">🎛 Split Stems</button>
          <button class="mini-btn" data-edit="${t.id}" title="Edit Lyrics section">✏ Edit Lyrics</button>
          <button class="mini-btn" data-persona="${t.id}" title="Save vocal/style Persona">👤 Save Persona</button>
          <a class="mini-btn" href="/api/tracks/${t.id}/download?fmt=wav" download title="Download WAV">↓ WAV</a>
          <button class="mini-btn del" data-del="${t.id}" title="Delete track">✕</button>
        </div>
      </div>
    `;

    item.addEventListener("click", (e) => {
      if (e.target.closest("a") || e.target.closest("button")) return;
      playTrack(t);
    });

    item.querySelector("[data-vis]").addEventListener("click", () => openInVisuals(t));
    item.querySelector("[data-stems]").addEventListener("click", () => triggerSplitStems(t));
    item.querySelector("[data-edit]").addEventListener("click", () => openEditLyricsModal(t));
    item.querySelector("[data-persona]").addEventListener("click", () => saveTrackAsPersona(t));

    const delBtn = item.querySelector("[data-del]");
    delBtn.addEventListener("click", async () => {
      await fetch(`/api/tracks/${t.id}`, { method: "DELETE" });
      if (state.activeTrackId === t.id) {
        el.audioEl.pause();
        state.activeTrackId = null;
      }
      await loadTracks();
    });

    wrap.appendChild(item);

    if (t.stems && t.stems.stems) {
      const drawer = document.createElement("div");
      drawer.className = "stems-drawer";
      ["vocals", "drums", "bass", "other"].forEach((sName) => {
        const box = document.createElement("div");
        box.className = "stem-box";
        box.innerHTML = `
          <div class="stem-head">
            <span>${sName}</span>
            <a class="mini-btn" href="/api/tracks/${t.id}/stems/${sName}/download" download>↓ WAV</a>
          </div>
          <audio class="stem-audio" controls preload="none" src="/api/tracks/${t.id}/stems/${sName}/audio"></audio>
        `;
        drawer.appendChild(box);
      });
      wrap.appendChild(drawer);
    }

    el.trackList.appendChild(wrap);
  });
  syncVisualTrackDropdown();
}

function escapeHtml(str = "") {
  return str.replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
}

function playTrack(track) {
  state.activeTrackId = track.id;
  state.waveformPeaks = generateWaveformPeaks(track.id);
  el.playerTitle.textContent = track.title;
  el.playerSub.textContent = `${track.bpm} BPM · ${track.engine.startsWith("ace-step") ? "ACE-Step v1.5 Cloud" : "SS4 Demo Synth (Instrumental)"}`;
  el.audioEl.src = `/api/tracks/${track.id}/audio`;
  el.audioEl.volume = parseFloat(el.volumeSlider.value);
  el.playPauseBtn.disabled = false;
  el.downloadWavBtn.classList.remove("disabled");
  el.downloadMp3Btn.classList.remove("disabled");
  el.downloadWavBtn.href = `/api/tracks/${track.id}/download?fmt=wav`;
  el.downloadMp3Btn.href = `/api/tracks/${track.id}/download?fmt=mp3`;
  el.audioEl.play().catch(() => {});
  drawWaveform(0);
  renderTracks();
}

el.playPauseBtn.addEventListener("click", () => {
  if (el.audioEl.paused) el.audioEl.play();
  else el.audioEl.pause();
});

el.skipBackBtn.addEventListener("click", () => {
  el.audioEl.currentTime = Math.max(0, el.audioEl.currentTime - 5);
});

el.skipFwdBtn.addEventListener("click", () => {
  if (Number.isFinite(el.audioEl.duration)) {
    el.audioEl.currentTime = Math.min(el.audioEl.duration, el.audioEl.currentTime + 5);
  }
});

el.volumeSlider.addEventListener("input", () => {
  el.audioEl.volume = parseFloat(el.volumeSlider.value);
});

el.audioEl.addEventListener("play", () => { el.playPauseBtn.textContent = "❚❚"; });
el.audioEl.addEventListener("pause", () => { el.playPauseBtn.textContent = "▶"; });
el.audioEl.addEventListener("loadedmetadata", () => {
  el.totalTime.textContent = fmtTime(el.audioEl.duration);
});
el.audioEl.addEventListener("timeupdate", () => {
  const dur = el.audioEl.duration || 0;
  el.currentTime.textContent = fmtTime(el.audioEl.currentTime);
  el.totalTime.textContent = fmtTime(dur);
  drawWaveform(dur > 0 ? el.audioEl.currentTime / dur : 0);
});

el.waveformWrap.addEventListener("click", (e) => {
  if (!el.audioEl.duration) return;
  const rect = el.waveformWrap.getBoundingClientRect();
  const ratio = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
  el.audioEl.currentTime = ratio * el.audioEl.duration;
});

el.generateBtn.addEventListener("click", async () => {
  el.generateBtn.disabled = true;
  el.statusCard.classList.remove("hidden");
  el.statusStage.textContent = "Submitting to SS4 Studios...";
  el.statusProgress.style.width = "8%";
  el.statusElapsed.textContent = "0.0s";

  try {
    let res;
    if (state.mode === "remix") {
      const file = el.remixFile.files[0];
      if (!file) {
        alert("Please upload a WAV or MP3 reference file first.");
        el.generateBtn.disabled = false;
        el.statusCard.classList.add("hidden");
        return;
      }
      const fd = new FormData();
      fd.append("audio", file);
      fd.append("style_prompt", el.remixPrompt.value);
      fd.append("lyrics", el.remixLyrics.value);
      fd.append("bpm", el.remixBpm.value);
      fd.append("duration", el.durationSlider.value);
      fd.append("remix_strength", (parseFloat(el.remixStrength.value) / 100).toFixed(2));
      fd.append("hf_token", el.hfTokenInput.value.trim());
      fd.append("demo_mode", el.demoModeToggle.checked ? "true" : "false");
      res = await fetch("/api/remix", { method: "POST", body: fd });
    } else {
      const payload = {
        mode: state.mode,
        title: el.customTitle.value,
        description: el.simpleDesc.value || "upbeat electronic pop",
        instrumental: el.instrumentalToggle.checked,
        tags: el.customTags.value,
        bpm: parseInt(el.bpmSlider.value, 10),
        duration: parseFloat(el.durationSlider.value),
        lyrics: el.customLyrics.value,
        hf_token: el.hfTokenInput.value.trim(),
        demo_mode: el.demoModeToggle.checked,
      };
      res = await fetch("/api/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
      });
    }
    const { job_id } = await res.json();
    pollJob(job_id);
  } catch (err) {
    el.statusStage.textContent = `Error: ${err.message}`;
    el.generateBtn.disabled = false;
  }
});

function pollJob(jobId) {
  clearInterval(state.pollTimer);
  state.pollTimer = setInterval(async () => {
    try {
      const res = await fetch(`/api/status/${jobId}`);
      const job = await res.json();
      el.statusStage.textContent = job.stage || job.status;
      el.statusElapsed.textContent = `${job.elapsed_seconds ?? 0}s`;
      el.statusProgress.style.width = `${job.progress ?? 15}%`;

      if (job.status === "completed" && job.track) {
        clearInterval(state.pollTimer);
        el.generateBtn.disabled = false;
        await loadTracks();
        playTrack(job.track);
        if (job.track.engine === "ss4-demo-fallback") {
          el.statusStage.textContent = job.track.fallback_reason && job.track.fallback_reason.includes("ZeroGPU quota")
            ? "HF ZeroGPU quota reached — used instrumental Demo Synth. Paste a free HF Token above for cloud vocals."
            : `Cloud fallback (${job.track.fallback_reason || "busy"}) — used instrumental Demo Synth.`;
        } else {
          setTimeout(() => el.statusCard.classList.add("hidden"), 2500);
        }
      } else if (job.status === "failed") {
        clearInterval(state.pollTimer);
        el.generateBtn.disabled = false;
      }
    } catch (err) {
      clearInterval(state.pollTimer);
      el.generateBtn.disabled = false;
    }
  }, 1000);
}

el.hfTokenInput.value = localStorage.getItem("ss4_hf_token") || "";
el.hfTokenInput.addEventListener("input", () => {
  localStorage.setItem("ss4_hf_token", el.hfTokenInput.value.trim());
});

drawWaveform(0);
loadTracks();

// --- Visuals Studio Logic ---
function switchStudio(tab) {
  const isVisuals = tab === "visuals";
  el.navMusic.classList.toggle("active", !isVisuals);
  el.navVisuals.classList.toggle("active", isVisuals);
  el.musicStudioView.classList.toggle("hidden", isVisuals);
  el.visualsStudioView.classList.toggle("hidden", !isVisuals);
}

el.navMusic.addEventListener("click", () => switchStudio("music"));
el.navVisuals.addEventListener("click", () => switchStudio("visuals"));

function setVisualMode(vmode) {
  state.visualMode = vmode;
  el.vTabCover.classList.toggle("active", vmode === "cover_art");
  el.vTabLyric.classList.toggle("active", vmode === "lyric_video");
  el.vTabVideo.classList.toggle("active", vmode === "ai_video");

  const isCover = vmode === "cover_art";
  const isAi = vmode === "ai_video";
  el.aspectRow.classList.toggle("hidden", isCover);
  el.lyricStyleRow.classList.toggle("hidden", isCover);
  el.visualLyricsGroup.classList.toggle("hidden", isCover);
  el.clipDurGroup.classList.toggle("hidden", !isAi);
  el.extendTimelineRow.classList.toggle("hidden", !isAi);
}

el.vTabCover.addEventListener("click", () => setVisualMode("cover_art"));
el.vTabLyric.addEventListener("click", () => setVisualMode("lyric_video"));
el.vTabVideo.addEventListener("click", () => setVisualMode("ai_video"));

el.clipDurSlider.addEventListener("input", () => {
  el.clipDurValue.textContent = `${el.clipDurSlider.value}s`;
});

function syncVisualTrackDropdown() {
  const prev = el.visualTrackSelect.value;
  el.visualTrackSelect.innerHTML = "";
  if (!state.tracks.length) {
    const opt = document.createElement("option");
    opt.value = "";
    opt.textContent = "No tracks available";
    el.visualTrackSelect.appendChild(opt);
    return;
  }
  state.tracks.forEach((t) => {
    const opt = document.createElement("option");
    opt.value = t.id;
    opt.textContent = t.title;
    el.visualTrackSelect.appendChild(opt);
  });
  if (prev && state.tracks.some((t) => t.id === prev)) {
    el.visualTrackSelect.value = prev;
  }
}

function loadTrackIntoVisuals(track) {
  if (!track) return;
  el.visualTrackSelect.value = track.id;
  el.visualLyrics.value = track.lyrics || "";
  el.visualPrompt.value = `${track.tags || "neon music studio"}, ${track.title}`;
}

function openInVisuals(track) {
  loadTrackIntoVisuals(track);
  switchStudio("visuals");
  if (state.visualMode === "cover_art") setVisualMode("lyric_video");
}

el.visualTrackSelect.addEventListener("change", () => {
  const t = state.tracks.find((x) => x.id === el.visualTrackSelect.value);
  loadTrackIntoVisuals(t);
});

el.generateVisualBtn.addEventListener("click", async () => {
  const trackId = el.visualTrackSelect.value;
  if (!trackId) {
    alert("Create or select a song from the Track Library first.");
    return;
  }
  const payload = {
    track_id: trackId,
    mode: state.visualMode,
    prompt: el.visualPrompt.value,
    aspect_ratio: state.visualMode === "cover_art" ? "1:1" : el.visualAspect.value,
    font_name: el.visualFont.value,
    font_color: el.visualColor.value,
    lyric_position: el.visualPos.value,
    clip_duration: parseFloat(el.clipDurSlider.value),
    extend_timeline: el.extendTimelineToggle.checked,
    lyrics_override: el.visualLyrics.value,
    hf_token: el.hfTokenInput.value.trim(),
    demo_mode: el.demoModeToggle.checked,
  };

  el.generateVisualBtn.disabled = true;
  el.visualStatusCard.classList.remove("hidden");
  el.visualStatusStage.textContent = "Starting Visuals Studio render...";
  el.visualStatusProgress.style.width = "8%";
  el.visualStatusElapsed.textContent = "0.0s";

  try {
    const res = await fetch("/api/visuals/generate", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });
    const { job_id } = await res.json();
    pollVisualJob(job_id);
  } catch (err) {
    el.visualStatusStage.textContent = `Error: ${err.message}`;
    el.generateVisualBtn.disabled = false;
  }
});

function pollVisualJob(jobId) {
  clearInterval(state.visualPollTimer);
  state.visualPollTimer = setInterval(async () => {
    try {
      const res = await fetch(`/api/status/${jobId}`);
      const job = await res.json();
      el.visualStatusStage.textContent = job.stage || job.status;
      el.visualStatusElapsed.textContent = `${job.elapsed_seconds ?? 0}s`;
      el.visualStatusProgress.style.width = `${job.progress ?? 20}%`;

      if (job.status === "completed" && job.visual) {
        clearInterval(state.visualPollTimer);
        el.generateVisualBtn.disabled = false;
        const v = job.visual;
        el.videoPreviewCard.classList.remove("hidden");
        el.previewTitle.textContent = `${v.title} · ${v.mode.replace("_", " ")} (${v.engine})`;
        el.visualVideoEl.src = `/api/visuals/${v.id}/video`;
        el.downloadVisualBtn.href = `/api/visuals/${v.id}/download`;
        el.visualVideoEl.play().catch(() => {});
        setTimeout(() => el.visualStatusCard.classList.add("hidden"), 2500);
      } else if (job.status === "failed") {
        clearInterval(state.visualPollTimer);
        el.generateVisualBtn.disabled = false;
      }
    } catch (err) {
      clearInterval(state.visualPollTimer);
      el.generateVisualBtn.disabled = false;
    }
  }, 1000);
}

// --- Split Stems, Edit Lyrics & Personas ---
async function triggerSplitStems(track) {
  el.statusCard.classList.remove("hidden");
  el.statusStage.textContent = `Splitting 4 stems for "${track.title}"...`;
  el.statusProgress.style.width = "15%";
  const res = await fetch(`/api/tracks/${track.id}/stems`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      hf_token: el.hfTokenInput.value.trim(),
      demo_mode: el.demoModeToggle.checked,
    }),
  });
  const { job_id } = await res.json();
  clearInterval(state.pollTimer);
  state.pollTimer = setInterval(async () => {
    const st = await (await fetch(`/api/status/${job_id}`)).json();
    el.statusStage.textContent = st.stage;
    el.statusProgress.style.width = `${st.progress ?? 30}%`;
    el.statusElapsed.textContent = `${st.elapsed_seconds ?? 0}s`;
    if (st.status === "completed" || st.status === "failed") {
      clearInterval(state.pollTimer);
      await loadTracks();
      setTimeout(() => el.statusCard.classList.add("hidden"), 2500);
    }
  }, 1000);
}

function openEditLyricsModal(track) {
  state.editingTrackId = track.id;
  el.editModalTrackName.textContent = `${track.title} (${Math.round(track.duration)}s)`;
  el.editStartSec.value = 0;
  el.editEndSec.value = Math.min(15, Math.max(5, Math.round(track.duration)));
  el.editLyricsText.value = track.lyrics || "";
  el.editLyricsModal.classList.remove("hidden");
}

el.closeEditModal.addEventListener("click", () => el.editLyricsModal.classList.add("hidden"));

el.submitEditLyricsBtn.addEventListener("click", async () => {
  if (!state.editingTrackId) return;
  el.editLyricsModal.classList.add("hidden");
  el.statusCard.classList.remove("hidden");
  el.statusStage.textContent = "Regenerating vocal section...";
  el.statusProgress.style.width = "12%";

  const res = await fetch(`/api/tracks/${state.editingTrackId}/edit-lyrics`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      lyrics: el.editLyricsText.value,
      start_sec: parseFloat(el.editStartSec.value),
      end_sec: parseFloat(el.editEndSec.value),
      hf_token: el.hfTokenInput.value.trim(),
      demo_mode: el.demoModeToggle.checked,
    }),
  });
  const { job_id } = await res.json();
  pollJob(job_id);
});

async function loadPersonas() {
  try {
    const res = await fetch("/api/personas");
    const data = await res.json();
    state.personas = data.personas || [];
    el.personaSelect.innerHTML = `<option value="">None (Default)</option>`;
    state.personas.forEach((p) => {
      const opt = document.createElement("option");
      opt.value = p.id;
      opt.textContent = `${p.name} (${p.bpm} BPM)`;
      el.personaSelect.appendChild(opt);
    });
  } catch {}
}

el.personaSelect.addEventListener("change", () => {
  const p = state.personas.find((x) => x.id === el.personaSelect.value);
  el.deletePersonaBtn.classList.toggle("hidden", !p);
  if (p) {
    setMode("custom");
    el.customTags.value = p.tags;
    el.bpmSlider.value = p.bpm;
    el.bpmValue.textContent = `${p.bpm} BPM`;
    el.simpleDesc.value = p.vocal_description || p.tags;
  }
});

el.deletePersonaBtn.addEventListener("click", async () => {
  const pid = el.personaSelect.value;
  if (!pid) return;
  await fetch(`/api/personas/${pid}`, { method: "DELETE" });
  await loadPersonas();
  el.deletePersonaBtn.classList.add("hidden");
});

async function saveTrackAsPersona(track) {
  const name = prompt("Name this SS4 Vocal Persona:", `${track.title} Voice`);
  if (!name) return;
  await fetch("/api/personas", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      name,
      tags: track.tags || "",
      bpm: track.bpm || 110,
      vocal_description: track.tags || "",
      seed: "-1",
      source_track_id: track.id,
    }),
  });
  await loadPersonas();
}

loadPersonas();
