import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import asyncio
import os
import json
import time
import typer
import re
import subprocess
import importlib
import tempfile
from typing import Optional, List, Dict, Any, Tuple
from importlib import import_module
import os, sys
from cc_cli.chat_ui import run_chat

# Existing helpers
from services.real_models import real_e2e
from storage.runs import init, save_run
from codecompanion.engine import apply_patch
from cc_utils.diff_generator import generate_unified_diff

app = typer.Typer(help="CodeCompanion CLI")


# -----------------------------
# Utility
# -----------------------------


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip()).strip("-").lower()
    return s or f"cc-{int(time.time())}"


def create_rollback_tag(prefix: str):
    """Create a rollback tag with timestamp if git is available."""
    try:
        ts = time.strftime("%Y%m%d-%H%M%S")
        tag = f"cc_rp_{prefix}_{ts}"
        subprocess.run(["git", "add", "-A"], check=False)
        subprocess.run(
            ["git", "commit", "-m", f"checkpoint before {prefix}"], check=False
        )
        subprocess.run(["git", "tag", "-f", tag], check=False)
        return tag
    except Exception:
        return None


def _read_text(p: Path) -> str:
    return p.read_text(encoding="utf-8") if p.exists() else ""


def _read_json(p: Path) -> Any:
    return json.loads(_read_text(p)) if p.exists() else None


def _write_text(p: Path, text: str):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8")


def _load_agent_mapping() -> Tuple[Dict[str, str], List[str]]:
    pack_path = Path(".cc/agent_pack.json")
    if not pack_path.exists():
        typer.echo("No .cc/agent_pack.json found.")
        raise typer.Exit(1)
    data = json.loads(pack_path.read_text())
    return data.get("agents", {}), data.get("order", [])


# -----------------------------
# Basic commands
# -----------------------------


@app.command()
def check():
    """Print model key availability."""
    ok = {
        "claude": bool(os.getenv("ANTHROPIC_API_KEY")),
        "gpt4": bool(os.getenv("OPENAI_API_KEY")),
        "gemini": bool(os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")),
    }
    typer.echo(json.dumps(ok, indent=2))


@app.command()
def ping():
    """Fast health check for latency testing."""
    start = time.time()
    typer.echo("pong")
    duration = time.time() - start
    typer.echo(f"response_time: {duration:.4f}s", err=True)


# -----------------------------
# Run markdown/python agents
# -----------------------------


def _run_markdown_agent(agent_name: str, agent_file: str):
    """Read an .md prompt and run via real_e2e."""
    prompt_text = Path(agent_file).read_text(encoding="utf-8")

    async def go():
        return await real_e2e(prompt_text)

    res = asyncio.run(go())
    for art in res.get("artifacts", []):
        typer.echo(f"\n--- {art['type'].upper()} ---\n")
        typer.echo(art.get("content") or "")
    return res


def _run_python_agent(module_path: str, class_name: str, question: Optional[str]):
    """Import a python agent class and call process_request()."""
    mod = importlib.import_module(module_path)
    Cls = getattr(mod, class_name)
    agent = Cls()
    req = (
        question
        or "Project Manager: assess current task, gather opinions, decide next action."
    )
    result = agent.process_request(req, context={})
    content = result.get("content", "")
    typer.echo("\n--- AGENT OUTPUT ---\n")
    typer.echo(content)
    if "opinions" in result:
        typer.echo("\n--- RAW OPINIONS ---\n")
        typer.echo(json.dumps(result["opinions"], indent=2))
    artifacts = [{"type": "pm_decision", "content": content}]
    return {"run_id": f"PM-{int(time.time())}", "artifacts": artifacts}


@app.command()
def run(
    agent: str,
    question: Optional[str] = typer.Option(
        None, "--question", "-q", help="Optional question/task to pass to the agent"
    ),
):
    """
    Run a CodeCompanion agent by name.
    Supports:
      - Markdown agents: map to .cc/agents/<name>.md
      - Python agents:   map value 'python:<module>:<Class>'
    """
    tag = create_rollback_tag(agent)
    if tag:
        typer.echo(f"💾 Created rollback tag: {tag}")

    agents, order = _load_agent_mapping()

    if agent not in agents and agent not in order:
        typer.echo(f"Unknown agent: {agent}")
        typer.echo("Available agents: " + ", ".join(order))
        raise typer.Exit(1)

    agent_map_value = agents.get(agent)
    if not agent_map_value:
        typer.echo(f"No mapping found for agent {agent}")
        raise typer.Exit(1)

    typer.echo(f"▶ Running agent: {agent} ({agent_map_value})")

    if agent_map_value.endswith(".md"):
        res = _run_markdown_agent(agent, agent_map_value)
    elif agent_map_value.startswith("python:"):
        try:
            _, module_path, class_name = agent_map_value.split(":", 2)
        except ValueError:
            typer.echo("Invalid python agent mapping. Use 'python:<module>:<Class>'")
            raise typer.Exit(1)
        res = _run_python_agent(module_path, class_name, question)
    else:
        typer.echo("Unrecognized agent mapping type.")
        raise typer.Exit(1)

    run_id = res["run_id"]
    init()
    try:
        save_run(run_id, agent, res["artifacts"])
    except Exception as e:
        typer.echo(f"warn: db save failed: {e}")

    typer.echo(f"\n✅ Agent {agent} finished (run_id={run_id})")


# -----------------------------
# Multi-LLM calls (for debate/PM synthesis if needed)
# -----------------------------


def _call_openai(messages: List[Dict[str, str]]) -> str:
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("Missing OPENAI_API_KEY")
    try:
        from openai import OpenAI

        client = OpenAI(api_key=key)
        resp = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=messages,
            temperature=0.2,
        )
        return resp.choices[0].message.content
    except Exception:
        import openai

        openai.api_key = key
        resp = openai.ChatCompletion.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4"),
            messages=messages,
            temperature=0.2,
        )
        return resp["choices"][0]["message"]["content"]


