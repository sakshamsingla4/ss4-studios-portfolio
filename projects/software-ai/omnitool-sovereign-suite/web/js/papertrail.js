/**
 * Module 1: PaperTrail PDF Studio Controller
 * SS4 Studios OmniTool Sovereign Suite
 */

window.PaperTrailUI = {
  mergeFiles: [],

  init() {
    const opacitySlider = document.getElementById('pt-wm-opacity');
    const opacityLabel = document.getElementById('pt-wm-opacity-val');
    if (opacitySlider && opacityLabel) {
      opacitySlider.addEventListener('input', () => {
        opacityLabel.innerText = Math.round(opacitySlider.value * 100) + '%';
      });
    }
  },

  // --- MERGE ---
  async selectMergeFiles() {
    if (!window.eel) return;
    const files = await eel.browse_files("Select PDF Files to Merge", [["PDF Files", "*.pdf"]])();
    if (files && files.length > 0) {
      this.mergeFiles = [...this.mergeFiles, ...files];
      this.renderMergeList();
    }
  },

  clearMergeFiles() {
    this.mergeFiles = [];
    this.renderMergeList();
  },

  renderMergeList() {
    const listEl = document.getElementById('pt-merge-file-list');
    if (!listEl) return;
    listEl.innerHTML = '';
    if (this.mergeFiles.length === 0) {
      listEl.innerHTML = '<li class="empty-msg">No files selected. Click "Add PDF Files..." to start.</li>';
      return;
    }
    this.mergeFiles.forEach((file, idx) => {
      const li = document.createElement('li');
      li.innerHTML = `<span><strong>#${idx + 1}</strong> ${file}</span> <button class="btn btn-xs btn-ghost" onclick="PaperTrailUI.removeMergeFile(${idx})">&times;</button>`;
      listEl.appendChild(li);
    });
  },

  removeMergeFile(index) {
    this.mergeFiles.splice(index, 1);
    this.renderMergeList();
  },

  async browseMergeOutput() {
    if (!window.eel) return;
    const path = await eel.browse_save_file("Save Merged PDF", "merged_document.pdf", [["PDF Files", "*.pdf"]])();
    if (path) document.getElementById('pt-merge-output').value = path;
  },

  async runMerge() {
    const outPath = document.getElementById('pt-merge-output').value;
    const resBox = document.getElementById('pt-merge-result');
    if (this.mergeFiles.length < 2) {
      alert("Please select at least 2 PDF files to merge.");
      return;
    }
    if (!outPath) {
      alert("Please select an output path.");
      return;
    }

    resBox.className = "result-box";
    resBox.classList.remove('hidden');
    resBox.innerText = "Merging PDF files offline...";

    try {
      const res = await eel.pt_merge_pdfs(this.mergeFiles, outPath)();
      if (res.success) {
        resBox.className = "result-box success";
        resBox.innerHTML = `&check; Merged <strong>${res.source_count}</strong> files into <strong>${res.total_pages}</strong> pages.<br>Saved: <code>${res.output_path}</code> (${res.output_size_kb} KB)`;
        App.showToast("PDF Merge Complete!");
      } else {
        resBox.className = "result-box error";
        resBox.innerText = `Error: ${res.error}`;
      }
    } catch (e) {
      resBox.className = "result-box error";
      resBox.innerText = `Execution Error: ${e}`;
    }
  },

  // --- SPLIT ---
  async browseSplitSource() {
    const files = await eel.browse_files("Select PDF to Split", [["PDF Files", "*.pdf"]], false)();
    if (files && files[0]) {
      document.getElementById('pt-split-source').value = files[0];
      const meta = await eel.pt_get_metadata(files[0])();
      const metaTag = document.getElementById('pt-split-metadata');
      if (meta.success) {
        metaTag.classList.remove('hidden');
        metaTag.innerText = `Total Pages: ${meta.data.page_count} | Size: ${meta.data.file_size_kb} KB`;
      }
    }
  },

  async browseSplitOutputDir() {
    const dir = await eel.browse_folder("Select Directory for Split PDFs")();
    if (dir) document.getElementById('pt-split-output-dir').value = dir;
  },

  async runSplit() {
    const src = document.getElementById('pt-split-source').value;
    const range = document.getElementById('pt-split-range').value;
    const outDir = document.getElementById('pt-split-output-dir').value;
    const resBox = document.getElementById('pt-split-result');

    if (!src || !outDir) {
      alert("Please choose both source PDF and output directory.");
      return;
    }

    resBox.className = "result-box";
    resBox.classList.remove('hidden');
    resBox.innerText = "Splitting document...";

    try {
      const res = await eel.pt_split_pdf(src, outDir, range)();
      if (res.success) {
        resBox.className = "result-box success";
        resBox.innerHTML = `&check; Successfully generated <strong>${res.file_count}</strong> PDF file(s) in: <code>${res.output_dir}</code>`;
        App.showToast("PDF Split Completed");
      } else {
        resBox.className = "result-box error";
        resBox.innerText = `Error: ${res.error}`;
      }
    } catch (e) {
      resBox.className = "result-box error";
      resBox.innerText = `Execution Error: ${e}`;
    }
  },

  // --- OCR & TEXT ---
  async browseOcrSource() {
    const files = await eel.browse_files("Select PDF for OCR & Text Extraction", [["PDF Files", "*.pdf"]], false)();
    if (files && files[0]) document.getElementById('pt-ocr-source').value = files[0];
  },

  async runOcrExtract() {
    const src = document.getElementById('pt-ocr-source').value;
    if (!src) {
      alert("Please select a PDF document first.");
      return;
    }
    App.showToast("Extracting text and scanning pages...");

    try {
      const res = await eel.pt_extract_text(src, 60)();
      if (res.success) {
        document.getElementById('pt-ocr-output-wrap').classList.remove('hidden');
        document.getElementById('pt-ocr-pages').innerText = res.total_pages_scanned;
        document.getElementById('pt-ocr-words').innerText = res.total_word_count;
        document.getElementById('pt-ocr-chars').innerText = res.total_char_count;

        let combined = "";
        res.pages.forEach(p => {
          combined += `\n--- PAGE ${p.page_number} ${p.is_ocr ? '[OCR SCANNED]' : ''} ---\n${p.text}\n`;
        });
        document.getElementById('pt-ocr-text-result').value = combined.trim();
        App.showToast("Text Extraction Complete");
      } else {
        alert("Extraction failed: " + res.error);
      }
    } catch (e) {
      alert("Error: " + e);
    }
  },

  copyExtractedText() {
    const txt = document.getElementById('pt-ocr-text-result').value;
    if (txt && window.eel) {
      eel.apex_copy_to_clipboard(txt)();
      App.showToast("Extracted text copied to clipboard!");
    }
  },

  // --- COMPRESS ---
  async browseCompressSource() {
    const files = await eel.browse_files("Select PDF to Compress", [["PDF Files", "*.pdf"]], false)();
    if (files && files[0]) document.getElementById('pt-compress-source').value = files[0];
  },

  async browseCompressOutput() {
    const path = await eel.browse_save_file("Save Compressed PDF", "compressed_document.pdf", [["PDF Files", "*.pdf"]])();
    if (path) document.getElementById('pt-compress-output').value = path;
  },

  async runCompress() {
    const src = document.getElementById('pt-compress-source').value;
    const out = document.getElementById('pt-compress-output').value;
    const resBox = document.getElementById('pt-compress-result');

    if (!src || !out) {
      alert("Please choose both source and destination.");
      return;
    }
    resBox.className = "result-box";
    resBox.classList.remove('hidden');
    resBox.innerText = "Compressing PDF streams and optimizing images...";

    try {
      const res = await eel.pt_compress_pdf(src, out)();
      if (res.success) {
        resBox.className = "result-box success";
        resBox.innerHTML = `&check; Compression Complete!<br>Original: ${res.original_size_kb} KB &rarr; New: <strong>${res.new_size_kb} KB</strong> (Reduced by <strong>${res.reduction_percent}%</strong>)`;
        App.showToast("Document Compressed");
      } else {
        resBox.className = "result-box error";
        resBox.innerText = `Error: ${res.error}`;
      }
    } catch (e) {
      resBox.className = "result-box error";
      resBox.innerText = `Error: ${e}`;
    }
  },

  // --- SECURITY ---
  async browseEncSource() {
    const files = await eel.browse_files("Select PDF to Encrypt", [["PDF Files", "*.pdf"]], false)();
    if (files && files[0]) document.getElementById('pt-enc-source').value = files[0];
  },
  async browseEncOutput() {
    const path = await eel.browse_save_file("Save Encrypted PDF", "protected_document.pdf", [["PDF Files", "*.pdf"]])();
    if (path) document.getElementById('pt-enc-output').value = path;
  },
  async runEncrypt() {
    const src = document.getElementById('pt-enc-source').value;
    const pass = document.getElementById('pt-enc-pass').value;
    const out = document.getElementById('pt-enc-output').value;
    const resBox = document.getElementById('pt-enc-result');

    if (!src || !pass || !out) {
      alert("Please fill all encryption fields.");
      return;
    }
    const res = await eel.pt_encrypt_pdf(src, out, pass)();
    resBox.classList.remove('hidden');
    if (res.success) {
      resBox.className = "result-box success";
      resBox.innerHTML = `&check; PDF encrypted with AES protection.<br>Saved to: <code>${res.output_path}</code>`;
      App.showToast("PDF Locked & Encrypted");
    } else {
      resBox.className = "result-box error";
      resBox.innerText = `Error: ${res.error}`;
    }
  },

  async browseDecSource() {
    const files = await eel.browse_files("Select Protected PDF", [["PDF Files", "*.pdf"]], false)();
    if (files && files[0]) document.getElementById('pt-dec-source').value = files[0];
  },
  async browseDecOutput() {
    const path = await eel.browse_save_file("Save Decrypted PDF", "unlocked_document.pdf", [["PDF Files", "*.pdf"]])();
    if (path) document.getElementById('pt-dec-output').value = path;
  },
  async runDecrypt() {
    const src = document.getElementById('pt-dec-source').value;
    const pass = document.getElementById('pt-dec-pass').value;
    const out = document.getElementById('pt-dec-output').value;
    const resBox = document.getElementById('pt-dec-result');

    if (!src || !pass || !out) {
      alert("Please enter password and paths.");
      return;
    }
    const res = await eel.pt_decrypt_pdf(src, out, pass)();
    resBox.classList.remove('hidden');
    if (res.success) {
      resBox.className = "result-box success";
      resBox.innerHTML = `&check; PDF unlocked successfully.<br>Saved to: <code>${res.output_path}</code>`;
      App.showToast("PDF Decrypted");
    } else {
      resBox.className = "result-box error";
      resBox.innerText = `Error: ${res.error}`;
    }
  },

  // --- WATERMARK ---
  async browseWmSource() {
    const files = await eel.browse_files("Select PDF to Watermark", [["PDF Files", "*.pdf"]], false)();
    if (files && files[0]) document.getElementById('pt-wm-source').value = files[0];
  },
  async browseWmOutput() {
    const path = await eel.browse_save_file("Save Watermarked PDF", "watermarked_document.pdf", [["PDF Files", "*.pdf"]])();
    if (path) document.getElementById('pt-wm-output').value = path;
  },
  async runWatermark() {
    const src = document.getElementById('pt-wm-source').value;
    const text = document.getElementById('pt-wm-text').value;
    const angle = parseInt(document.getElementById('pt-wm-angle').value);
    const opacity = parseFloat(document.getElementById('pt-wm-opacity').value);
    const out = document.getElementById('pt-wm-output').value;
    const resBox = document.getElementById('pt-wm-result');

    if (!src || !out || !text) {
      alert("Please fill all watermark options.");
      return;
    }
    resBox.className = "result-box";
    resBox.classList.remove('hidden');
    resBox.innerText = "Applying watermark overlay...";

    try {
      const res = await eel.pt_watermark_pdf(src, out, text, opacity, angle, 42)();
      if (res.success) {
        resBox.className = "result-box success";
        resBox.innerHTML = `&check; Applied watermark "<strong>${res.watermark_text}</strong>" across all ${res.page_count} pages.<br>Saved to: <code>${res.output_path}</code>`;
        App.showToast("Watermark Applied");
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
