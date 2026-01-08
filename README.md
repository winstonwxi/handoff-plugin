# Handoff Plugin for Claude Code

Automatically captures conversation context to JSON before compaction, enabling seamless session transfers between Claude instances.

## The Problem

When Claude Code conversations get long, they get "compacted" - summarized to save context. This loses important details. You then have to manually re-explain context to continue your work.

## The Solution

This plugin automatically captures a structured JSON snapshot of your conversation **before** compaction happens. You can then start a fresh session and load that context instantly.

## Features

- **Automatic capture**: Runs before every compaction (manual or auto)
- **Structured JSON**: Optimized for Claude to understand, not humans to read
- **Manual trigger**: Use `/handoff` anytime to create a snapshot
- **Copy-paste continuation**: Get a ready-to-paste command for the next session

## Installation

### Option 1: Local Install

```bash
# Clone or copy the plugin
git clone https://github.com/wweijr/handoff-plugin.git ~/handoff-plugin

# Install to Claude Code
claude plugin install ~/handoff-plugin
```

### Option 2: From GitHub (once published)

```bash
claude plugin install handoff-plugin@wweijr
```

## Usage

### Automatic (Recommended)

Just work normally. When compaction triggers, the plugin automatically saves a handoff to:
```
<your-project>/.claude/handoffs/latest.json
```

### Manual

Run `/handoff` anytime to create a snapshot.

### Starting a New Session

When you start a fresh Claude session, paste:
```
Read /path/to/project/.claude/handoffs/latest.json then continue working on <task>
```

The plugin outputs this exact command for you.

## What Gets Captured

```json
{
  "handoff_version": "1.0",
  "created_at": "2025-01-06T...",
  "session_id": "abc123",
  "project": {
    "directory": "/path/to/project",
    "git_branch": "main",
    "has_uncommitted_changes": true
  },
  "conversation": {
    "user_requests": ["Build a login page", "Add validation"],
    "files_modified": ["src/Login.js", "src/Login.css"],
    "key_actions": [
      {"tool": "Write", "summary": "wrote src/Login.js"},
      {"tool": "Bash", "summary": "npm test"}
    ],
    "last_assistant_context": "I just finished..."
  },
  "instructions_for_next_session": "..."
}
```

## File Structure

```
handoff-plugin/
├── .claude-plugin/
│   └── plugin.json          # Plugin manifest
├── hooks/
│   └── hooks.json           # PreCompact hook config
├── scripts/
│   └── create-handoff.py    # Main capture script
├── commands/
│   └── handoff.md           # Manual /handoff command
└── README.md
```

## Requirements

- Python 3.8+
- Claude Code CLI

## How It Works

1. **PreCompact Hook**: Fires before any compaction (manual `/compact` or auto)
2. **Transcript Parsing**: Reads the JSONL conversation transcript
3. **Context Extraction**: Pulls out user requests, file changes, key actions
4. **JSON Output**: Saves structured handoff to `.claude/handoffs/`
5. **Continuation**: Fresh session reads the JSON and has full context

## Limitations

- Hooks cannot *prevent* compaction, only capture before it happens
- Transcript access depends on Claude Code's file permissions
- Very large conversations may be truncated

## License

MIT

## Contributing

Issues and PRs welcome at https://github.com/wweijr/handoff-plugin