def _call_anthropic(messages: List[Dict[str, str]]) -> str:
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("Missing ANTHROPIC_API_KEY")
    from anthropic import Anthropic

    client = Anthropic(api_key=key)

    sys_msg = ""
    user_parts: List[Dict[str, Any]] = []
    for m in messages:
        if m["role"] == "system":
            sys_msg += m["content"] + "\n"
        else:
            user_parts.append({"type": "text", "text": m["content"]})

    resp = client.messages.create(
        model=os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest"),
        system=sys_msg or None,
        max_tokens=1200,
        temperature=0.2,
        messages=[{"role": "user", "content": user_parts}],
    )
    return "".join(getattr(block, "text", "") for block in resp.content)


def _call_gemini(messages: List[Dict[str, str]]) -> str:
    key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("Missing GOOGLE_API_KEY or GEMINI_API_KEY")
    import google.generativeai as genai

    genai.configure(api_key=key)
    model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-pro-latest")
    sys_texts = [m["content"] for m in messages if m["role"] == "system"]
    user_texts = [m["content"] for m in messages if m["role"] == "user"] + [
        m["content"] for m in messages if m["role"] == "assistant"
    ]
    prompt = "\n".join(sys_texts + user_texts)
    model = genai.GenerativeModel(model_name)
    resp = model.generate_content(prompt)
    if hasattr(resp, "text") and resp.text:
        return resp.text
    if resp and getattr(resp, "candidates", None):
        for cand in resp.candidates:
            if cand.content and cand.content.parts:
                return "".join(getattr(p, "text", "") for p in cand.content.parts)
    return ""


# -----------------------------
# Monitor helpers (Plan Sentry + Safety Guard)
# -----------------------------


def _monitor_prompt_from_file(
    agent_path: Path, plan: Dict[str, Any], proposal: str
) -> str:
    header = _read_text(agent_path)
    plan_json = json.dumps(plan or {}, indent=2)
    body = f"{header}\n\n---\nPLAN:\n{plan_json}\n\nPROPOSAL:\n{proposal}\n---\n"
    return body


