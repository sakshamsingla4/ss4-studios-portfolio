"""
SS4 NEXUS - Splash / Startup Screen
Futuristic animated boot sequence.
"""

import sys
import math
from PySide6.QtWidgets import QWidget, QVBoxLayout, QLabel, QProgressBar, QApplication
from PySide6.QtCore import Qt, QTimer, QPropertyAnimation, QEasingCurve, QRect, QThread, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QFont, QFontDatabase, QLinearGradient, QBrush

from src.core.constants import *


class SplashScreen(QWidget):
    finished = Signal()

    def __init__(self):
        super().__init__()
        self._progress = 0
        self._angle = 0
        self._alpha = 0
        self._init_messages = [
            "Initializing core systems...",
            "Loading database engine...",
            "Calibrating interface modules...",
            "Starting system monitors...",
            "Preparing department registry...",
            "Activating security layer...",
            "Loading user preferences...",
            "Finalizing startup sequence...",
            "NEXUS ONLINE",
        ]
        self._msg_index = 0
        self._setup_ui()
        self._start_animation()

    def _setup_ui(self):
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setFixedSize(680, 420)
        self._center_on_screen()

    def _center_on_screen(self):
        screen = QApplication.primaryScreen().geometry()
        self.move(
            (screen.width() - self.width()) // 2,
            (screen.height() - self.height()) // 2
        )

    def _start_animation(self):
        # Fade-in timer
        self._fade_timer = QTimer(self)
        self._fade_timer.timeout.connect(self._do_fade)
        self._fade_timer.start(16)

        # Rotation / orbit timer
        self._rot_timer = QTimer(self)
        self._rot_timer.timeout.connect(self._do_rotate)
        self._rot_timer.start(16)

        # Progress timer
        self._prog_timer = QTimer(self)
        self._prog_timer.timeout.connect(self._do_progress)
        self._prog_timer.start(80)

    def _do_fade(self):
        if self._alpha < 255:
            self._alpha = min(255, self._alpha + 8)
            self.update()
        else:
            self._fade_timer.stop()

    def _do_rotate(self):
        self._angle = (self._angle + 1.5) % 360
        self.update()

    def _do_progress(self):
        if self._progress < 100:
            self._progress += 1.4
            if self._progress > 100:
                self._progress = 100

            # Advance message
            msg_at = int((self._progress / 100) * (len(self._init_messages) - 1))
            if msg_at != self._msg_index:
                self._msg_index = msg_at
            self.update()
        else:
            self._prog_timer.stop()
            QTimer.singleShot(600, self._complete)

    def _complete(self):
        self._rot_timer.stop()
        # Fade out
        self._fadeout_alpha = 255
        self._fadeout_timer = QTimer(self)
        self._fadeout_timer.timeout.connect(self._do_fadeout)
        self._fadeout_timer.start(16)

    def _do_fadeout(self):
        self._fadeout_alpha -= 12
        if self._fadeout_alpha <= 0:
            self._fadeout_timer.stop()
            self.close()
            self.finished.emit()
        else:
            self.setWindowOpacity(self._fadeout_alpha / 255)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setOpacity(self._alpha / 255)

        w, h = self.width(), self.height()
        cx, cy = w // 2, h // 2

        # Background
        bg_grad = QLinearGradient(0, 0, 0, h)
        bg_grad.setColorAt(0, QColor("#080d1a"))
        bg_grad.setColorAt(1, QColor("#0a1428"))
        p.setBrush(QBrush(bg_grad))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(0, 0, w, h, 16, 16)

        # Outer glow border
        pen = QPen(QColor("#00d4ff44"), 1)
        p.setPen(pen)
        p.drawRoundedRect(1, 1, w - 2, h - 2, 15, 15)
        pen.setColor(QColor("#00d4ff22"))
        pen.setWidth(3)
        p.setPen(pen)
        p.drawRoundedRect(3, 3, w - 6, h - 6, 14, 14)

        # Orbiting ring
        ring_r = 95
        pen = QPen(QColor("#00d4ff33"), 1)
        p.setPen(pen)
        p.drawEllipse(cx - ring_r, cy - 60 - ring_r, ring_r * 2, ring_r * 2)

        # Spinning dots on ring
        for i in range(8):
            a = math.radians(self._angle + i * 45)
            dx = cx + ring_r * math.cos(a)
            dy = (cy - 60) + ring_r * math.sin(a)
            size = 3 if i % 2 == 0 else 2
            alpha_v = 200 if i % 2 == 0 else 100
            p.setBrush(QBrush(QColor(0, 212, 255, alpha_v)))
            p.setPen(Qt.NoPen)
            p.drawEllipse(int(dx) - size, int(dy) - size, size * 2, size * 2)

        # Inner hexagon
        hex_r = 42
        hex_pts = []
        for i in range(6):
            a = math.radians(i * 60 - 30 + self._angle * 0.3)
            hex_pts.append((cx + hex_r * math.cos(a), (cy - 60) + hex_r * math.sin(a)))
        pen = QPen(QColor("#00d4ff88"), 1.5)
        p.setPen(pen)
        p.setBrush(QBrush(QColor("#00d4ff11")))
        from PySide6.QtGui import QPolygonF
        from PySide6.QtCore import QPointF
        poly = QPolygonF([QPointF(x, y) for x, y in hex_pts])
        p.drawPolygon(poly)

        # SS4 center icon
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(QColor("#00d4ff22")))
        p.drawEllipse(cx - 24, (cy - 60) - 24, 48, 48)
        font = QFont("Segoe UI", 16, QFont.Bold)
        p.setFont(font)
        p.setPen(QColor("#00d4ff"))
        p.drawText(QRect(cx - 24, (cy - 60) - 24, 48, 48), Qt.AlignCenter, "⬡")

        # Studio name
        font = QFont("Segoe UI", 10, QFont.Normal)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 4)
        p.setFont(font)
        p.setPen(QColor("#7a9abf"))
        p.drawText(QRect(0, cy + 50, w, 24), Qt.AlignCenter, "SS4 STUDIOS  ·  PRESENTS")

        # Product name
        font = QFont("Segoe UI", 38, QFont.Bold)
        p.setFont(font)
        grad = QLinearGradient(cx - 100, 0, cx + 100, 0)
        grad.setColorAt(0, QColor("#00d4ff"))
        grad.setColorAt(1, QColor("#0099ff"))
        p.setPen(QColor("#00d4ff"))
        p.drawText(QRect(0, cy + 76, w, 56), Qt.AlignCenter, "SS4 NEXUS")

        # Tagline
        font = QFont("Segoe UI", 10)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 2)
        p.setFont(font)
        p.setPen(QColor("#3d5a7a"))
        p.drawText(QRect(0, cy + 134, w, 24), Qt.AlignCenter, "ONE SYSTEM.  INFINITE POSSIBILITIES.")

        # Progress bar background
        bar_x, bar_y, bar_w, bar_h = 60, cy + 170, w - 120, 4
        p.setBrush(QBrush(QColor("#1a2d4a")))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(bar_x, bar_y, bar_w, bar_h, 2, 2)

        # Progress bar fill
        fill_w = int((self._progress / 100) * bar_w)
        bar_grad = QLinearGradient(bar_x, 0, bar_x + bar_w, 0)
        bar_grad.setColorAt(0, QColor("#00d4ff88"))
        bar_grad.setColorAt(1, QColor("#00d4ff"))
        p.setBrush(QBrush(bar_grad))
        p.drawRoundedRect(bar_x, bar_y, fill_w, bar_h, 2, 2)

        # Glow at progress tip
        if fill_w > 4:
            p.setBrush(QBrush(QColor("#00d4ff66")))
            p.drawEllipse(bar_x + fill_w - 4, bar_y - 2, 8, 8)

        # Init message
        font = QFont("Segoe UI", 9)
        p.setFont(font)
        p.setPen(QColor("#3d5a7a"))
        msg = self._init_messages[self._msg_index]
        p.drawText(QRect(0, cy + 185, w, 20), Qt.AlignCenter, msg)

        # Version
        font = QFont("Segoe UI", 8)
        p.setFont(font)
        p.setPen(QColor("#1a2d4a"))
        p.drawText(QRect(w - 100, h - 24, 90, 16), Qt.AlignRight, f"v{APP_VERSION}")

        p.end()
