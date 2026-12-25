"""
SS4 NEXUS - SCREENLAB Department
Screenshot capture, annotation, history and export.
"""

import os
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import Qt, QRect, QPoint, QSize, Signal
from PySide6.QtGui import (
    QColor, QFont, QPainter, QPen, QPixmap, QScreen,
)
from PySide6.QtWidgets import (
    QApplication, QDialog, QDialogButtonBox, QFileDialog,
    QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem,
    QMessageBox, QPushButton, QRubberBand, QScrollArea,
    QSizePolicy, QSlider, QVBoxLayout, QWidget,
)

from src.core.constants import *

DEFAULT_SAVE_DIR = Path.home() / "Pictures" / "SS4NEXUS"


# ---------------------------------------------------------------------------
# Area-selection overlay widget
# ---------------------------------------------------------------------------

class _SelectionOverlay(QWidget):
    """Full-screen semi-transparent overlay for drag-to-select region."""

    region_selected = Signal(QRect)

    def __init__(self):
        super().__init__()
        self.setWindowFlags(
            Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint | Qt.Tool
        )
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setCursor(Qt.CrossCursor)
        self._origin = QPoint()
        self._rubber = QRubberBand(QRubberBand.Rectangle, self)

    def showFullScreen(self):  # noqa: N802
        super().showFullScreen()

    def mousePressEvent(self, event):  # noqa: N802
        self._origin = event.position().toPoint()
        self._rubber.setGeometry(QRect(self._origin, QSize()))
        self._rubber.show()

    def mouseMoveEvent(self, event):  # noqa: N802
        self._rubber.setGeometry(
            QRect(self._origin, event.position().toPoint()).normalized()
        )

    def mouseReleaseEvent(self, event):  # noqa: N802
        rect = QRect(self._origin, event.position().toPoint()).normalized()
        self._rubber.hide()
        self.hide()
        self.region_selected.emit(rect)

    def keyPressEvent(self, event):  # noqa: N802
        if event.key() == Qt.Key_Escape:
            self._rubber.hide()
            self.hide()

    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 80))


# ---------------------------------------------------------------------------
# Image preview dialog with zoom
# ---------------------------------------------------------------------------