async def _run_monitor(
    agent_path: Path, plan: Dict[str, Any], proposal: str
) -> Dict[str, Any]:
    """
    Calls real_e2e with the monitor prompt and returns a parsed dict:
    { 'verdict': 'APPROVE'|'REJECT', 'reasons': [..], 'suggested': '...' }
    """
    prompt = _monitor_prompt_from_file(agent_path, plan, proposal)
    res = await real_e2e(prompt)
    text = ""
    for art in res.get("artifacts", []):
        if art.get("type", "").lower() in {
            "codedoc",
            "specdoc",
            "designdoc",
            "evalreport",
        }:
            # Monitors should output plain text; but capture any content
            text += (art.get("content") or "") + "\n"
    # Fallback: if no artifacts matched, try a generic 'content' on first artifact
    if not text and res.get("artifacts"):
        text = res["artifacts"][0].get("content") or ""

    parsed = {
        "verdict": "REJECT",
        "reasons": ["Unparseable monitor output"],
        "suggested": "Escalate to Project Manager",
    }
    try:
        # Expected strict format:
        # VERDICT: APPROVE | REJECT
        # REASONS:
        # - ...
        # - ...
        # SUGGESTED_NEXT_STEP:
        # - ...
        verdict_match = re.search(
            r"^\s*VERDICT:\s*(APPROVE|REJECT)\s*$", text, re.MULTILINE | re.IGNORECASE
        )
        reasons_block = re.search(
            r"REASONS:\s*(.*?)\n\s*SUGGESTED_NEXT_STEP:",
            text,
            re.DOTALL | re.IGNORECASE,
        )
        suggested_block = re.search(
            r"SUGGESTED_NEXT_STEP:\s*(.*)$", text, re.DOTALL | re.IGNORECASE
        )

        if verdict_match:
            parsed["verdict"] = verdict_match.group(1).upper()
        if reasons_block:
            bullets = re.findall(r"^\s*-\s+(.*)$", reasons_block.group(1), re.MULTILINE)
            parsed["reasons"] = [b.strip() for b in bullets if b.strip()]
        if suggested_block:
            # allow either a single bullet or lines
            bullets = re.findall(
                r"^\s*-\s+(.*)$", suggested_block.group(1), re.MULTILINE
            )
            parsed["suggested"] = (
                "\n".join([b.strip() for b in bullets])
                if bullets
                else suggested_block.group(1).strip()
            )
    except Exception:
        pass

    return parsed


async def _gate_patch_with_monitors(patch_text: str) -> Dict[str, Any]:
    """
    Run Plan Sentry and Safety Guard. If either REJECTS, return details.
    """
    plan = _read_json(Path(".cc/plan/current.json")) or {}
    plan_sentry_path = Path(".cc/agents/plan_sentry.md")
    safety_guard_path = Path(".cc/agents/safety_guard.md")

    if not plan_sentry_path.exists() or not safety_guard_path.exists():
        return {"ok": False, "reason": "Missing monitor agent files", "results": []}

    sentry_res, guard_res = await asyncio.gather(
        _run_monitor(plan_sentry_path, plan, patch_text),
        _run_monitor(safety_guard_path, {"stack": "Python/JS web app"}, patch_text),
    )

    decisions = []
    for label, r in (("Plan Sentry", sentry_res), ("Safety Guard", guard_res)):
        decisions.append({"agent": label, **r})

    any_reject = any(d["verdict"] != "APPROVE" for d in decisions)
    return {"ok": not any_reject, "results": decisions}


# -----------------------------
# Debate (kept simple; you already tested advanced pm_synth)
# -----------------------------


