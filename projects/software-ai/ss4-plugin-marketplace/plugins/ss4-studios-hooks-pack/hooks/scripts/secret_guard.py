import json
import re
import sys

# Patterns for hardcoded credentials (e.g., Google AI / Gemini keys, bearer tokens)
SECRET_PATTERNS = [
    r"AIza[0-9A-Za-z\-_]{35}",
    r"sk-[A-Za-z0-9]{20,}",
    r"(?i)(api_key|secret_key|password)\s*=\s*[\'\"][A-Za-z0-9_\-]{16,}[\'\"]"
]

def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        sys.exit(0)

    tool_input = payload.get("tool_input", {})
    file_path = str(tool_input.get("file_path", ""))
    content = str(tool_input.get("content", "")) + "\n" + str(tool_input.get("new_string", ""))

    # Allow .env.example or .env files
    if file_path.endswith(".env") or file_path.endswith(".env.example"):
        sys.exit(0)

    for pattern in SECRET_PATTERNS:
        if re.search(pattern, content):
            sys.stderr.write(
                "SS4 Studios Security Hook Blocked Write: Hardcoded API key or secret detected. "
                "Move credentials into a .env file and load them via environment variables."
            )
            sys.exit(2)  # Exit code 2 blocks the tool call in Claude Code

    sys.exit(0)

if __name__ == "__main__":
    main()
