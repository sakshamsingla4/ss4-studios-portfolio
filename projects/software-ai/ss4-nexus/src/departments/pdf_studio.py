"""
SS4 NEXUS - PDF STUDIO Department
PDF viewer, merge, split, metadata inspector and text extractor.
"""

from pathlib import Path

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QFont, QImage, QPixmap
from PySide6.QtWidgets import (
    QFileDialog, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QMessageBox, QPushButton, QScrollArea,
    QSpinBox, QTabWidget, QTextEdit, QVBoxLayout, QWidget,
)

from src.core.constants import *

try:
    import pypdf
    from pypdf import PdfReader, PdfWriter
    PYPDF_OK = True
except ImportError:
    PYPDF_OK = False

try:
    from PIL import Image
    import io as _io
    PIL_OK = True
except ImportError:
    PIL_OK = False


def _pypdf_missing_label() -> QLabel:
    lbl = QLabel(
        "⚠  pypdf is not installed.\n\n"
        "To install it, run in a terminal:\n"
        "    pip install pypdf\n\n"
        "Restart SS4 NEXUS after installation."
    )
    lbl.setStyleSheet(
        f"color:{WARNING}; background:{BG_CARD}; border:1px solid {WARNING};"
        f" border-radius:4px; padding:16px; font-size:13px;"
    )
    lbl.setAlignment(Qt.AlignCenter)
    return lbl


def _btn_style(color: str = ACCENT_CYAN) -> str:
    return (
        f"QPushButton{{background:{BG_CARD}; color:{color}; border:1px solid {color};"
        f" border-radius:4px; padding:4px 12px;}}"
        f"QPushButton:hover{{background:{color}22;}}"
    )


# ---------------------------------------------------------------------------
# Viewer Tab
# ---------------------------------------------------------------------------