@app.command()
def debate(
    question: str = typer.Option(
        ..., "--question", "-q", help="The decision question to debate"
    ),
):
    """Run a multi-LLM debate (Claude + GPT-4 + Gemini) and save a report."""
    tag = create_rollback_tag("debate")
    if tag:
        typer.echo(f"💾 Created rollback tag: {tag}")

    voices = [
        (
            "claude-sonnet",
            "Claude Analyzer",
            "You are Claude Analyzer. Focus on UX guidelines, trade-offs, and clear specs.",
        ),
        (
            "gpt-4",
            "GPT-4 Fixer",
            "You are GPT-4 Fixer. Focus on implementation details, migration impact, and code risks.",
        ),
        (
            "gemini-pro",
            "Gemini EnvDoctor",
            "You are Gemini EnvDoctor. Focus on ecosystem norms, device constraints, and best practices.",
        ),
    ]

    def _llm_call(model: str, messages: List[Dict[str, str]]) -> str:
        m = model.lower().strip()
        if "gpt" in m or "openai" in m:
            return _call_openai(messages)
        if "claude" in m or "anthropic" in m or "sonnet" in m:
            return _call_anthropic(messages)
        if "gemini" in m or "google" in m:
            return _call_gemini(messages)
        raise RuntimeError(f"Unknown model key: {model}")

    opinions: Dict[str, str] = {}
    for model, label, sys_prompt in voices:
        messages = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": question},
        ]
        try:
            text = _llm_call(model, messages)
            if not text or not text.strip():
                text = f"{label} unavailable (empty)."
        except Exception as e:
            text = f"{label} unavailable ({e})."
        opinions[label] = text

    # Simple PM synthesis (you already built pm_synth before; keeping minimal here)
    decision = "See Agent Opinions for debate details.\n\n"
    decision += "Recommendation: choose the option with lower implementation risk if benefits are similar."

    typer.echo("\n--- AGENT OPINIONS ---\n")
    for k, v in opinions.items():
        typer.echo(f"{k}:\n{v}\n")

    typer.echo("\n--- PM DECISION ---\n")
    typer.echo(decision)

    artifacts = [
        {"type": "agent_opinions", "content": json.dumps(opinions, indent=2)},
        {"type": "pm_decision", "content": decision},
    ]
    run_id = f"DEBATE-{int(time.time())}"
    init()
    try:
        save_run(run_id, "debate", artifacts)
    except Exception as e:
        typer.echo(f"warn: db save failed: {e}")

    report_dir = Path("output/decisions")
    report_dir.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%d-%H%M%S")
    fname = report_dir / f"{slugify(question)[:60]}-{run_id}-{ts}.md"
    _write_text(
        fname, json.dumps({"opinions": opinions, "decision": decision}, indent=2)
    )
    typer.echo(f"\n📝 Saved report: {fname}")
    typer.echo(f"\n✅ Debate finished (run_id={run_id})")


# -----------------------------
# Apply (NOW GUARDED BY MONITORS)
# -----------------------------


def _apply_patch_text(patch_text: str) -> None:
    """
    Try to apply a unified diff. Prefer git apply; fall back to patch.
    """
    with tempfile.NamedTemporaryFile("w+", delete=False, suffix=".diff") as tmp:
        tmp.write(patch_text)
        tmp_path = tmp.name

    # Try git apply
    first = subprocess.run(
        ["git", "apply", "--whitespace=nowarn", "--reject", tmp_path],
        capture_output=True,
        text=True,
    )
    if first.returncode == 0:
        return

    # Fallback to patch(1)
    with open(tmp_path, "rb") as f:
        second = subprocess.run(
            [
                "patch",
                "-p0",
                "-s",
                "-N",
                "-r",
                os.path.join(tempfile.gettempdir(), "cc_apply.rej"),
            ],
            input=f.read(),
            capture_output=True,
        )
    if second.returncode != 0:
        err = (
            (first.stderr or "")
            + "\n"
            + (second.stderr.decode("utf-8", errors="ignore") if second.stderr else "")
        )
        raise RuntimeError(f"Patch failed:\n{err}")


