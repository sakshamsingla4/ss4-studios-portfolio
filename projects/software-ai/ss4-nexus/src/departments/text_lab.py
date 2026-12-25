"""
SS4 NEXUS - TEXT LAB Department
Rich text analysis and manipulation workspace.
"""

import re
import string

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QFont
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QFrame, QHBoxLayout, QLabel,
    QLineEdit, QMessageBox, QPushButton, QScrollArea,
    QSplitter, QTextEdit, QVBoxLayout, QWidget,
)

from src.core.constants import *


def _word_count(text: str) -> int:
    return len(text.split()) if text.strip() else 0


def _sentence_count(text: str) -> int:
    return max(len(re.findall(r"[.!?]+", text)), 1 if text.strip() else 0)


def _paragraph_count(text: str) -> int:
    return len([p for p in text.split("\n\n") if p.strip()])


def _unique_words(text: str) -> int:
    words = re.findall(r"\b\w+\b", text.lower())
    return len(set(words))


def _alternating(text: str) -> str:
    result = []
    idx = 0
    for ch in text:
        if ch.isalpha():
            result.append(ch.upper() if idx % 2 == 0 else ch.lower())
            idx += 1
        else:
            result.append(ch)
    return "".join(result)


def _sentence_case(text: str) -> str:
    sentences = re.split(r"([.!?]\s*)", text)
    out = []
    for s in sentences:
        if re.match(r"[.!?]\s*", s):
            out.append(s)
        else:
            out.append(s[:1].upper() + s[1:].lower() if s else s)
    return "".join(out)


# ---------------------------------------------------------------------------
# Markdown Preview (simple HTML render)
# ---------------------------------------------------------------------------

