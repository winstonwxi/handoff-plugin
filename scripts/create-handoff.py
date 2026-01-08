#!/usr/bin/env python3
"""
Handoff Plugin - PreCompact Hook
Captures conversation context to JSON before compaction occurs.
"""

import json
import sys
import os
import re
from datetime import datetime
from pathlib import Path
from typing import Any


def extract_tool_calls(message: dict) -> list[dict]:
    """Extract tool calls from an assistant message."""
    tools = []
    content = message.get("content", [])
    if isinstance(content, list):
        for item in content:
            if isinstance(item, dict) and item.get("type") == "tool_use":
                tools.append({
                    "tool": item.get("name", "unknown"),
                    "input_summary": summarize_tool_input(item.get("name"), item.get("input", {}))
                })
    return tools


def summarize_tool_input(tool_name: str, input_data: dict) -> str:
    """Create a brief summary of tool input."""
    if tool_name == "Read":
        return input_data.get("file_path", "unknown file")
    elif tool_name == "Write":
        return f"wrote {input_data.get('file_path', 'unknown')}"
    elif tool_name == "Edit":
        return f"edited {input_data.get('file_path', 'unknown')}"
    elif tool_name == "Bash":
        cmd = input_data.get("command", "")
        return cmd[:80] + "..." if len(cmd) > 80 else cmd
    elif tool_name == "Grep":
        return f"searched for '{input_data.get('pattern', '')}'"
    elif tool_name == "Glob":
        return f"glob '{input_data.get('pattern', '')}'"
    elif tool_name == "Task":
        return f"spawned {input_data.get('subagent_type', 'agent')}"
    else:
        return str(input_data)[:100]


def extract_text_content(message: dict) -> str:
    """Extract text content from a message."""
    content = message.get("content", "")
    if isinstance(content, str):
        return content
    elif isinstance(content, list):
        texts = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                texts.append(item.get("text", ""))
            elif isinstance(item, str):
                texts.append(item)
        return "\n".join(texts)
    return ""


def extract_files_modified(messages: list[dict]) -> list[str]:
    """Extract list of files that were written or edited."""
    files = set()
    for msg in messages:
        if msg.get("role") == "assistant":
            content = msg.get("content", [])
            if isinstance(content, list):
                for item in content:
                    if isinstance(item, dict) and item.get("type") == "tool_use":
                        tool = item.get("name", "")
                        input_data = item.get("input", {})
                        if tool in ("Write", "Edit"):
                            file_path = input_data.get("file_path", "")
                            if file_path:
                                files.add(file_path)
    return sorted(list(files))


def summarize_user_requests(messages: list[dict]) -> list[str]:
    """Extract user requests/questions."""
    requests = []
    for msg in messages:
        if msg.get("role") == "user":
            text = extract_text_content(msg)
            # Skip system messages and very short messages
            if text and len(text) > 10 and not text.startswith("<system"):
                # Truncate long messages
                summary = text[:500] + "..." if len(text) > 500 else text
                # Clean up any XML-like system tags
                summary = re.sub(r'<system-reminder>.*?</system-reminder>', '', summary, flags=re.DOTALL)
                summary = summary.strip()
                if summary:
                    requests.append(summary)
    return requests


def extract_key_actions(messages: list[dict]) -> list[dict]:
    """Extract key actions taken by the assistant."""
    actions = []
    for msg in messages:
        if msg.get("role") == "assistant":
            tools = extract_tool_calls(msg)
            for tool in tools:
                if tool["tool"] in ("Write", "Edit", "Bash", "Task"):
                    actions.append(tool)
    # Deduplicate and limit
    seen = set()
    unique_actions = []
    for action in actions:
        key = f"{action['tool']}:{action['input_summary']}"
        if key not in seen:
            seen.add(key)
            unique_actions.append(action)
    return unique_actions[-50:]  # Last 50 unique actions


def get_last_assistant_summary(messages: list[dict]) -> str:
    """Get a summary of the last assistant message."""
    for msg in reversed(messages):
        if msg.get("role") == "assistant":
            text = extract_text_content(msg)
            if text and len(text) > 20:
                return text[:1000] + "..." if len(text) > 1000 else text
    return ""