@app.command("apply")
def apply_patch(
    file: Optional[str] = typer.Option(
        None, "--file", "-f", help="Path to a .diff file (if omitted, read from stdin)"
    ),
):
    """
    Apply a unified diff produced by agents (supports added/modified files).
    NOW GUARDED: Plan Sentry + Safety Guard must APPROVE first.
    Examples:
      ./cc apply -f PATCH.diff
      cat PATCH.diff | ./cc apply
    """
    tag = create_rollback_tag("apply")
    if tag:
        typer.echo(f"💾 Created rollback tag: {tag}")

    if file:
        patch_text = Path(file).read_text(encoding="utf-8")
    else:
        typer.echo("Reading patch from stdin... (Ctrl-D to end)")
        patch_text = sys.stdin.read()

    if not patch_text.strip():
        typer.echo("No patch content provided.")
        raise typer.Exit(1)

    # Gate with monitors
    typer.echo("🔎 Running monitors (Plan Sentry + Safety Guard)...")
    try:
        results = asyncio.run(_gate_patch_with_monitors(patch_text))
    except Exception as e:
        typer.echo(f"Monitor error: {e}")
        raise typer.Exit(1)

    # Print monitor verdicts
    for r in results.get("results", []):
        typer.echo(f"\n[{r['agent']}] VERDICT: {r['verdict']}")
        if r.get("reasons"):
            typer.echo("REASONS:")
            for reason in r["reasons"]:
                typer.echo(f"- {reason}")
        if r.get("suggested"):
            typer.echo("SUGGESTED_NEXT_STEP:")
            for line in r["suggested"].splitlines():
                typer.echo(f"- {line}")

    if not results.get("ok"):
        typer.echo("\n⛔ Change blocked by monitors.")
        typer.echo("Tip: escalate to ProjectManager with the question, e.g.:")
        q = "Monitors rejected a patch. Please review reasons and advise next steps."
        typer.echo(f"./cc run ProjectManager -q {json.dumps(q)}")
        raise typer.Exit(2)

    # If monitors APPROVE, apply the patch
    try:
        _apply_patch_text(patch_text)
    except Exception as e:
        typer.echo(str(e))
        raise typer.Exit(1)

    # Persist the applied patch as an artifact
    run_id = f"APPLY-{int(time.time())}"
    artifacts = [{"type": "codepatch_applied", "content": patch_text}]
    init()
    try:
        save_run(run_id, "apply", artifacts)
    except Exception as e:
        typer.echo(f"warn: db save failed: {e}")

    typer.echo("✅ Patch applied successfully.")


# -----------------------------
# Auto pipeline (unchanged)
# -----------------------------


@app.command()
def auto():
    """
    Run the full pipeline in order (Installer → EnvDoctor → Analyzer → …).
    Creates a rollback tag before starting.
    """
    tag = create_rollback_tag("auto")
    if tag:
        typer.echo(f"💾 Created rollback tag: {tag}")

    agents, order = _load_agent_mapping()
    for agent in order:
        typer.echo(f"\n=== {agent} ===")
        subprocess.run(["./cc", "run", agent])


@app.command()
def git_push(
    folder: str,
    repo_url: Optional[str] = typer.Option(
        None, help="git remote URL (e.g., https://github.com/you/repo.git)"
    ),
    message: str = typer.Option("CodeCompanion commit", help="commit message"),
):
    """
    Init git (if needed), add/commit all, set remote (if provided), and push.
    Requires GITHUB_TOKEN if using https with token embedding or preconfigured credentials.
    """
    import shlex

    p = Path(folder).resolve()
    if not p.exists():
        raise typer.BadParameter(f"Folder not found: {p}")

    def run_cmd(cmd):
        typer.echo(f"$ {cmd}")
        if isinstance(cmd, str):
            cmd_list = shlex.split(cmd)
        else:
            cmd_list = cmd
        res = subprocess.run(
            cmd_list, shell=False, cwd=str(p), capture_output=True, text=True
        )
        if res.stdout:
            typer.echo(res.stdout.strip())
        if res.stderr:
            typer.echo(res.stderr.strip())
        if res.returncode != 0:
            raise typer.Exit(res.returncode)

    if not (p / ".git").exists():
        run_cmd("git init")
        run_cmd('git config user.name "codecompanion"')
        run_cmd('git config user.email "codecompanion@local"')

    run_cmd("git add -A")
    run_cmd(f"git commit -m {shlex.quote(message)} || true")

    if repo_url:
        run_cmd("git remote remove origin || true")
        token = os.getenv("GITHUB_TOKEN")
        if token and repo_url.startswith("https://"):
            repo_url = repo_url.replace("https://", f"https://{token}:x-oauth-basic@")
        run_cmd(f"git remote add origin {shlex.quote(repo_url)} || true")
        run_cmd("git push -u origin HEAD || true")

    typer.echo("✅ Git push step finished")


