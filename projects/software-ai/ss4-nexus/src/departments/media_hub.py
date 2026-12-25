"""
SS4 NEXUS - MEDIA HUB Department
Local media browser with image gallery, audio player and video player.
"""

import os
from pathlib import Path

from PySide6.QtCore import Qt, QSize, QUrl
from PySide6.QtGui import QFont, QIcon, QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtMultimediaWidgets import QVideoWidget
from PySide6.QtWidgets import (
    QFileDialog, QFrame, QHBoxLayout, QLabel, QListWidget,
    QListWidgetItem, QMessageBox, QPushButton, QScrollArea,
    QSlider, QSizePolicy, QTabWidget, QVBoxLayout, QWidget,
)

from src.core.constants import *

IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".gif", ".webp"}
AUD_EXTS = {".mp3", ".wav", ".flac", ".ogg", ".aac"}
VID_EXTS = {".mp4", ".avi", ".mkv", ".mov"}


def _human_size(nbytes: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if nbytes < 1024:
            return f"{nbytes:.1f} {unit}"
        nbytes /= 1024
    return f"{nbytes:.1f} TB"


def _scan_files(folder: str, extensions: set) -> list[Path]:
    result = []
    try:
        for entry in Path(folder).rglob("*"):
            if entry.is_file() and entry.suffix.lower() in extensions:
                result.append(entry)
    except PermissionError:
        pass
    return sorted(result)


# ---------------------------------------------------------------------------
# Images Tab
# ---------------------------------------------------------------------------

class _ImageTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._files: list[Path] = []
        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        ctrl = QHBoxLayout()
        btn_folder = QPushButton("📁 Open Folder")
        btn_folder.setStyleSheet(self._btn_style())
        btn_folder.clicked.connect(self._pick_folder)
        ctrl.addWidget(btn_folder)
        self._info = QLabel("No folder selected")
        self._info.setStyleSheet(f"color:{TEXT_DIM};")
        ctrl.addWidget(self._info)
        ctrl.addStretch()
        layout.addLayout(ctrl)

        self._grid = QListWidget()
        self._grid.setViewMode(QListWidget.IconMode)
        self._grid.setIconSize(QSize(150, 110))
        self._grid.setSpacing(8)
        self._grid.setResizeMode(QListWidget.Adjust)
        self._grid.setStyleSheet(
            f"QListWidget{{background:{BG_CARD}; border:1px solid {BORDER};}}"
            f"QListWidget::item:selected{{border:2px solid {ACCENT_CYAN};}}"
        )
        self._grid.itemDoubleClicked.connect(self._open_full)
        layout.addWidget(self._grid, 1)

        self._meta = QLabel("")
        self._meta.setStyleSheet(f"color:{TEXT_SECONDARY}; font-size:11px;")
        layout.addWidget(self._meta)
        self._grid.currentItemChanged.connect(self._show_meta)

    def _pick_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Image Folder")
        if not folder:
            return
        self._files = _scan_files(folder, IMG_EXTS)
        self._grid.clear()
        self._info.setText(f"{len(self._files)} images found")
        for f in self._files:
            pix = QPixmap(str(f))
            if pix.isNull():
                continue
            item = QListWidgetItem(f.name)
            icon_pix = pix.scaled(150, 110, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            item.setIcon(QIcon(icon_pix))
            item.setData(Qt.UserRole, f)
            self._grid.addItem(item)

    def _show_meta(self, current, _prev):
        if not current:
            return
        f: Path = current.data(Qt.UserRole)
        try:
            size = _human_size(f.stat().st_size)
        except Exception:
            size = "?"
        self._meta.setText(f"Name: {f.name}  |  Size: {size}  |  Path: {f}")

    def _open_full(self, item: QListWidgetItem):
        f: Path = item.data(Qt.UserRole)
        pix = QPixmap(str(f))
        if pix.isNull():
            return
        dlg = QWidget(self, Qt.Window)
        dlg.setWindowTitle(f.name)
        dlg.setStyleSheet(f"background:{BG_DEEP};")
        lay = QVBoxLayout(dlg)
        scroll = QScrollArea()
        lbl = QLabel()
        lbl.setPixmap(pix)
        lbl.setAlignment(Qt.AlignCenter)
        scroll.setWidget(lbl)
        scroll.setWidgetResizable(True)
        lay.addWidget(scroll)
        dlg.resize(900, 650)
        dlg.show()

    @staticmethod
    def _btn_style():
        return (
            f"QPushButton{{background:{BG_CARD}; color:{ACCENT_CYAN}; border:1px solid {ACCENT_CYAN};"
            f" border-radius:4px; padding:4px 10px;}}"
            f"QPushButton:hover{{background:{ACCENT_CYAN}22;}}"
        )


# ---------------------------------------------------------------------------
# Audio Tab
# ---------------------------------------------------------------------------

class _AudioTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._files: list[Path] = []
        self._current_idx = -1

        self._player = QMediaPlayer()
        self._audio_out = QAudioOutput()
        self._player.setAudioOutput(self._audio_out)
        self._audio_out.setVolume(0.8)
        self._player.playbackStateChanged.connect(self._on_state_changed)
        self._player.positionChanged.connect(self._on_position)
        self._player.durationChanged.connect(self._on_duration)

        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        ctrl = QHBoxLayout()
        btn_folder = QPushButton("📁 Open Folder")
        btn_folder.setStyleSheet(self._btn_style(ACCENT_CYAN))
        btn_folder.clicked.connect(self._pick_folder)
        ctrl.addWidget(btn_folder)
        self._info = QLabel("No folder selected")
        self._info.setStyleSheet(f"color:{TEXT_DIM};")
        ctrl.addWidget(self._info)
        ctrl.addStretch()
        layout.addLayout(ctrl)

        self._list = QListWidget()
        self._list.setStyleSheet(
            f"QListWidget{{background:{BG_CARD}; color:{TEXT_PRIMARY}; border:1px solid {BORDER};}}"
            f"QListWidget::item:selected{{background:{ACCENT_CYAN}20; color:{ACCENT_CYAN};}}"
        )
        self._list.itemDoubleClicked.connect(self._play_item)
        layout.addWidget(self._list, 1)

        # Now playing
        self._now_playing = QLabel("No track playing")
        self._now_playing.setStyleSheet(f"color:{ACCENT_CYAN}; font-weight:bold;")
        layout.addWidget(self._now_playing)

        # Progress
        self._progress = QSlider(Qt.Horizontal)
        self._progress.setStyleSheet(f"QSlider::handle:horizontal{{background:{ACCENT_CYAN};}}")
        self._progress.sliderMoved.connect(self._seek)
        layout.addWidget(self._progress)

        self._time_lbl = QLabel("0:00 / 0:00")
        self._time_lbl.setStyleSheet(f"color:{TEXT_DIM}; font-size:11px;")
        layout.addWidget(self._time_lbl)

        # Playback controls
        pb = QHBoxLayout()
        for label, fn in [
            ("⏮ Prev", self._prev),
            ("▶ Play", self._play_pause),
            ("⏹ Stop", self._stop),
            ("⏭ Next", self._next),
        ]:
            b = QPushButton(label)
            b.setStyleSheet(self._btn_style(ACCENT_CYAN))
            b.clicked.connect(fn)
            pb.addWidget(b)

        vol_lbl = QLabel("🔊")
        vol_lbl.setStyleSheet(f"color:{TEXT_SECONDARY};")
        pb.addWidget(vol_lbl)
        self._vol_slider = QSlider(Qt.Horizontal)
        self._vol_slider.setRange(0, 100)
        self._vol_slider.setValue(80)
        self._vol_slider.setFixedWidth(100)
        self._vol_slider.valueChanged.connect(lambda v: self._audio_out.setVolume(v / 100))
        pb.addWidget(self._vol_slider)
        pb.addStretch()
        layout.addLayout(pb)

        self._meta = QLabel("")
        self._meta.setStyleSheet(f"color:{TEXT_SECONDARY}; font-size:11px;")
        layout.addWidget(self._meta)

    def _pick_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Audio Folder")
        if not folder:
            return
        self._files = _scan_files(folder, AUD_EXTS)
        self._list.clear()
        self._info.setText(f"{len(self._files)} audio files found")
        for f in self._files:
            try:
                size = _human_size(f.stat().st_size)
            except Exception:
                size = "?"
            item = QListWidgetItem(f"🎵  {f.name}  ({size})")
            item.setData(Qt.UserRole, f)
            self._list.addItem(item)

    def _play_item(self, item: QListWidgetItem):
        f: Path = item.data(Qt.UserRole)
        self._current_idx = self._list.row(item)
        self._player.setSource(QUrl.fromLocalFile(str(f)))
        self._player.play()
        self._now_playing.setText(f"▶  {f.name}")
        try:
            self._meta.setText(f"Size: {_human_size(f.stat().st_size)}  |  Path: {f}")
        except Exception:
            pass

    def _play_pause(self):
        if self._player.playbackState() == QMediaPlayer.PlayingState:
            self._player.pause()
        else:
            if self._player.source().isEmpty() and self._files:
                self._list.setCurrentRow(0)
                self._play_item(self._list.item(0))
            else:
                self._player.play()

    def _stop(self):
        self._player.stop()

    def _next(self):
        if not self._files:
            return
        self._current_idx = (self._current_idx + 1) % len(self._files)
        self._list.setCurrentRow(self._current_idx)
        self._play_item(self._list.currentItem())

    def _prev(self):
        if not self._files:
            return
        self._current_idx = (self._current_idx - 1) % len(self._files)
        self._list.setCurrentRow(self._current_idx)
        self._play_item(self._list.currentItem())

    def _seek(self, pos: int):
        self._player.setPosition(pos)

    def _on_state_changed(self, state):
        pass

    def _on_position(self, pos: int):
        self._progress.setValue(pos)
        self._time_lbl.setText(f"{self._ms_to_str(pos)} / {self._ms_to_str(self._player.duration())}")

    def _on_duration(self, dur: int):
        self._progress.setRange(0, dur)

    @staticmethod
    def _ms_to_str(ms: int) -> str:
        s = ms // 1000
        return f"{s // 60}:{s % 60:02d}"

    @staticmethod
    def _btn_style(color: str) -> str:
        return (
            f"QPushButton{{background:{BG_CARD}; color:{color}; border:1px solid {color};"
            f" border-radius:4px; padding:4px 10px;}}"
            f"QPushButton:hover{{background:{color}22;}}"
        )


# ---------------------------------------------------------------------------
# Video Tab
# ---------------------------------------------------------------------------

class _VideoTab(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._files: list[Path] = []

        self._player = QMediaPlayer()
        self._audio_out = QAudioOutput()
        self._player.setAudioOutput(self._audio_out)
        self._audio_out.setVolume(0.8)
        self._player.positionChanged.connect(self._on_position)
        self._player.durationChanged.connect(self._on_duration)

        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        ctrl = QHBoxLayout()
        btn_folder = QPushButton("📁 Open Folder")
        btn_folder.setStyleSheet(self._btn_style())
        btn_folder.clicked.connect(self._pick_folder)
        ctrl.addWidget(btn_folder)
        self._info = QLabel("No folder selected")
        self._info.setStyleSheet(f"color:{TEXT_DIM};")
        ctrl.addWidget(self._info)
        ctrl.addStretch()
        layout.addLayout(ctrl)

        # Split: list + player
        split = QHBoxLayout()

        self._list = QListWidget()
        self._list.setMaximumWidth(260)
        self._list.setStyleSheet(
            f"QListWidget{{background:{BG_CARD}; color:{TEXT_PRIMARY}; border:1px solid {BORDER};}}"
            f"QListWidget::item:selected{{background:{ACCENT_CYAN}20; color:{ACCENT_CYAN};}}"
        )
        self._list.itemDoubleClicked.connect(self._play_item)
        split.addWidget(self._list)

        right = QVBoxLayout()
        self._video_widget = QVideoWidget()
        self._video_widget.setStyleSheet("background:#000;")
        self._player.setVideoOutput(self._video_widget)
        right.addWidget(self._video_widget, 1)

        self._progress = QSlider(Qt.Horizontal)
        self._progress.sliderMoved.connect(lambda v: self._player.setPosition(v))
        right.addWidget(self._progress)

        self._time_lbl = QLabel("0:00 / 0:00")
        self._time_lbl.setStyleSheet(f"color:{TEXT_DIM}; font-size:11px;")
        right.addWidget(self._time_lbl)

        pb = QHBoxLayout()
        for label, fn in [
            ("▶ Play", self._play_pause),
            ("⏹ Stop", self._stop),
        ]:
            b = QPushButton(label)
            b.setStyleSheet(self._btn_style())
            b.clicked.connect(fn)
            pb.addWidget(b)
        pb.addStretch()
        right.addLayout(pb)

        self._meta = QLabel("")
        self._meta.setStyleSheet(f"color:{TEXT_SECONDARY}; font-size:11px;")
        right.addWidget(self._meta)

        split.addLayout(right, 1)
        layout.addLayout(split, 1)

    def _pick_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Select Video Folder")
        if not folder:
            return
        self._files = _scan_files(folder, VID_EXTS)
        self._list.clear()
        self._info.setText(f"{len(self._files)} video files found")
        for f in self._files:
            try:
                size = _human_size(f.stat().st_size)
            except Exception:
                size = "?"
            item = QListWidgetItem(f"🎬  {f.name}  ({size})")
            item.setData(Qt.UserRole, f)
            self._list.addItem(item)

    def _play_item(self, item: QListWidgetItem):
        f: Path = item.data(Qt.UserRole)
        self._player.setSource(QUrl.fromLocalFile(str(f)))
        self._player.play()
        try:
            self._meta.setText(f"Name: {f.name}  |  Size: {_human_size(f.stat().st_size)}")
        except Exception:
            pass

    def _play_pause(self):
        if self._player.playbackState() == QMediaPlayer.PlayingState:
            self._player.pause()
        else:
            self._player.play()

    def _stop(self):
        self._player.stop()

    def _on_position(self, pos: int):
        self._progress.setValue(pos)
        dur = self._player.duration()
        self._time_lbl.setText(f"{self._ms_to_str(pos)} / {self._ms_to_str(dur)}")

    def _on_duration(self, dur: int):
        self._progress.setRange(0, dur)

    @staticmethod
    def _ms_to_str(ms: int) -> str:
        s = ms // 1000
        return f"{s // 60}:{s % 60:02d}"

    @staticmethod
    def _btn_style() -> str:
        return (
            f"QPushButton{{background:{BG_CARD}; color:{ACCENT_CYAN}; border:1px solid {ACCENT_CYAN};"
            f" border-radius:4px; padding:4px 10px;}}"
            f"QPushButton:hover{{background:{ACCENT_CYAN}22;}}"
        )


# ---------------------------------------------------------------------------
# Main Widget
# ---------------------------------------------------------------------------

class MediaHubWidget(QWidget):
    """MEDIA HUB — local image, audio and video browser."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(10)

        title = QLabel("🎬 MEDIA HUB")
        title.setFont(QFont("Segoe UI", 15, QFont.Bold))
        title.setStyleSheet(f"color:{ACCENT_CYAN};")
        root.addWidget(title)

        note = QLabel("Local media only — no streaming. All playback stays on your device.")
        note.setStyleSheet(
            f"color:{TEXT_SECONDARY}; background:{BG_CARD}; border:1px solid {BORDER};"
            f" border-radius:4px; padding:6px;"
        )
        root.addWidget(note)

        self._tabs = QTabWidget()
        self._tabs.setStyleSheet(
            f"QTabWidget::pane{{background:{BG_PANEL}; border:1px solid {BORDER};}}"
            f"QTabBar::tab{{background:{BG_CARD}; color:{TEXT_SECONDARY}; padding:6px 18px; border:1px solid {BORDER};}}"
            f"QTabBar::tab:selected{{background:{BG_PANEL}; color:{ACCENT_CYAN}; border-bottom:2px solid {ACCENT_CYAN};}}"
        )

        self._tabs.addTab(_ImageTab(), "🖼 Images")
        self._tabs.addTab(_AudioTab(), "🎵 Audio")
        self._tabs.addTab(_VideoTab(), "🎬 Video")
        root.addWidget(self._tabs, 1)