class _ViewerTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._reader = None
        self._page = 0

        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        if not PYPDF_OK:
            layout.addWidget(_pypdf_missing_label())
            return

        ctrl = QHBoxLayout()
        btn_open = QPushButton("📂 Open PDF")
        btn_open.setStyleSheet(_btn_style())
        btn_open.clicked.connect(self._open_pdf)
        ctrl.addWidget(btn_open)
        self._file_lbl = QLabel("No file open")
        self._file_lbl.setStyleSheet(f"color:{TEXT_DIM};")
        ctrl.addWidget(self._file_lbl)
        ctrl.addStretch()
        layout.addLayout(ctrl)

        nav = QHBoxLayout()
        self._btn_prev = QPushButton("◀ Prev")
        self._btn_prev.setStyleSheet(_btn_style())
        self._btn_prev.clicked.connect(self._prev_page)
        nav.addWidget(self._btn_prev)

        self._page_lbl = QLabel("Page - / -")
        self._page_lbl.setStyleSheet(f"color:{TEXT_PRIMARY};")
        nav.addWidget(self._page_lbl)

        self._btn_next = QPushButton("Next ▶")
        self._btn_next.setStyleSheet(_btn_style())
        self._btn_next.clicked.connect(self._next_page)
        nav.addWidget(self._btn_next)
        nav.addStretch()
        layout.addLayout(nav)

        self._scroll = QScrollArea()
        self._scroll.setWidgetResizable(True)
        self._scroll.setStyleSheet(f"background:{BG_DEEP}; border:none;")
        self._page_label = QLabel(alignment=Qt.AlignCenter)
        self._page_label.setStyleSheet(f"background:{BG_DEEP};")
        self._scroll.setWidget(self._page_label)
        layout.addWidget(self._scroll, 1)

    def _open_pdf(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open PDF", "", "PDF Files (*.pdf)")
        if not path:
            return
        try:
            self._reader = PdfReader(path)
            self._page = 0
            self._file_lbl.setText(Path(path).name)
            self._render_page()
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Could not open PDF:\n{e}")

    def _render_page(self):
        if not self._reader:
            return
        total = len(self._reader.pages)
        self._page_lbl.setText(f"Page {self._page + 1} / {total}")

        if not PIL_OK:
            self._page_label.setText("⚠ Pillow not installed — cannot render pages.\nRun: pip install Pillow")
            return

        try:
            page = self._reader.pages[self._page]
            # pypdf does not natively render to image; use a text-based placeholder or
            # attempt rendering via pypdf's built-in page image extraction if available.
            # For pages with embedded images we can try to extract; otherwise show text.
            try:
                imgs = list(page.images)
            except Exception:
                imgs = []

            if imgs:
                raw = imgs[0].data
                pil_img = Image.open(_io.BytesIO(raw)).convert("RGB")
                buf = _io.BytesIO()
                pil_img.save(buf, "PNG")
                pix = QPixmap()
                pix.loadFromData(buf.getvalue())
                self._page_label.setPixmap(
                    pix.scaledToWidth(700, Qt.SmoothTransformation)
                )
            else:
                text = page.extract_text() or "(No renderable content on this page)"
                self._page_label.setText(text[:2000])
                self._page_label.setWordWrap(True)
                self._page_label.setStyleSheet(
                    f"background:{BG_CARD}; color:{TEXT_PRIMARY}; padding:12px;"
                )
        except Exception as e:
            self._page_label.setText(f"Render error: {e}")

    def _prev_page(self):
        if self._reader and self._page > 0:
            self._page -= 1
            self._render_page()

    def _next_page(self):
        if self._reader and self._page < len(self._reader.pages) - 1:
            self._page += 1
            self._render_page()


# ---------------------------------------------------------------------------
# Merge Tab
# ---------------------------------------------------------------------------

class _MergeTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        if not PYPDF_OK:
            layout.addWidget(_pypdf_missing_label())
            return

        instr = QLabel("Add PDF files in order, then click Merge.")
        instr.setStyleSheet(f"color:{TEXT_SECONDARY};")
        layout.addWidget(instr)

        ctrl = QHBoxLayout()
        btn_add = QPushButton("➕ Add PDF")
        btn_add.setStyleSheet(_btn_style())
        btn_add.clicked.connect(self._add_files)
        ctrl.addWidget(btn_add)

        btn_remove = QPushButton("❌ Remove Selected")
        btn_remove.setStyleSheet(_btn_style(DANGER))
        btn_remove.clicked.connect(self._remove_selected)
        ctrl.addWidget(btn_remove)

        btn_up = QPushButton("▲ Up")
        btn_up.setStyleSheet(_btn_style())
        btn_up.clicked.connect(self._move_up)
        ctrl.addWidget(btn_up)

        btn_down = QPushButton("▼ Down")
        btn_down.setStyleSheet(_btn_style())
        btn_down.clicked.connect(self._move_down)
        ctrl.addWidget(btn_down)
        ctrl.addStretch()
        layout.addLayout(ctrl)

        self._file_list = QListWidget()
        self._file_list.setStyleSheet(
            f"QListWidget{{background:{BG_CARD}; color:{TEXT_PRIMARY}; border:1px solid {BORDER};}}"
        )
        layout.addWidget(self._file_list, 1)

        btn_merge = QPushButton("🔀 Merge PDFs")
        btn_merge.setStyleSheet(_btn_style(SUCCESS))
        btn_merge.clicked.connect(self._merge)
        layout.addWidget(btn_merge)

        self._status = QLabel("")
        self._status.setStyleSheet(f"color:{TEXT_DIM};")
        layout.addWidget(self._status)

    def _add_files(self):
        paths, _ = QFileDialog.getOpenFileNames(self, "Add PDFs", "", "PDF Files (*.pdf)")
        for p in paths:
            item = QListWidgetItem(Path(p).name)
            item.setData(Qt.UserRole, p)
            self._file_list.addItem(item)

    def _remove_selected(self):
        for item in self._file_list.selectedItems():
            self._file_list.takeItem(self._file_list.row(item))

    def _move_up(self):
        row = self._file_list.currentRow()
        if row > 0:
            item = self._file_list.takeItem(row)
            self._file_list.insertItem(row - 1, item)
            self._file_list.setCurrentRow(row - 1)

    def _move_down(self):
        row = self._file_list.currentRow()
        if row < self._file_list.count() - 1:
            item = self._file_list.takeItem(row)
            self._file_list.insertItem(row + 1, item)
            self._file_list.setCurrentRow(row + 1)

    def _merge(self):
        if self._file_list.count() < 2:
            QMessageBox.warning(self, "Need More Files", "Add at least 2 PDF files to merge.")
            return
        out, _ = QFileDialog.getSaveFileName(self, "Save Merged PDF", "merged.pdf", "PDF Files (*.pdf)")
        if not out:
            return
        try:
            writer = PdfWriter()
            for i in range(self._file_list.count()):
                path = self._file_list.item(i).data(Qt.UserRole)
                reader = PdfReader(path)
                for page in reader.pages:
                    writer.add_page(page)
            with open(out, "wb") as f:
                writer.write(f)
            self._status.setText(f"✔ Merged {self._file_list.count()} files → {Path(out).name}")
        except Exception as e:
            QMessageBox.critical(self, "Merge Error", str(e))


# ---------------------------------------------------------------------------
# Split Tab
# ---------------------------------------------------------------------------

class _SplitTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._reader = None
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        if not PYPDF_OK:
            layout.addWidget(_pypdf_missing_label())
            return

        ctrl = QHBoxLayout()
        btn_open = QPushButton("📂 Open PDF")
        btn_open.setStyleSheet(_btn_style())
        btn_open.clicked.connect(self._open)
        ctrl.addWidget(btn_open)
        self._file_lbl = QLabel("No file open")
        self._file_lbl.setStyleSheet(f"color:{TEXT_DIM};")
        ctrl.addWidget(self._file_lbl)
        ctrl.addStretch()
        layout.addLayout(ctrl)

        range_row = QHBoxLayout()
        range_row.addWidget(QLabel("From page:"))
        self._from_spin = QSpinBox()
        self._from_spin.setMinimum(1)
        self._from_spin.setStyleSheet(f"background:{BG_CARD}; color:{TEXT_PRIMARY}; border:1px solid {BORDER};")
        range_row.addWidget(self._from_spin)

        range_row.addWidget(QLabel("To page:"))
        self._to_spin = QSpinBox()
        self._to_spin.setMinimum(1)
        self._to_spin.setStyleSheet(f"background:{BG_CARD}; color:{TEXT_PRIMARY}; border:1px solid {BORDER};")
        range_row.addWidget(self._to_spin)

        btn_split = QPushButton("✂ Extract Pages")
        btn_split.setStyleSheet(_btn_style(SUCCESS))
        btn_split.clicked.connect(self._split)
        range_row.addWidget(btn_split)
        range_row.addStretch()
        layout.addLayout(range_row)

        self._status = QLabel("Open a PDF to begin.")
        self._status.setStyleSheet(f"color:{TEXT_DIM};")
        layout.addWidget(self._status)
        layout.addStretch()

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open PDF", "", "PDF Files (*.pdf)")
        if not path:
            return
        try:
            self._reader = PdfReader(path)
            total = len(self._reader.pages)
            self._file_lbl.setText(f"{Path(path).name} ({total} pages)")
            self._from_spin.setMaximum(total)
            self._to_spin.setMaximum(total)
            self._to_spin.setValue(total)
            self._status.setText(f"Loaded: {total} pages")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _split(self):
        if not self._reader:
            QMessageBox.warning(self, "No File", "Open a PDF first.")
            return
        from_pg = self._from_spin.value() - 1
        to_pg = self._to_spin.value() - 1
        if from_pg > to_pg:
            QMessageBox.warning(self, "Range Error", "'From' must be ≤ 'To'.")
            return
        out, _ = QFileDialog.getSaveFileName(self, "Save Extracted PDF", "extracted.pdf", "PDF Files (*.pdf)")
        if not out:
            return
        try:
            writer = PdfWriter()
            for i in range(from_pg, to_pg + 1):
                writer.add_page(self._reader.pages[i])
            with open(out, "wb") as f:
                writer.write(f)
            self._status.setText(f"✔ Extracted pages {from_pg+1}–{to_pg+1} → {Path(out).name}")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))


