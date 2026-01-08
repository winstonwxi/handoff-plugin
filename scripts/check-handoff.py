#!/usr/bin/env python3
"""
Handoff Plugin - SessionStart Hook
Checks for existing handoff and reminds user to load it.
"""

import json
import sys
import os
from pathlib import Path
from datetime import datetime


def get_project_dir() -> str:
    """Get the current project directory."""
    return os.environ.get("CLAUDE_PROJECT_DIR", os.getcwd())


def check_for_handoff():
    """Check if a handoff file exists and return info about it."""
    project_dir = get_project_dir()
    handoff_path = Path(project_dir) / ".claude" / "handoffs" / "latest.json"

    if not handoff_path.exists():
        return None

    try:
        with open(handoff_path, 'r') as f:
            handoff = json.load(f)

        # Get key info
        created_at = handoff.get("created_at", "unknown")
        session_id = handoff.get("session_id", "unknown")[:8]
        user_requests = handoff.get("conversation", {}).get("user_requests", [])
        files_modified = handoff.get("conversation", {}).get("files_modified", [])

        # Format time nicely
        try:
            dt = datetime.fromisoformat(created_at)
            time_str = dt.strftime("%Y-%m-%d %H:%M")
        except:
            time_str = created_at

        return {
            "path": str(handoff_path),
            "created_at": time_str,
            "session_id": session_id,
            "request_count": len(user_requests),
            "files_count": len(files_modified),
            "last_request": user_requests[-1][:100] if user_requests else None
        }
    except Exception as e:
        return None


def main():
    # Read hook input (required but we don't need it)
    try:
        hook_input = json.load(sys.stdin)
    except:
        hook_input = {}

    handoff_info = check_for_handoff()

    if handoff_info:
        # Print reminder to stderr (shown to user)
        print("\n" + "="*50, file=sys.stderr)
        print("HANDOFF FOUND", file=sys.stderr)
        print("="*50, file=sys.stderr)
        print(f"From: {handoff_info['created_at']}", file=sys.stderr)
        print(f"Requests captured: {handoff_info['request_count']}", file=sys.stderr)
        print(f"Files modified: {handoff_info['files_count']}", file=sys.stderr)
        if handoff_info['last_request']:
            print(f"Last task: {handoff_info['last_request'][:80]}...", file=sys.stderr)
        print("-"*50, file=sys.stderr)
        print("To load context, run: /handoff:load", file=sys.stderr)
        print("="*50 + "\n", file=sys.stderr)

    # Output success
    print(json.dumps({"handoff_exists": handoff_info is not None}))
    sys.exit(0)


if __name__ == "__main__":
    main()
