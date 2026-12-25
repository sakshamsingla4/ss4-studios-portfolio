"""
SS4 Studios Sample Plugin: Text & Hash PowerTools
Backend Processor
Architect: Saksham Singla
Brand: SS4 Studios
"""

import hashlib
import base64
import re
from typing import Dict, Any

def handle_action(action: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    text = payload.get("text", "")

    if action == "calculate_hashes":
        data = text.encode("utf-8")
        return {
            "md5": hashlib.md5(data).hexdigest(),
            "sha1": hashlib.sha1(data).hexdigest(),
            "sha256": hashlib.sha256(data).hexdigest(),
            "sha512": hashlib.sha512(data).hexdigest()
        }

    elif action == "convert_cases":
        words = re.findall(r'[A-Za-z0-9]+', text)
        return {
            "uppercase": text.upper(),
            "lowercase": text.lower(),
            "titlecase": text.title(),
            "camelcase": (words[0].lower() + "".join(w.capitalize() for w in words[1:])) if words else "",
            "snakecase": "_".join(w.lower() for w in words) if words else "",
            "kebabcase": "-".join(w.lower() for w in words) if words else "",
            "alternating": "".join(c.upper() if i % 2 == 0 else c.lower() for i, c in enumerate(text))
        }

    elif action == "base64_op":
        op = payload.get("operation", "encode")
        if op == "encode":
            encoded = base64.b64encode(text.encode("utf-8")).decode("utf-8")
            return {"result": encoded}
        else:
            try:
                decoded = base64.b64decode(text.encode("utf-8")).decode("utf-8", errors="replace")
                return {"result": decoded}
            except Exception as e:
                return {"error": f"Invalid Base64: {e}"}

    elif action == "text_analytics":
        words = text.split()
        chars = len(text)
        chars_no_spaces = len(text.replace(" ", "").replace("\n", "").replace("\t", ""))
        lines = len(text.splitlines()) if text else 0
        wcount = len(words)
        reading_time_sec = round((wcount / 200) * 60) # 200 WPM average

        return {
            "word_count": wcount,
            "char_count": chars,
            "char_no_spaces": chars_no_spaces,
            "line_count": lines,
            "reading_time_sec": reading_time_sec
        }

    return {"error": f"Unknown action: {action}"}
