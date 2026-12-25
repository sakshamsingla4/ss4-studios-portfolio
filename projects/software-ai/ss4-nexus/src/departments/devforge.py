"""
SS4 NEXUS - DEVFORGE Department
Developer toolkit: JSON formatter, Base64, URL encoder, Hash generator, UUID, Regex,
Timestamp, Color converter, QR Code generator, JWT decoder.
"""

import json
import base64
import hashlib
import uuid
import re
import time
from urllib.parse import quote, unquote
from datetime import datetime
from io import BytesIO

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor, QPixmap, QImage
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QListWidget, QStackedWidget, QTextEdit, QLineEdit,
    QCheckBox, QFrame, QSplitter, QScrollArea, QGridLayout,
    QComboBox, QSizePolicy, QApplication
)

from src.core.constants import (
    COLOR_BG_DEEP, COLOR_BG_PANEL, COLOR_BG_CARD,
    COLOR_ACCENT_CYAN, COLOR_TEXT_PRIMARY, COLOR_TEXT_SECONDARY,
    COLOR_TEXT_DIM, COLOR_BORDER, COLOR_SUCCESS, COLOR_WARNING, COLOR_DANGER
)


CARD_STYLE = f"QFrame {{ background: {COLOR_BG_CARD}; border: 1px solid {COLOR_BORDER}; border-radius: 10px; }}"
BTN_STYLE = f"""
    QPushButton {{
        background: {COLOR_BG_PANEL}; border: 1px solid {COLOR_BORDER}; border-radius: 6px;
        color: {COLOR_TEXT_PRIMARY}; font-size: 11px; padding: 7px 16px;
    }}
    QPushButton:hover {{ border-color: {COLOR_ACCENT_CYAN}; color: {COLOR_ACCENT_CYAN}; }}
    QPushButton:pressed {{ background: {COLOR_BG_DEEP}; }}
"""
ACCENT_BTN_STYLE = f"""
    QPushButton {{
        background: {COLOR_ACCENT_CYAN}; border: none; border-radius: 6px;
        color: #000d1a; font-size: 11px; font-weight: 700; padding: 7px 16px;
    }}
    QPushButton:hover {{ background: #33ddff; }}
    QPushButton:pressed {{ background: #0099bb; }}
"""
INPUT_STYLE = f"""
    QLineEdit, QTextEdit {{
        background: {COLOR_BG_DEEP}; border: 1px solid {COLOR_BORDER}; border-radius: 6px;
        color: {COLOR_TEXT_PRIMARY}; font-size: 11px; padding: 6px 10px;
    }}
    QLineEdit:focus, QTextEdit:focus {{ border-color: {COLOR_ACCENT_CYAN}; }}
"""
LIST_STYLE = f"""
    QListWidget {{
        background: {COLOR_BG_PANEL}; border: 1px solid {COLOR_BORDER}; border-radius: 8px;
        color: {COLOR_TEXT_PRIMARY}; font-size: 12px; outline: none;
    }}
    QListWidget::item {{ padding: 10px 14px; border-bottom: 1px solid {COLOR_BORDER}; }}
    QListWidget::item:selected {{ background: #162540; color: {COLOR_ACCENT_CYAN}; border-left: 3px solid {COLOR_ACCENT_CYAN}; }}
    QListWidget::item:hover {{ background: #111e36; }}
"""


def _section_label(text: str) -> QLabel:
    lbl = QLabel(text.upper())
    lbl.setStyleSheet(f"color: {COLOR_ACCENT_CYAN}; font-weight: 700; font-size: 13px;")
    return lbl


def _btn(text: str, accent: bool = False) -> QPushButton:
    b = QPushButton(text)
    b.setStyleSheet(ACCENT_BTN_STYLE if accent else BTN_STYLE)
    b.setCursor(Qt.CursorShape.PointingHandCursor)
    return b


def _textarea(placeholder: str = "", mono: bool = True) -> QTextEdit:
    t = QTextEdit()
    t.setPlaceholderText(placeholder)
    t.setStyleSheet(INPUT_STYLE)
    if mono:
        t.setFont(QFont("Courier New", 10))
    return t