def parse_transcript(transcript_path: str) -> list[dict]:
    """Parse JSONL transcript file."""
    messages = []
    try:
        with open(transcript_path, 'r') as f:
            for line in f:
                line = line.strip()
                if line:
                    try:
                        messages.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
    except Exception as e:
        print(f"Warning: Could not read transcript: {e}", file=sys.stderr)
    return messages


def get_project_dir() -> str:
    """Get the current project directory."""
    return os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())


def get_git_info(project_dir: str) -> dict:
    """Get current git branch and status."""
    import subprocess
    git_info = {"branch": "unknown", "has_changes": False}
    try:
        result = subprocess.run(
            ["git", "branch", "--show-current"],
            cwd=project_dir,
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            git_info["branch"] = result.stdout.strip()

        result = subprocess.run(
            ["git", "status", "--porcelain"],
            cwd=project_dir,
            capture_output=True,
            text=True,
            timeout=5
        )
        if result.returncode == 0:
            git_info["has_changes"] = bool(result.stdout.strip())
    except Exception:
        pass
    return git_info


def create_handoff(hook_input: dict) -> dict:
    """Create the handoff JSON document."""
    session_id = hook_input.get("session_id", "unknown")
    transcript_path = hook_input.get("transcript_path", "")
    trigger = hook_input.get("trigger", "unknown")
    project_dir = get_project_dir()

    # Parse transcript
    messages = parse_transcript(transcript_path) if transcript_path else []

    # Get git info
    git_info = get_git_info(project_dir)

    # Build handoff document
    handoff = {
        "handoff_version": "1.0",
        "created_at": datetime.now().isoformat(),
        "session_id": session_id,
        "compaction_trigger": trigger,
        "project": {
            "directory": project_dir,
            "git_branch": git_info["branch"],
            "has_uncommitted_changes": git_info["has_changes"]
        },
        "conversation": {
            "total_messages": len(messages),
            "user_requests": summarize_user_requests(messages),
            "files_modified": extract_files_modified(messages),
            "key_actions": extract_key_actions(messages),
            "last_assistant_context": get_last_assistant_summary(messages)
        },
        "instructions_for_next_session": (
            "This handoff was auto-generated before conversation compaction. "
            "Review the user_requests to understand what was being worked on. "
            "Check files_modified for recent changes. "
            "The key_actions show what tools were used. "
            "Continue from where the previous session left off."
        )
    }

    return handoff


def save_handoff(handoff: dict, project_dir: str) -> str:
    """Save handoff to project directory."""
    # Create .claude/handoffs directory if it doesn't exist
    handoff_dir = Path(project_dir) / ".claude" / "handoffs"
    handoff_dir.mkdir(parents=True, exist_ok=True)

    # Generate filename with timestamp
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    session_id = handoff.get("session_id", "unknown")[:8]
    filename = f"handoff-{timestamp}-{session_id}.json"
    filepath = handoff_dir / filename

    # Also maintain a "latest" symlink/copy
    latest_path = handoff_dir / "latest.json"

    # Write the handoff
    with open(filepath, 'w') as f:
        json.dump(handoff, f, indent=2)

    # Update latest
    with open(latest_path, 'w') as f:
        json.dump(handoff, f, indent=2)

    return str(filepath)


def main():
    try:
        # Read hook input from stdin
        hook_input = json.load(sys.stdin)
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON input: {e}", file=sys.stderr)
        sys.exit(1)

    # Create handoff document
    handoff = create_handoff(hook_input)

    # Save to project
    project_dir = get_project_dir()
    saved_path = save_handoff(handoff, project_dir)

    # Log to stderr (shown to user)
    print(f"Handoff saved to: {saved_path}", file=sys.stderr)

    # Output success response
    output = {
        "handoff_created": True,
        "path": saved_path,
        "session_id": handoff.get("session_id"),
        "files_captured": len(handoff["conversation"]["files_modified"]),
        "actions_captured": len(handoff["conversation"]["key_actions"])
    }

    print(json.dumps(output))
    sys.exit(0)


if __name__ == "__main__":
    main()