@app.command("gen-unified-diff")
def gen_unified_diff(
    new: str = typer.Argument(..., help="Path to new file (required)"),
    old: Optional[str] = typer.Option(None, "--old", help="Path to old file (optional)"),
    label: str = typer.Option(..., "--label", help="Logical repo-relative label for diff headers"),
):
    """
    Generate a unified diff from two files (quick sanity check).
    This validates the diff generation pipeline end-to-end.
    """
    try:
        old_text = ""
        if old:
            old_path = Path(old)
            if not old_path.exists():
                typer.echo(f"Error: Old file not found: {old}", err=True)
                raise typer.Exit(1)
            old_text = old_path.read_text(encoding="utf-8")
        
        new_path = Path(new)
        if not new_path.exists():
            typer.echo(f"Error: New file not found: {new}", err=True)
            raise typer.Exit(1)
        
        new_text = new_path.read_text(encoding="utf-8")
        
        # Generate unified diff using our utility
        diff = generate_unified_diff(old_text, new_text, filename=label)
        
        if diff.strip():
            typer.echo(diff)
        else:
            typer.echo("No differences found between files.")
        
        return 0
        
    except Exception as e:
        typer.echo(f"Error generating diff: {e}", err=True)
        raise typer.Exit(1)


@app.command()
def chat():
    """Start premium chat REPL"""
    def _trace(msg: str):
        if os.getenv("CC_TRACE", "0").lower() in {"1","true","yes"}:
            print(f"[CC_TRACE] {msg}", file=sys.stderr)
    def _handle_input(text: str) -> str | None:
        # Default: local chat to avoid provider calls during dev
        backend = os.getenv("CC_CHAT_BACKEND", "local").lower()
        _trace(f"backend={backend}")
        if backend in {"local", "router", ""}:
            try:
                mod = import_module("codecompanion.cc_chat_adapter")
                fn = getattr(mod, "chat_once", None)
                if callable(fn):
                    _trace("handler=cc_chat_adapter.chat_once")
                    return fn(text)
            except Exception:
                _trace("handler=cc_chat_adapter.chat_once missing")
                pass
            # Fallback: direct to router if adapter missing
            try:
                mod = import_module("codecompanion.chat_router")
                fn = getattr(mod, "parse_and_execute", None)
                if callable(fn):
                    _trace("handler=chat_router.parse_and_execute")
                    return fn(text)
            except Exception:
                _trace("handler=chat_router.parse_and_execute missing")
                pass
            return ("_Local chat backend not available. Implement "
                    "`codecompanion.cc_chat_adapter.chat_once(text)` or "
                    "`codecompanion.chat_router.parse_and_execute(text)`._")

        # Provider (opt-in): try existing provider-backed entry points
        candidates = [
            ("codecompanion.cc", "run_freeform"),
            ("codecompanion.cc", "chat_once"),
            ("codecompanion.engine", "run_freeform"),
            ("codecompanion.engine", "chat_once"),
        ]
        for mod_name, fn_name in candidates:
            try:
                mod = import_module(mod_name)
                fn = getattr(mod, fn_name, None)
                if callable(fn):
                    _trace(f"handler={mod_name}.{fn_name} (provider)")
                    return fn(text)
            except Exception:
                continue
        return "_No provider chat handler found (set a valid entrypoint)._"
    return run_chat(_handle_input)


if __name__ == "__main__":
    app()
