---
description: Create a session handoff document for continuity between Claude sessions
---

Create a comprehensive handoff document for this session. This captures everything needed for a fresh Claude instance to continue this work seamlessly.

## Instructions

1. First, check if `.claude/handoffs/latest.json` exists and read it to understand any previous context.

2. Analyze the current session deeply:
   - What was the user's actual intent (the "why", not just the "what")?
   - What implicit knowledge exists that isn't in the code?
   - What debugging paths are dead ends that should NOT be retried?
   - What decisions were made and why?

3. Create a handoff JSON document with this structure:

```json
{
  "handoff_version": "1.0",
  "created_at": "<ISO timestamp>",
  "session_id": "<current session>",
  "trigger": "manual",
  "project": {
    "directory": "<absolute path>",
    "git_branch": "<current branch>",
    "has_uncommitted_changes": true/false
  },
  "task_context": {
    "goal": "<What the user actually wanted to accomplish>",
    "status": "in_progress|blocked|completed|partially_complete",
    "scope_remaining": "<What percentage or description of work remains>"
  },
  "conversation": {
    "user_requests": ["<List of things the user asked for>"],
    "files_modified": ["<List of files changed this session>"],
    "key_actions": [
      {"tool": "Write", "summary": "<what was written>"},
      {"tool": "Edit", "summary": "<what was edited>"}
    ],
    "what_failed": [
      {
        "approach": "<What was attempted>",
        "why_failed": "<Root cause>",
        "do_not_retry": true
      }
    ]
  },
  "blockers": [
    {
      "description": "<What's blocking>",
      "error": "<Exact error if any>",
      "attempted_solutions": ["<What was tried>"]
    }
  ],
  "next_steps": [
    "<Priority-ordered, specific, executable action 1>",
    "<Action 2>",
    "<Action 3>"
  ],
  "critical_context": {
    "credentials": "<Any test accounts, API keys mentioned>",
    "quirks": "<Non-obvious behaviors, workarounds>",
    "user_preferences": "<How the user wants things done>",
    "useful_commands": ["<Commands for testing, building>"]
  },
  "instructions_for_next_session": "<Specific instructions for the next Claude instance>"
}
```

4. Save this to `.claude/handoffs/latest.json` (overwrite if exists)

5. Also save a timestamped copy to `.claude/handoffs/handoff-<YYYYMMDD-HHMMSS>.json`

6. Output a copy-paste block for the user:

```
Read <PROJECT_PATH>/.claude/handoffs/latest.json then <FIRST_NEXT_STEP_AS_IMPERATIVE>
```

The imperative should be specific enough that a fresh Claude knows exactly what to do.