# ---------------------------------------------------------------------------
# Metadata Tab
# ---------------------------------------------------------------------------

class _MetadataTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        if not PYPDF_OK:
            layout.addWidget(_pypdf_missing_label())
            return

        ctrl = QHBoxLayout()
        btn_open = QPushButton("📂 Open PDF")
        btn_open.setStyleSheet(_btn_style())
        btn_open.clicked.connect(self._open)
        ctrl.addWidget(btn_open)
        ctrl.addStretch()
        layout.addLayout(ctrl)

        self._display = QTextEdit(readOnly=True)
        self._display.setStyleSheet(
            f"background:{BG_CARD}; color:{TEXT_PRIMARY}; border:1px solid {BORDER};"
        )
        layout.addWidget(self._display, 1)

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open PDF", "", "PDF Files (*.pdf)")
        if not path:
            return
        try:
            reader = PdfReader(path)
            meta = reader.metadata or {}
            lines = [
                f"File:       {Path(path).name}",
                f"Pages:      {len(reader.pages)}",
                f"Title:      {meta.get('/Title', 'N/A')}",
                f"Author:     {meta.get('/Author', 'N/A')}",
                f"Creator:    {meta.get('/Creator', 'N/A')}",
                f"Producer:   {meta.get('/Producer', 'N/A')}",
                f"Subject:    {meta.get('/Subject', 'N/A')}",
                f"Created:    {meta.get('/CreationDate', 'N/A')}",
                f"Modified:   {meta.get('/ModDate', 'N/A')}",
                f"Encrypted:  {'Yes' if reader.is_encrypted else 'No'}",
            ]
            self._display.setPlainText("\n".join(lines))
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))