class _MarkdownPreview(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setStyleSheet(
            f"background:{BG_CARD}; color:{TEXT_PRIMARY}; border:1px solid {BORDER};"
        )

    def render(self, md_text: str):
        """Very basic Markdown → HTML conversion for preview."""
        lines = md_text.split("\n")
        html_parts = []
        for line in lines:
            if line.startswith("### "):
                html_parts.append(f"<h3>{line[4:]}</h3>")
            elif line.startswith("## "):
                html_parts.append(f"<h2>{line[3:]}</h2>")
            elif line.startswith("# "):
                html_parts.append(f"<h1>{line[2:]}</h1>")
            elif line.startswith("**") and line.endswith("**"):
                html_parts.append(f"<b>{line[2:-2]}</b>")
            elif line.startswith("- ") or line.startswith("* "):
                html_parts.append(f"<li>{line[2:]}</li>")
            elif line.strip() == "":
                html_parts.append("<br>")
            else:
                # Inline bold
                line = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", line)
                # Inline italic
                line = re.sub(r"\*(.+?)\*", r"<i>\1</i>", line)
                # Inline code
                line = re.sub(r"`(.+?)`", r"<code>\1</code>", line)
                html_parts.append(f"<p>{line}</p>")
        self.setHtml(
            f"<html><body style='background:{BG_CARD}; color:{TEXT_PRIMARY}; font-family:Segoe UI;'>"
            + "".join(html_parts) + "</body></html>"
        )


# ---------------------------------------------------------------------------
# Main Widget
# ---------------------------------------------------------------------------

class TextLabWidget(QWidget):
    """TEXT LAB — text statistics, transformations and markdown preview."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._original: str = ""  # for undo

        self._build_ui()

        self._update_timer = QTimer(singleShot=True)
        self._update_timer.timeout.connect(self._update_stats)
        self._editor.textChanged.connect(self._schedule_update)

    # ------------------------------------------------------------------
    # UI
    # ------------------------------------------------------------------

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(8)

        # Header
        hdr = QHBoxLayout()
        title = QLabel("📝 TEXT LAB")
        title.setFont(QFont("Segoe UI", 15, QFont.Bold))
        title.setStyleSheet(f"color:{ACCENT_CYAN};")
        hdr.addWidget(title)
        hdr.addStretch()

        self._md_toggle = QCheckBox("Markdown Preview")
        self._md_toggle.setStyleSheet(f"color:{TEXT_SECONDARY};")
        self._md_toggle.stateChanged.connect(self._toggle_md)
        hdr.addWidget(self._md_toggle)

        btn_undo = QPushButton("↩ Restore Original")
        btn_undo.setStyleSheet(self._btn_style(WARNING))
        btn_undo.clicked.connect(self._undo)
        hdr.addWidget(btn_undo)

        root.addLayout(hdr)

        # Main splitter
        self._splitter = QSplitter(Qt.Horizontal)

        # Editor
        self._editor = QTextEdit()
        self._editor.setPlaceholderText("Type or paste text here…")
        self._editor.setStyleSheet(
            f"background:{BG_CARD}; color:{TEXT_PRIMARY}; border:1px solid {BORDER};"
            f" font-family:Consolas, monospace; font-size:13px;"
        )
        self._splitter.addWidget(self._editor)

        # Right panel
        right = QWidget()
        right.setStyleSheet(f"background:{BG_PANEL};")
        right_layout = QVBoxLayout(right)
        right_layout.setSpacing(6)

        # Stats
        stats_lbl = QLabel("STATISTICS")
        stats_lbl.setStyleSheet(f"color:{ACCENT_CYAN}; font-weight:bold; font-size:12px;")
        right_layout.addWidget(stats_lbl)

        self._stats_labels: dict[str, QLabel] = {}
        for key in ["Words", "Characters", "Chars (no spaces)", "Sentences",
                    "Paragraphs", "Lines", "Unique Words", "Reading Time"]:
            row = QHBoxLayout()
            k_lbl = QLabel(key + ":")
            k_lbl.setStyleSheet(f"color:{TEXT_SECONDARY}; font-size:12px;")
            row.addWidget(k_lbl)
            v_lbl = QLabel("0")
            v_lbl.setStyleSheet(f"color:{TEXT_PRIMARY}; font-weight:bold; font-size:12px;")
            v_lbl.setAlignment(Qt.AlignRight)
            row.addWidget(v_lbl)
            right_layout.addLayout(row)
            self._stats_labels[key] = v_lbl

        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet(f"color:{BORDER};")
        right_layout.addWidget(sep)

        # Case converters
        case_lbl = QLabel("CASE CONVERTERS")
        case_lbl.setStyleSheet(f"color:{ACCENT_CYAN}; font-weight:bold; font-size:12px;")
        right_layout.addWidget(case_lbl)

        for label, fn in [
            ("UPPER CASE",   self._to_upper),
            ("lower case",   self._to_lower),
            ("Title Case",   self._to_title),
            ("Sentence case",self._to_sentence),
            ("aLtErNaTiNg",  self._to_alt),
        ]:
            b = QPushButton(label)
            b.setStyleSheet(self._btn_style(ACCENT_CYAN))
            b.clicked.connect(fn)
            right_layout.addWidget(b)

        sep2 = QFrame()
        sep2.setFrameShape(QFrame.HLine)
        sep2.setStyleSheet(f"color:{BORDER};")
        right_layout.addWidget(sep2)

        # Clean tools
        clean_lbl = QLabel("CLEAN TOOLS")
        clean_lbl.setStyleSheet(f"color:{ACCENT_CYAN}; font-weight:bold; font-size:12px;")
        right_layout.addWidget(clean_lbl)

        for label, fn in [
            ("Remove Duplicate Lines", self._remove_dupes),
            ("Sort Lines A→Z",         self._sort_az),
            ("Sort Lines Z→A",         self._sort_za),
            ("Remove Blank Lines",     self._remove_blanks),
            ("Trim Whitespace",        self._trim_ws),
        ]:
            b = QPushButton(label)
            b.setStyleSheet(self._btn_style(TEXT_SECONDARY))
            b.clicked.connect(fn)
            right_layout.addWidget(b)

        sep3 = QFrame()
        sep3.setFrameShape(QFrame.HLine)
        sep3.setStyleSheet(f"color:{BORDER};")
        right_layout.addWidget(sep3)

        # Find & Replace
        fr_lbl = QLabel("FIND & REPLACE")
        fr_lbl.setStyleSheet(f"color:{ACCENT_CYAN}; font-weight:bold; font-size:12px;")
        right_layout.addWidget(fr_lbl)

        self._find_input = QLineEdit(placeholderText="Find…")
        self._find_input.setStyleSheet(self._input_style())
        right_layout.addWidget(self._find_input)

        self._replace_input = QLineEdit(placeholderText="Replace with…")
        self._replace_input.setStyleSheet(self._input_style())
        right_layout.addWidget(self._replace_input)

        btn_replace = QPushButton("Replace All")
        btn_replace.setStyleSheet(self._btn_style(ACCENT_CYAN))
        btn_replace.clicked.connect(self._find_replace)
        right_layout.addWidget(btn_replace)

        sep4 = QFrame()
        sep4.setFrameShape(QFrame.HLine)
        sep4.setStyleSheet(f"color:{BORDER};")
        right_layout.addWidget(sep4)

        # Encode/Decode
        enc_lbl = QLabel("ENCODE / DECODE")
        enc_lbl.setStyleSheet(f"color:{ACCENT_CYAN}; font-weight:bold; font-size:12px;")
        right_layout.addWidget(enc_lbl)

        for label, fn in [
            ("ROT13",        self._rot13),
            ("Reverse Text", self._reverse),
        ]:
            b = QPushButton(label)
            b.setStyleSheet(self._btn_style(TEXT_SECONDARY))
            b.clicked.connect(fn)
            right_layout.addWidget(b)

        right_layout.addStretch()

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setWidget(right)
        scroll.setStyleSheet("border:none;")
        scroll.setMinimumWidth(240)
        scroll.setMaximumWidth(300)
        self._splitter.addWidget(scroll)

        # Markdown preview panel (hidden initially)
        self._md_preview = _MarkdownPreview()
        self._md_preview.setVisible(False)
        self._splitter.addWidget(self._md_preview)

        self._splitter.setSizes([600, 280, 0])
        root.addWidget(self._splitter, 1)

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------

    def _schedule_update(self):
        self._update_timer.start(300)

    def _update_stats(self):
        text = self._editor.toPlainText()
        words = _word_count(text)
        chars = len(text)
        chars_ns = len(text.replace(" ", "").replace("\n", ""))
        sents = _sentence_count(text)
        paras = _paragraph_count(text)
        lines = text.count("\n") + (1 if text else 0)
        unique = _unique_words(text)
        read_secs = int(words / 200 * 60)
        read_str = f"{read_secs // 60}m {read_secs % 60}s" if read_secs >= 60 else f"{read_secs}s"

        self._stats_labels["Words"].setText(str(words))
        self._stats_labels["Characters"].setText(str(chars))
        self._stats_labels["Chars (no spaces)"].setText(str(chars_ns))
        self._stats_labels["Sentences"].setText(str(sents))
        self._stats_labels["Paragraphs"].setText(str(paras))
        self._stats_labels["Lines"].setText(str(lines))
        self._stats_labels["Unique Words"].setText(str(unique))
        self._stats_labels["Reading Time"].setText(read_str)

        if self._md_toggle.isChecked():
            self._md_preview.render(text)

    def _toggle_md(self, state: int):
        on = state == Qt.Checked
        self._md_preview.setVisible(on)
        if on:
            sizes = self._splitter.sizes()
            total = sum(sizes)
            self._splitter.setSizes([total // 2 - 150, 280, total // 2 - 130])
            self._md_preview.render(self._editor.toPlainText())
        else:
            sizes = self._splitter.sizes()
            total = sum(sizes)
            self._splitter.setSizes([total - 280, 280, 0])

    # ------------------------------------------------------------------
    # Transformations
    # ------------------------------------------------------------------

    def _save_original(self):
        if not self._original:
            self._original = self._editor.toPlainText()

    def _set_text(self, text: str):
        self._save_original()
        self._editor.blockSignals(True)
        self._editor.setPlainText(text)
        self._editor.blockSignals(False)
        self._update_stats()

    def _get_text(self) -> str:
        return self._editor.toPlainText()

    def _undo(self):
        if self._original:
            self._editor.setPlainText(self._original)
            self._original = ""

    def _to_upper(self):   self._set_text(self._get_text().upper())
    def _to_lower(self):   self._set_text(self._get_text().lower())
    def _to_title(self):   self._set_text(self._get_text().title())
    def _to_sentence(self):self._set_text(_sentence_case(self._get_text()))
    def _to_alt(self):     self._set_text(_alternating(self._get_text()))

    def _remove_dupes(self):
        lines = self._get_text().splitlines()
        seen, result = set(), []
        for l in lines:
            if l not in seen:
                seen.add(l)
                result.append(l)
        self._set_text("\n".join(result))

    def _sort_az(self):
        lines = sorted(self._get_text().splitlines())
        self._set_text("\n".join(lines))

    def _sort_za(self):
        lines = sorted(self._get_text().splitlines(), reverse=True)
        self._set_text("\n".join(lines))

    def _remove_blanks(self):
        lines = [l for l in self._get_text().splitlines() if l.strip()]
        self._set_text("\n".join(lines))

    def _trim_ws(self):
        lines = [l.strip() for l in self._get_text().splitlines()]
        self._set_text("\n".join(lines))

    def _find_replace(self):
        find = self._find_input.text()
        replace = self._replace_input.text()
        if not find:
            return
        new_text = self._get_text().replace(find, replace)
        self._set_text(new_text)

    def _rot13(self):
        self._set_text(self._get_text().translate(str.maketrans(
            "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz",
            "NOPQRSTUVWXYZABCDEFGHIJKLMnopqrstuvwxyzabcdefghijklm"
        )))

    def _reverse(self):
        self._set_text(self._get_text()[::-1])

    # ------------------------------------------------------------------
    # Style helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _btn_style(color: str) -> str:
        return (
            f"QPushButton{{background:{BG_CARD}; color:{color}; border:1px solid {color};"
            f" border-radius:4px; padding:3px 8px; font-size:12px; text-align:left;}}"
            f"QPushButton:hover{{background:{color}22;}}"
        )

    @staticmethod
    def _input_style() -> str:
        return (
            f"QLineEdit{{background:{BG_CARD}; color:{TEXT_PRIMARY}; border:1px solid {BORDER};"
            f" border-radius:4px; padding:3px;}}"
        )