class _PreviewDialog(QDialog):
    def __init__(self, pixmap: QPixmap, title: str = "Screenshot Preview", parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumSize(700, 500)
        self.setStyleSheet(f"background:{BG_DEEP}; color:{TEXT_PRIMARY};")

        self._pixmap = pixmap
        self._scale = 1.0

        layout = QVBoxLayout(self)

        ctrl = QHBoxLayout()
        for label, fn in [("🔍+", self._zoom_in), ("🔍−", self._zoom_out), ("1:1", self._reset_zoom)]:
            b = QPushButton(label)
            b.setStyleSheet(
                f"QPushButton{{background:{BG_CARD}; color:{ACCENT_CYAN};"
                f" border:1px solid {ACCENT_CYAN}; border-radius:4px; padding:4px 10px;}}"
            )
            b.clicked.connect(fn)
            ctrl.addWidget(b)
        ctrl.addStretch()
        layout.addLayout(ctrl)

        self._scroll = QScrollArea()
        self._scroll.setAlignment(Qt.AlignCenter)
        self._scroll.setStyleSheet(f"background:{BG_DEEP}; border:none;")
        self._img_label = QLabel(alignment=Qt.AlignCenter)
        self._scroll.setWidget(self._img_label)
        self._scroll.setWidgetResizable(False)
        layout.addWidget(self._scroll)

        btns = QDialogButtonBox(QDialogButtonBox.Close)
        btns.rejected.connect(self.reject)
        layout.addWidget(btns)

        self._render()

    def _render(self):
        w = int(self._pixmap.width() * self._scale)
        h = int(self._pixmap.height() * self._scale)
        scaled = self._pixmap.scaled(w, h, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        self._img_label.setPixmap(scaled)
        self._img_label.resize(scaled.width(), scaled.height())

    def _zoom_in(self):
        self._scale = min(4.0, self._scale + 0.25)
        self._render()

    def _zoom_out(self):
        self._scale = max(0.1, self._scale - 0.25)
        self._render()

    def _reset_zoom(self):
        self._scale = 1.0
        self._render()


# ---------------------------------------------------------------------------
# Main Widget
# ---------------------------------------------------------------------------

class ScreenLabWidget(QWidget):
    """SCREENLAB — screenshot capture, history, annotation and export."""

    def __init__(self, parent=None):
        super().__init__(parent)
        try:
            os.makedirs(str(DEFAULT_SAVE_DIR), exist_ok=True)
            self._save_dir = DEFAULT_SAVE_DIR
        except Exception:
            self._save_dir = Path.home()
        self._screenshots: list[QPixmap] = []  # in-session history
        self._overlay = _SelectionOverlay()
        self._overlay.region_selected.connect(self._capture_region)

        self._build_ui()
        self._load_saved_screenshots()

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        # Header
        hdr = QHBoxLayout()
        title = QLabel("🖥 SCREENLAB")
        title.setFont(QFont("Segoe UI", 15, QFont.Bold))
        title.setStyleSheet(f"color:{ACCENT_CYAN};")
        hdr.addWidget(title)
        hdr.addStretch()

        self._dir_label = QLabel(f"Save folder: {self._save_dir}")
        self._dir_label.setStyleSheet(f"color:{TEXT_DIM}; font-size:11px;")
        hdr.addWidget(self._dir_label)

        btn_dir = QPushButton("📁 Change Folder")
        btn_dir.setStyleSheet(self._btn_style(ACCENT_CYAN))
        btn_dir.clicked.connect(self._change_folder)
        hdr.addWidget(btn_dir)

        root.addLayout(hdr)

        # Note about screen recording
        note = QLabel(
            "ℹ  Screen recording is planned for a future version. "
            "Currently supported: full-screen capture and selected-area capture."
        )
        note.setWordWrap(True)
        note.setStyleSheet(
            f"color:{TEXT_SECONDARY}; background:{BG_CARD}; border:1px solid {BORDER};"
            f" border-radius:4px; padding:6px;"
        )
        root.addWidget(note)

        # Capture buttons
        cap = QHBoxLayout()
        for label, fn in [
            ("📸 Full Screen", self._capture_fullscreen),
            ("✂ Select Area", self._start_area_select),
        ]:
            b = QPushButton(label)
            b.setStyleSheet(self._btn_style(ACCENT_CYAN))
            b.clicked.connect(fn)
            cap.addWidget(b)
        cap.addStretch()
        root.addLayout(cap)

        # Thumbnail grid
        grid_lbl = QLabel("Screenshot History")
        grid_lbl.setStyleSheet(f"color:{TEXT_SECONDARY}; font-weight:bold;")
        root.addWidget(grid_lbl)

        self._thumb_list = QListWidget()
        self._thumb_list.setViewMode(QListWidget.IconMode)
        self._thumb_list.setIconSize(QSize(180, 120))
        self._thumb_list.setSpacing(10)
        self._thumb_list.setResizeMode(QListWidget.Adjust)
        self._thumb_list.setStyleSheet(
            f"QListWidget{{background:{BG_CARD}; border:1px solid {BORDER};}}"
            f"QListWidget::item:selected{{border:2px solid {ACCENT_CYAN};}}"
        )
        self._thumb_list.itemDoubleClicked.connect(self._preview_selected)
        root.addWidget(self._thumb_list, 1)

        # Action buttons
        actions = QHBoxLayout()
        for label, fn in [
            ("🔍 Preview", self._preview_selected),
            ("📋 Copy to Clipboard", self._copy_to_clipboard),
            ("💾 Save PNG", lambda: self._export_selected("png")),
            ("💾 Save JPG", lambda: self._export_selected("jpg")),
            ("🔴 Annotate (Red Rect)", self._annotate_selected),
            ("🗑 Remove from List", self._remove_selected),
        ]:
            b = QPushButton(label)
            b.setStyleSheet(self._btn_style(ACCENT_CYAN))
            b.clicked.connect(fn)
            actions.addWidget(b)
        root.addLayout(actions)

        self._status = QLabel("Ready.")
        self._status.setStyleSheet(f"color:{TEXT_DIM}; font-size:11px;")
        root.addWidget(self._status)

    # ------------------------------------------------------------------
    # Capture
    # ------------------------------------------------------------------

    def _capture_fullscreen(self):
        screen: QScreen = QApplication.primaryScreen()
        pixmap = screen.grabWindow(0)
        self._add_screenshot(pixmap, "fullscreen")

    def _start_area_select(self):
        self._status.setText("Draw a rectangle to capture. Press Esc to cancel.")
        self._overlay.showFullScreen()

    @staticmethod
    def _get_screen_at(rect: QRect) -> QScreen:
        for screen in QApplication.screens():
            if screen.geometry().intersects(rect):
                return screen
        return QApplication.primaryScreen()

    def _capture_region(self, rect: QRect):
        if rect.width() < 5 or rect.height() < 5:
            self._status.setText("Selection too small, cancelled.")
            return
        screen = self._get_screen_at(rect)
        full = screen.grabWindow(0)
        # Convert global rect to screen-relative
        geo = screen.geometry()
        local_rect = rect.translated(-geo.topLeft())
        # Account for device pixel ratio
        ratio = screen.devicePixelRatio()
        scaled_rect = QRect(
            int(local_rect.x() * ratio), int(local_rect.y() * ratio),
            int(local_rect.width() * ratio), int(local_rect.height() * ratio),
        )
        cropped = full.copy(scaled_rect)
        self._add_screenshot(cropped, "region")

    def _add_screenshot(self, pixmap: QPixmap, capture_type: str):
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        label = f"{capture_type}_{ts}"
        self._screenshots.append(pixmap)

        from PySide6.QtGui import QIcon
        item = QListWidgetItem()
        icon_pix = pixmap.scaled(180, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        item.setIcon(QIcon(icon_pix))
        item.setText(label)
        item.setData(Qt.UserRole, len(self._screenshots) - 1)
        self._thumb_list.addItem(item)

        # Auto-save
        save_path = self._save_dir / f"{label}.png"
        pixmap.save(str(save_path), "PNG")
        self._status.setText(f"Captured & saved: {save_path.name}")

    def _load_saved_screenshots(self):
        """Load saved PNGs from the save directory into the history list."""
        from PySide6.QtGui import QIcon
        try:
            files = sorted(self._save_dir.glob("*.png"))[-30:]  # last 30
        except Exception:
            return
        for f in files:
            pix = QPixmap(str(f))
            if pix.isNull():
                continue
            self._screenshots.append(pix)
            item = QListWidgetItem()
            icon_pix = pix.scaled(180, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            item.setIcon(QIcon(icon_pix))
            item.setText(f.stem)
            item.setData(Qt.UserRole, len(self._screenshots) - 1)
            self._thumb_list.addItem(item)

    # ------------------------------------------------------------------
    # Actions
    # ------------------------------------------------------------------

    def _selected_pixmap(self) -> QPixmap | None:
        items = self._thumb_list.selectedItems()
        if not items:
            QMessageBox.information(self, "No Selection", "Select a screenshot first.")
            return None
        idx = items[0].data(Qt.UserRole)
        return self._screenshots[idx]

    def _preview_selected(self, *_):
        pix = self._selected_pixmap()
        if pix:
            dlg = _PreviewDialog(pix, parent=self)
            dlg.exec()

    def _copy_to_clipboard(self):
        pix = self._selected_pixmap()
        if pix:
            QApplication.clipboard().setPixmap(pix)
            self._status.setText("Screenshot copied to clipboard.")

    def _export_selected(self, fmt: str):
        pix = self._selected_pixmap()
        if not pix:
            return
        path, _ = QFileDialog.getSaveFileName(
            self, "Save Screenshot", str(self._save_dir / f"screenshot.{fmt}"),
            f"{fmt.upper()} Image (*.{fmt})"
        )
        if path:
            pix.save(path, fmt.upper())
            self._status.setText(f"Saved: {path}")

    def _annotate_selected(self):
        """Draw a red rectangle around the visible area of the image."""
        items = self._thumb_list.selectedItems()
        if not items:
            QMessageBox.information(self, "No Selection", "Select a screenshot first.")
            return
        idx = items[0].data(Qt.UserRole)
        pix = self._screenshots[idx].copy()

        painter = QPainter(pix)
        pen = QPen(QColor("#ff4466"), 6)
        painter.setPen(pen)
        margin = 20
        painter.drawRect(margin, margin, pix.width() - margin * 2, pix.height() - margin * 2)
        painter.end()

        self._screenshots[idx] = pix
        # Refresh icon
        from PySide6.QtGui import QIcon
        icon_pix = pix.scaled(180, 120, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        items[0].setIcon(QIcon(icon_pix))
        self._status.setText("Red-rectangle annotation applied.")

    def _remove_selected(self):
        items = self._thumb_list.selectedItems()
        if not items:
            return
        row = self._thumb_list.row(items[0])
        self._thumb_list.takeItem(row)
        self._status.setText("Removed from list (file on disk unchanged).")

    def _change_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Choose Save Folder", str(self._save_dir))
        if folder:
            self._save_dir = Path(folder)
            self._dir_label.setText(f"Save folder: {self._save_dir}")

    # ------------------------------------------------------------------
    # Style
    # ------------------------------------------------------------------

    @staticmethod
    def _btn_style(color: str) -> str:
        return (
            f"QPushButton{{background:{BG_CARD}; color:{color}; border:1px solid {color};"
            f" border-radius:4px; padding:4px 10px; font-size:12px;}}"
            f"QPushButton:hover{{background:{color}22;}}"
        )