def _lineedit(placeholder: str = "") -> QLineEdit:
    e = QLineEdit()
    e.setPlaceholderText(placeholder)
    e.setStyleSheet(INPUT_STYLE)
    return e


# ---------------------------------------------------------------------------
# Tool Panels
# ---------------------------------------------------------------------------

class JsonTool(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addWidget(_section_label("JSON Formatter / Validator / Minifier"))
        self.inp = _textarea("Paste JSON here…")
        layout.addWidget(self.inp, 2)
        btns = QHBoxLayout()
        for label, fn in [("Format", self._format), ("Validate", self._validate), ("Minify", self._minify), ("Clear", self._clear)]:
            b = _btn(label, label in ("Format", "Validate"))
            b.clicked.connect(fn)
            btns.addWidget(b)
        layout.addLayout(btns)
        self.out = _textarea("Output…")
        self.out.setReadOnly(True)
        layout.addWidget(self.out, 2)

    def _format(self):
        try:
            parsed = json.loads(self.inp.toPlainText())
            self.out.setPlainText(json.dumps(parsed, indent=2, ensure_ascii=False))
        except json.JSONDecodeError as e:
            self.out.setPlainText(f"❌ Invalid JSON: {e}")

    def _validate(self):
        try:
            json.loads(self.inp.toPlainText())
            self.out.setPlainText("✅ Valid JSON")
        except json.JSONDecodeError as e:
            self.out.setPlainText(f"❌ Invalid JSON: {e}")

    def _minify(self):
        try:
            parsed = json.loads(self.inp.toPlainText())
            self.out.setPlainText(json.dumps(parsed, separators=(",", ":"), ensure_ascii=False))
        except json.JSONDecodeError as e:
            self.out.setPlainText(f"❌ Invalid JSON: {e}")

    def _clear(self):
        self.inp.clear()
        self.out.clear()


class Base64Tool(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addWidget(_section_label("Base64 Encoder / Decoder"))
        self.inp = _textarea("Input text or Base64…")
        layout.addWidget(self.inp, 1)
        btns = QHBoxLayout()
        for label, fn in [("Encode →", self._encode), ("← Decode", self._decode), ("Clear", self._clear)]:
            b = _btn(label, "Encode" in label or "Decode" in label)
            b.clicked.connect(fn)
            btns.addWidget(b)
        layout.addLayout(btns)
        self.out = _textarea("Output…")
        self.out.setReadOnly(True)
        layout.addWidget(self.out, 1)

    def _encode(self):
        try:
            self.out.setPlainText(base64.b64encode(self.inp.toPlainText().encode()).decode())
        except Exception as e:
            self.out.setPlainText(f"Error: {e}")

    def _decode(self):
        try:
            self.out.setPlainText(base64.b64decode(self.inp.toPlainText().strip()).decode("utf-8", errors="replace"))
        except Exception as e:
            self.out.setPlainText(f"Error: {e}")

    def _clear(self):
        self.inp.clear(); self.out.clear()


class UrlTool(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addWidget(_section_label("URL Encoder / Decoder"))
        self.inp = _textarea("Input URL or encoded string…")
        layout.addWidget(self.inp, 1)
        btns = QHBoxLayout()
        for label, fn in [("Encode →", self._encode), ("← Decode", self._decode), ("Clear", self._clear)]:
            b = _btn(label, "Encode" in label or "Decode" in label)
            b.clicked.connect(fn)
            btns.addWidget(b)
        layout.addLayout(btns)
        self.out = _textarea("Output…")
        self.out.setReadOnly(True)
        layout.addWidget(self.out, 1)

    def _encode(self):
        self.out.setPlainText(quote(self.inp.toPlainText(), safe=""))

    def _decode(self):
        self.out.setPlainText(unquote(self.inp.toPlainText()))

    def _clear(self):
        self.inp.clear(); self.out.clear()


class HashTool(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addWidget(_section_label("Hash Generator"))
        self.inp = _textarea("Input text to hash…")
        self.inp.setMaximumHeight(100)
        layout.addWidget(self.inp)

        algo_row = QHBoxLayout()
        self.checks: dict[str, QCheckBox] = {}
        for algo in ("MD5", "SHA1", "SHA256", "SHA512"):
            cb = QCheckBox(algo)
            cb.setChecked(True)
            cb.setStyleSheet(f"color: {COLOR_TEXT_PRIMARY}; font-size: 11px;")
            self.checks[algo] = cb
            algo_row.addWidget(cb)
        algo_row.addStretch()
        layout.addLayout(algo_row)

        gen_btn = _btn("Generate Hashes", accent=True)
        gen_btn.clicked.connect(self._generate)
        layout.addWidget(gen_btn)

        self.out = _textarea("Results…")
        self.out.setReadOnly(True)
        layout.addWidget(self.out, 1)

    def _generate(self):
        text = self.inp.toPlainText().encode("utf-8")
        lines = []
        algo_map = {"MD5": hashlib.md5, "SHA1": hashlib.sha1, "SHA256": hashlib.sha256, "SHA512": hashlib.sha512}
        for name, cb in self.checks.items():
            if cb.isChecked():
                h = algo_map[name](text).hexdigest()
                lines.append(f"{name}:    {h}")
        self.out.setPlainText("\n".join(lines) if lines else "Select at least one algorithm.")


class UUIDTool(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addWidget(_section_label("UUID v4 Generator"))

        count_row = QHBoxLayout()
        count_row.addWidget(QLabel("Count:"))
        self.count_edit = _lineedit("1")
        self.count_edit.setFixedWidth(80)
        gen_btn = _btn("Generate", accent=True)
        gen_btn.clicked.connect(self._generate)
        copy_btn = _btn("Copy All")
        copy_btn.clicked.connect(self._copy_all)
        clear_btn = _btn("Clear")
        clear_btn.clicked.connect(self._clear)
        count_row.addWidget(self.count_edit)
        count_row.addStretch()
        count_row.addWidget(gen_btn)
        count_row.addWidget(copy_btn)
        count_row.addWidget(clear_btn)
        layout.addLayout(count_row)

        self.out = _textarea("UUIDs will appear here…")
        self.out.setReadOnly(True)
        layout.addWidget(self.out, 1)

    def _generate(self):
        try:
            n = max(1, min(int(self.count_edit.text() or "1"), 500))
        except ValueError:
            n = 1
        ids = [str(uuid.uuid4()) for _ in range(n)]
        self.out.setPlainText("\n".join(ids))

    def _copy_all(self):
        QApplication.clipboard().setText(self.out.toPlainText())

    def _clear(self):
        self.out.clear()


class RegexTool(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addWidget(_section_label("Regex Tester"))

        self.pattern_edit = _lineedit("Enter regex pattern…")
        layout.addWidget(self.pattern_edit)

        flags_row = QHBoxLayout()
        self.flag_i = QCheckBox("Ignore Case")
        self.flag_m = QCheckBox("Multiline")
        self.flag_s = QCheckBox("Dotall")
        for cb in (self.flag_i, self.flag_m, self.flag_s):
            cb.setStyleSheet(f"color: {COLOR_TEXT_PRIMARY}; font-size: 11px;")
            flags_row.addWidget(cb)
        flags_row.addStretch()
        layout.addLayout(flags_row)

        self.test_str = _textarea("Test string…")
        layout.addWidget(self.test_str, 1)

        test_btn = _btn("Test", accent=True)
        test_btn.clicked.connect(self._test)
        layout.addWidget(test_btn)

        self.result = _textarea("Match results…")
        self.result.setReadOnly(True)
        layout.addWidget(self.result, 1)

        self.pattern_edit.textChanged.connect(self._test)
        self.test_str.textChanged.connect(self._test)

    def _test(self):
        pattern = self.pattern_edit.text()
        text = self.test_str.toPlainText()
        if not pattern:
            self.result.setPlainText("")
            return
        flags = 0
        if self.flag_i.isChecked():
            flags |= re.IGNORECASE
        if self.flag_m.isChecked():
            flags |= re.MULTILINE
        if self.flag_s.isChecked():
            flags |= re.DOTALL
        try:
            matches = list(re.finditer(pattern, text, flags))
            if not matches:
                self.result.setPlainText("No matches found.")
            else:
                lines = [f"Found {len(matches)} match(es):"]
                for i, m in enumerate(matches[:50], 1):
                    lines.append(f"  [{i}] pos={m.start()}-{m.end()}  value={repr(m.group())}")
                    if m.groups():
                        lines.append(f"       groups={m.groups()}")
                self.result.setPlainText("\n".join(lines))
        except re.error as e:
            self.result.setPlainText(f"❌ Regex error: {e}")


class TimestampTool(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addWidget(_section_label("Timestamp Converter"))

        frame = QFrame()
        frame.setStyleSheet(CARD_STYLE)
        fl = QVBoxLayout(frame)
        fl.setContentsMargins(14, 12, 14, 12)
        fl.setSpacing(10)

        fl.addWidget(QLabel("Unix Timestamp → Datetime"))
        ts_row = QHBoxLayout()
        self.ts_edit = _lineedit("Unix timestamp (seconds)…")
        convert_btn = _btn("Convert →", accent=True)
        now_btn = _btn("Now")
        now_btn.clicked.connect(lambda: self.ts_edit.setText(str(int(time.time()))))
        convert_btn.clicked.connect(self._ts_to_dt)
        ts_row.addWidget(self.ts_edit, 1)
        ts_row.addWidget(now_btn)
        ts_row.addWidget(convert_btn)
        fl.addLayout(ts_row)
        self.ts_result = QLabel("—")
        self.ts_result.setStyleSheet(f"color: {COLOR_ACCENT_CYAN}; font-size: 13px; font-weight: 600;")
        self.ts_result.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        fl.addWidget(self.ts_result)

        fl.addWidget(QLabel("Datetime → Unix Timestamp"))
        dt_row = QHBoxLayout()
        self.dt_edit = _lineedit("YYYY-MM-DD HH:MM:SS")
        dt_now_btn = _btn("Now")
        dt_now_btn.clicked.connect(lambda: self.dt_edit.setText(datetime.now().strftime("%Y-%m-%d %H:%M:%S")))
        dt_convert_btn = _btn("Convert →", accent=True)
        dt_convert_btn.clicked.connect(self._dt_to_ts)
        dt_row.addWidget(self.dt_edit, 1)
        dt_row.addWidget(dt_now_btn)
        dt_row.addWidget(dt_convert_btn)
        fl.addLayout(dt_row)
        self.dt_result = QLabel("—")
        self.dt_result.setStyleSheet(f"color: {COLOR_ACCENT_CYAN}; font-size: 13px; font-weight: 600;")
        self.dt_result.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        fl.addWidget(self.dt_result)

        layout.addWidget(frame)
        layout.addStretch()

    def _ts_to_dt(self):
        try:
            ts = float(self.ts_edit.text())
            dt = datetime.fromtimestamp(ts)
            self.ts_result.setText(f"{dt.strftime('%Y-%m-%d %H:%M:%S')}  (UTC: {datetime.utcfromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')})")
        except Exception as e:
            self.ts_result.setText(f"Error: {e}")

    def _dt_to_ts(self):
        try:
            dt = datetime.strptime(self.dt_edit.text().strip(), "%Y-%m-%d %H:%M:%S")
            self.dt_result.setText(str(int(dt.timestamp())))
        except Exception as e:
            self.dt_result.setText(f"Error: {e}")


class ColorTool(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addWidget(_section_label("Color Converter"))

        self.swatch = QLabel()
        self.swatch.setFixedSize(80, 80)
        self.swatch.setStyleSheet("background: #ffffff; border: 2px solid #1a2d4a; border-radius: 8px;")

        hex_lbl = QLabel("HEX:")
        hex_lbl.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 11px;")
        self.hex_edit = _lineedit("#ffffff")
        self.hex_edit.setFixedWidth(120)

        rgb_lbl = QLabel("RGB:")
        rgb_lbl.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 11px;")
        self.rgb_edit = _lineedit("255, 255, 255")
        self.rgb_edit.setFixedWidth(160)

        hsl_lbl = QLabel("HSL:")
        hsl_lbl.setStyleSheet(f"color: {COLOR_TEXT_SECONDARY}; font-size: 11px;")
        self.hsl_lbl_val = QLabel("H:0 S:0% L:100%")
        self.hsl_lbl_val.setStyleSheet(f"color: {COLOR_TEXT_PRIMARY}; font-size: 11px;")

        convert_btn = _btn("Convert", accent=True)
        convert_btn.clicked.connect(self._convert)

        grid = QGridLayout()
        grid.setSpacing(10)
        grid.addWidget(self.swatch, 0, 0, 2, 1)
        grid.addWidget(hex_lbl, 0, 1)
        grid.addWidget(self.hex_edit, 0, 2)
        grid.addWidget(rgb_lbl, 1, 1)
        grid.addWidget(self.rgb_edit, 1, 2)
        grid.addWidget(hsl_lbl, 0, 3)
        grid.addWidget(self.hsl_lbl_val, 0, 4)
        grid.addWidget(convert_btn, 1, 3, 1, 2)

        layout.addLayout(grid)
        layout.addStretch()

    def _convert(self):
        hex_val = self.hex_edit.text().strip().lstrip("#")
        try:
            r, g, b = int(hex_val[0:2], 16), int(hex_val[2:4], 16), int(hex_val[4:6], 16)
        except Exception:
            try:
                parts = [x.strip() for x in self.rgb_edit.text().split(",")]
                r, g, b = int(parts[0]), int(parts[1]), int(parts[2])
            except Exception:
                return

        self.hex_edit.setText(f"#{r:02x}{g:02x}{b:02x}")
        self.rgb_edit.setText(f"{r}, {g}, {b}")
        self.swatch.setStyleSheet(f"background: rgb({r},{g},{b}); border: 2px solid #1a2d4a; border-radius: 8px;")
        # HSL
        rf, gf, bf = r / 255, g / 255, b / 255
        mx, mn = max(rf, gf, bf), min(rf, gf, bf)
        l = (mx + mn) / 2
        if mx == mn:
            h = s = 0.0
        else:
            d = mx - mn
            s = d / (2 - mx - mn) if l > 0.5 else d / (mx + mn)
            if mx == rf:
                h = (gf - bf) / d + (6 if gf < bf else 0)
            elif mx == gf:
                h = (bf - rf) / d + 2
            else:
                h = (rf - gf) / d + 4
            h /= 6
        self.hsl_lbl_val.setText(f"H:{h * 360:.0f}° S:{s * 100:.0f}% L:{l * 100:.0f}%")


class QRCodeTool(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addWidget(_section_label("QR Code Generator"))

        self.text_edit = _lineedit("Enter text or URL to encode…")
        layout.addWidget(self.text_edit)

        gen_btn = _btn("Generate QR Code", accent=True)
        gen_btn.clicked.connect(self._generate)
        layout.addWidget(gen_btn)

        self.qr_label = QLabel("QR code will appear here")
        self.qr_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.qr_label.setStyleSheet(f"color: {COLOR_TEXT_DIM}; font-size: 12px; background: {COLOR_BG_CARD}; border: 1px solid {COLOR_BORDER}; border-radius: 8px;")
        self.qr_label.setMinimumSize(280, 280)
        layout.addWidget(self.qr_label, 1)
        layout.addStretch()

    def _generate(self):
        text = self.text_edit.text().strip()
        if not text:
            self.qr_label.setText("Please enter text first.")
            return
        try:
            import qrcode
            img = qrcode.make(text)
            buf = BytesIO()
            img.save(buf, "PNG")
            data = buf.getvalue()
            pixmap = QPixmap()
            pixmap.loadFromData(data)
            self.qr_label.setPixmap(pixmap.scaled(260, 260, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation))
            self.qr_label.setText("")
        except ImportError:
            self.qr_label.setText("❌ 'qrcode' library not installed.\nRun: pip install qrcode[pil]")
        except Exception as e:
            self.qr_label.setText(f"Error: {e}")


class JWTTool(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(10)
        layout.addWidget(_section_label("JWT Decoder (Local — No Network)"))

        notice = QLabel("⚠ This tool only decodes JWT tokens locally. It does NOT verify signatures. Never paste sensitive tokens into third-party tools.")
        notice.setStyleSheet(f"color: {COLOR_WARNING}; font-size: 10px; background: #2a1800; border: 1px solid {COLOR_WARNING}; border-radius: 5px; padding: 6px;")
        notice.setWordWrap(True)
        layout.addWidget(notice)

        self.token_edit = _textarea("Paste JWT token here…")
        self.token_edit.setMaximumHeight(80)
        layout.addWidget(self.token_edit)

        decode_btn = _btn("Decode", accent=True)
        decode_btn.clicked.connect(self._decode)
        clear_btn = _btn("Clear")
        clear_btn.clicked.connect(lambda: (self.token_edit.clear(), self.header_out.clear(), self.payload_out.clear()))
        btn_row = QHBoxLayout()
        btn_row.addWidget(decode_btn)
        btn_row.addWidget(clear_btn)
        btn_row.addStretch()
        layout.addLayout(btn_row)

        layout.addWidget(QLabel("Header:"))
        self.header_out = _textarea("Header JSON…")
        self.header_out.setReadOnly(True)
        self.header_out.setMaximumHeight(100)
        layout.addWidget(self.header_out)

        layout.addWidget(QLabel("Payload:"))
        self.payload_out = _textarea("Payload JSON…")
        self.payload_out.setReadOnly(True)
        layout.addWidget(self.payload_out, 1)

    def _decode(self):
        token = self.token_edit.toPlainText().strip()
        try:
            parts = token.split(".")
            if len(parts) < 2:
                raise ValueError("Not a valid JWT (need at least 2 parts separated by '.')")

            def _decode_part(part: str) -> str:
                pad = len(part) % 4
                if pad:
                    part += "=" * (4 - pad)
                raw = base64.urlsafe_b64decode(part)
                return json.dumps(json.loads(raw.decode("utf-8")), indent=2)

            self.header_out.setPlainText(_decode_part(parts[0]))
            self.payload_out.setPlainText(_decode_part(parts[1]))
        except Exception as e:
            self.header_out.setPlainText(f"Error: {e}")
            self.payload_out.clear()


# ---------------------------------------------------------------------------

class DevForgeWidget(QWidget):
    """
    DEVFORGE - Developer toolkit with 10 essential tools.
    JSON formatter, Base64, URL encoder, Hash generator, UUID, Regex tester,
    Timestamp converter, Color converter, QR Code generator, JWT decoder.
    """

    TOOLS = [
        ("{ }  JSON Formatter", JsonTool),
        ("B64  Base64 Encoder", Base64Tool),
        ("🔗  URL Encoder", UrlTool),
        ("#  Hash Generator", HashTool),
        ("⬡  UUID Generator", UUIDTool),
        (".*  Regex Tester", RegexTool),
        ("⏱  Timestamp", TimestampTool),
        ("🎨  Color Converter", ColorTool),
        ("▣  QR Code", QRCodeTool),
        ("🔑  JWT Decoder", JWTTool),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._setup_ui()

    def _setup_ui(self):
        self.setStyleSheet(f"background: {COLOR_BG_DEEP}; color: {COLOR_TEXT_PRIMARY};")
        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Sidebar
        sidebar = QWidget()
        sidebar.setFixedWidth(190)
        sidebar.setStyleSheet(f"background: {COLOR_BG_PANEL}; border-right: 1px solid {COLOR_BORDER};")
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(0, 16, 0, 16)
        sb_layout.setSpacing(0)

        header = QLabel("  DEVFORGE")
        header.setStyleSheet(f"color: {COLOR_ACCENT_CYAN}; font-weight: 700; font-size: 13px; padding: 0 0 12px 12px;")
        sb_layout.addWidget(header)

        self.tool_list = QListWidget()
        self.tool_list.setStyleSheet(LIST_STYLE)
        self.tool_list.setFrameShape(QFrame.Shape.NoFrame)
        for name, _ in self.TOOLS:
            self.tool_list.addItem(name)
        self.tool_list.currentRowChanged.connect(self._switch_tool)
        sb_layout.addWidget(self.tool_list, 1)

        # Stack
        self.stack = QStackedWidget()
        self.stack.setStyleSheet(f"background: {COLOR_BG_DEEP};")
        for _, cls in self.TOOLS:
            self.stack.addWidget(cls())

        root.addWidget(sidebar)
        root.addWidget(self.stack, 1)

        self.tool_list.setCurrentRow(0)

    def _switch_tool(self, idx: int):
        if 0 <= idx < self.stack.count():
            self.stack.setCurrentIndex(idx)

    def refresh(self):
        pass
