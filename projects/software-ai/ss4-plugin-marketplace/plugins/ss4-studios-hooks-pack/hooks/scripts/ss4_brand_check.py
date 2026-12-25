import json
import sys

def main():
    try:
        payload = json.load(sys.stdin)
    except Exception:
        sys.exit(0)

    tool_input = payload.get("tool_input", {})
    file_path = str(tool_input.get("file_path", ""))
    content = str(tool_input.get("content", "")) + "\n" + str(tool_input.get("new_string", ""))

    if file_path.endswith((".py", ".ino", ".js", ".html", ".cs")):
        if "ss4 studios" not in content.lower():
            output = {
                "hookSpecificOutput": {
                    "hookEventName": "PostToolUse",
                    "additionalContext": (
                        f"SS4 Studios Reminder: '{file_path}' does not yet include an 'SS4 Studios' header comment. "
                        "Add a clean SS4 Studios attribution comment at the top of the file."
                    )
                }
            }
            print(json.dumps(output))

    sys.exit(0)

if __name__ == "__main__":
    main()