# ---------------------------------------------------------------------------
# Text Extract Tab
# ---------------------------------------------------------------------------

class _TextExtractTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        if not PYPDF_OK:
            layout.addWidget(_pypdf_missing_label())
            return

        ctrl = QHBoxLayout()
        btn_open = QPushButton("📂 Open & Extract")
        btn_open.setStyleSheet(_btn_style())
        btn_open.clicked.connect(self._open)
        ctrl.addWidget(btn_open)

        btn_copy = QPushButton("📋 Copy All")
        btn_copy.setStyleSheet(_btn_style())
        btn_copy.clicked.connect(self._copy)
        ctrl.addWidget(btn_copy)
        ctrl.addStretch()
        layout.addLayout(ctrl)

        self._display = QTextEdit(readOnly=True)
        self._display.setStyleSheet(
            f"background:{BG_CARD}; color:{TEXT_PRIMARY}; border:1px solid {BORDER};"
        )
        layout.addWidget(self._display, 1)

    def _open(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open PDF", "", "PDF Files (*.pdf)")
        if not path:
            return
        try:
            reader = PdfReader(path)
            parts = []
            for i, page in enumerate(reader.pages):
                text = page.extract_text() or ""
                parts.append(f"=== Page {i+1} ===\n{text}")
            self._display.setPlainText("\n\n".join(parts) or "(No text extracted)")
        except Exception as e:
            QMessageBox.critical(self, "Error", str(e))

    def _copy(self):
        from PySide6.QtWidgets import QApplication
        QApplication.clipboard().setText(self._display.toPlainText())


# ---------------------------------------------------------------------------
# Main Widget
# ---------------------------------------------------------------------------

class PDFStudioWidget(QWidget):
    """PDF STUDIO — viewer, merge, split, metadata and text extraction."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        title = QLabel("📄 PDF STUDIO")
        title.setFont(QFont("Segoe UI", 15, QFont.Bold))
        title.setStyleSheet(f"color:{ACCENT_CYAN};")
        root.addWidget(title)

        note = QLabel(
            "Source files are never modified unless you explicitly save with a new name."
        )
        note.setStyleSheet(
            f"color:{TEXT_SECONDARY}; background:{BG_CARD}; border:1px solid {BORDER};"
            f" border-radius:4px; padding:6px;"
        )
        root.addWidget(note)

        self._tabs = QTabWidget()
        self._tabs.setStyleSheet(
            f"QTabWidget::pane{{background:{BG_PANEL}; border:1px solid {BORDER};}}"
            f"QTabBar::tab{{background:{BG_CARD}; color:{TEXT_SECONDARY}; padding:6px 16px; border:1px solid {BORDER};}}"
            f"QTabBar::tab:selected{{background:{BG_PANEL}; color:{ACCENT_CYAN}; border-bottom:2px solid {ACCENT_CYAN};}}"
        )
        self._tabs.addTab(_ViewerTab(),      "🔍 Viewer")
        self._tabs.addTab(_MergeTab(),       "🔀 Merge")
        self._tabs.addTab(_SplitTab(),       "✂ Split")
        self._tabs.addTab(_MetadataTab(),    "ℹ Metadata")
        self._tabs.addTab(_TextExtractTab(), "📝 Text Extract")
        root.addWidget(self._tabs, 1)
