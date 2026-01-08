---
description: Load the latest handoff context from a previous session
---

Load and apply context from the previous session's handoff.

## Instructions

1. Look for the handoff file at `.claude/handoffs/latest.json` in the current project directory.

2. If it exists, read the entire file.

3. Parse the JSON and internalize:
   - **user_requests**: What the user was working on
   - **files_modified**: Which files were changed
   - **key_actions**: What tools were used
   - **last_assistant_context**: Where things left off
   - **project.git_branch**: Current branch
   - **project.has_uncommitted_changes**: Whether there are pending changes

4. Acknowledge to the user what you loaded:
   ```
   Loaded handoff from <timestamp>

   Previous session was working on:
   - <summarize user_requests>

   Files touched:
   - <list files_modified>

   Ready to continue. What would you like to do next?
   ```

5. If no handoff file exists, tell the user:
   ```
   No handoff found at .claude/handoffs/latest.json

   This means either:
   - This is a fresh project with no previous sessions
   - The previous session didn't trigger compaction
   - The handoff was manually deleted

   You can start fresh or run /handoff:handoff to create one manually.
   ```

6. After loading, you should have full context of what was being worked on and be ready to continue seamlessly.
