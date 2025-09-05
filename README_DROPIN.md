# CodeCompanion Drop-In (v0.1)

This folder (`cc_dropin/`) and launcher (`./cc.sh`) let you drag-and-drop a **self-contained** CodeCompanion helper into **any** Replit project.

## What it does
- Prints a TODO checklist **in the shell** and keeps it **in-repo** at `CC_TODO.md`.
- Generates a compact repo snapshot at `PROJECT_DIGEST.md`.
- Persists state at `.cc/state.json`.

## Quick start (existing repo)
    ./cc.sh                      # run scan + digest + todo
    python -m cc_dropin --list   # show tasks
    python -m cc_dropin --add "My next task"
    python -m cc_dropin --done <task-id>

## Quick start (drag & drop)
1. Upload `codecompanion-dropin-*.tgz` to the project root (Replit file pane).
2. In the Shell:
    tar -xzf codecompanion-dropin-*.tgz
    ./cc.sh

## CLI reference
- `./cc.sh` — full pass (scan → digest → todo)
- `python -m cc_dropin --list` — list tasks
- `python -m cc_dropin --add "Title"` — add a task
- `python -m cc_dropin --done <id>` — mark a task done

## Notes
- Safe-by-default: ignores venvs/caches. No project imports.
- Easy to remove: delete `cc_dropin/`, `cc.sh`, `.cc/`, `CC_TODO.md`, `PROJECT_DIGEST.md`.
- Versioned: tagged releases `dropin-v0.x` for easy reuse.
