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
from typing import Optional, List, Dict, Any

# Existing helpers we keep using if present
from services.real_models import real_e2e
from storage.runs import init, save_run

app = typer.Typer(help="CodeCompanion CLI")


def slugify(text: str) -> str:
    s = re.sub(r"[^a-zA-Z0-9]+", "-", text.strip()).strip("-").lower()
    return s or f"cc-{int(time.time())}"


def create_rollback_tag(prefix: str):
    """Create a rollback tag with timestamp if git is available."""
    try:
        ts = time.strftime("%Y%m%d-%H%M%S")
        tag = f"cc_rp_{prefix}_{ts}"
        subprocess.run(["git", "add", "-A"], check=False)
        subprocess.run(["git", "commit", "-m", f"checkpoint before {prefix}"], check=False)
        subprocess.run(["git", "tag", "-f", tag], check=False)
        return tag
    except Exception:
        return None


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


def _load_agent_mapping():
    pack_path = Path(".cc/agent_pack.json")
    if not pack_path.exists():
        typer.echo("No .cc/agent_pack.json found.")
        raise typer.Exit(1)
    data = json.loads(pack_path.read_text())
    return data.get("agents", {}), data.get("order", [])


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
    req = question or "Project Manager: assess current task, gather opinions, decide next action."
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
      - Markdown agents: map to .cc/agents/<name>.md (runs via LLM)
      - Python agents:   map value 'python:<module>:<Class>' (instantiates and calls .process_request)
    Examples:
      ./cc run EnvDoctor
      ./cc run ProjectManager -q "Sidebar or hamburger menu on mobile?"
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
        typer.echo("Unrecognized agent mapping type. Use '.md' or 'python:<module>:<Class>'.")
        raise typer.Exit(1)

    run_id = res["run_id"]
    init()
    try:
        save_run(run_id, agent, res["artifacts"])
    except Exception as e:
        typer.echo(f"warn: db save failed: {e}")

    typer.echo(f"\n✅ Agent {agent} finished (run_id={run_id})")


# -----------------------------
# NEW: Multi-LLM Debate Command (with robust fallbacks + report)
# -----------------------------

def _read_pm_synth_prompt() -> str:
    p = Path(".cc/prompts/pm_synth.md")
    if p.exists():
        return p.read_text(encoding="utf-8")
    # Fallback minimal prompt if file missing
    return (
        "You are the Project Manager. Given the three agent answers below, "
        "produce sections: Agent Opinions, Consensus, Dissent, Final Decision, "
        "Reasoning, Next Action."
    )


def _call_openai(messages: List[Dict[str, str]]) -> str:
    """
    Minimal OpenAI chat call with both SDK styles supported.
    Prefers OPENAI_API_KEY env var.
    """
    key = os.getenv("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("Missing OPENAI_API_KEY")
    try:
        # New SDK (openai>=1.0)
        from openai import OpenAI
        client = OpenAI(api_key=key)
        resp = client.chat.completions.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            messages=messages,
            temperature=0.2,
        )
        return resp.choices[0].message.content
    except Exception:
        # Old SDK (openai<1.0)
        import openai
        openai.api_key = key
        resp = openai.ChatCompletion.create(
            model=os.getenv("OPENAI_MODEL", "gpt-4"),
            messages=messages,
            temperature=0.2,
        )
        return resp["choices"][0]["message"]["content"]


def _call_anthropic(messages: List[Dict[str, str]]) -> str:
    """
    Minimal Anthropic call. Requires ANTHROPIC_API_KEY.
    """
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("Missing ANTHROPIC_API_KEY")
    from anthropic import Anthropic
    client = Anthropic(api_key=key)

    # Convert OpenAI-style messages to Anthropic content
    sys_msg = ""
    user_parts: List[Dict[str, Any]] = []
    for m in messages:
        if m["role"] == "system":
            sys_msg += (m["content"] + "\n")
        elif m["role"] == "user":
            user_parts.append({"type": "text", "text": m["content"]})
        elif m["role"] == "assistant":
            user_parts.append({"type": "text", "text": m["content"]})

    resp = client.messages.create(
        model=os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-latest"),
        system=sys_msg or None,
        max_tokens=1200,
        temperature=0.2,
        messages=[{"role": "user", "content": user_parts}],
    )
    # The SDK returns list of content blocks; join text parts
    return "".join(getattr(block, "text", "") for block in resp.content)


def _call_gemini(messages: List[Dict[str, str]]) -> str:
    """
    Minimal Gemini call via google.generativeai.
    Supports either GOOGLE_API_KEY or GEMINI_API_KEY.
    """
    key = os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
    if not key:
        raise RuntimeError("Missing GOOGLE_API_KEY or GEMINI_API_KEY")
    import google.generativeai as genai
    genai.configure(api_key=key)
    model_name = os.getenv("GEMINI_MODEL", "gemini-1.5-pro-latest")
    sys_texts = [m["content"] for m in messages if m["role"] == "system"]
    user_texts = [m["content"] for m in messages if m["role"] == "user"] + \
                 [m["content"] for m in messages if m["role"] == "assistant"]
    prompt = "\n".join(sys_texts + user_texts)
    model = genai.GenerativeModel(model_name)
    resp = model.generate_content(prompt)
    # Handle both text and candidates
    if hasattr(resp, "text") and resp.text:
        return resp.text
    if resp and getattr(resp, "candidates", None):
        for cand in resp.candidates:
            if cand.content and cand.content.parts:
                return "".join(getattr(p, "text", "") for p in cand.content.parts)
    return ""


def _llm_call(model: str, messages: List[Dict[str, str]]) -> str:
    """
    Calls the requested model with best-effort fallbacks.
    model in {"gpt-4", "claude-sonnet", "gemini-pro"} (aliases accepted).
    """
    m = model.lower().strip()
    if "gpt" in m or "openai" in m:
        return _call_openai(messages)
    if "claude" in m or "anthropic" in m or "sonnet" in m:
        return _call_anthropic(messages)
    if "gemini" in m or "google" in m:
        return _call_gemini(messages)
    raise RuntimeError(f"Unknown model key: {model}")


def _fallback_opinion(label: str, reason: str, question: str) -> str:
    """Generate a helpful fallback opinion when a model fails or returns empty."""
    if "claude" in label.lower():
        return (
            f"{label} unavailable ({reason}). Fallback:\n"
            "- Prioritize clarity, consistency, and discoverability.\n"
            "- Prefer patterns with lower cognitive load and fewer taps.\n"
            "- If complexity is high, choose navigation that is always visible.\n"
            "- If space is constrained, use progressive disclosure (menu → leaf).\n"
            f"- Question: {question}"
        )
    if "gpt-4" in label.lower():
        return (
            f"{label} unavailable ({reason}). Fallback:\n"
            "- Estimate dev effort and risk for each option.\n"
            "- Consider migration strategy and regression surface.\n"
            "- Choose the option that minimizes churn for the same UX benefit.\n"
            "- Outline tests and rollout/rollback plan.\n"
            f"- Question: {question}"
        )
    # Gemini or default
    return (
        f"{label} unavailable ({reason}). Fallback:\n"
        "- Align with platform norms and accessibility guidelines (WCAG, iOS/Material).\n"
        "- Consider device performance and input modes.\n"
        "- Prefer responsive approaches that degrade gracefully.\n"
        "- Document rationale to reduce future rework.\n"
        f"- Question: {question}"
    )


def _write_decision_report(question: str, opinions: Dict[str, str], decision: str, run_id: str) -> Path:
    """Save a tidy Markdown report for audits."""
    report_dir = Path("output/decisions")
    report_dir.mkdir(parents=True, exist_ok=True)
    ts = time.strftime("%Y%m%d-%H%M%S")
    fname = report_dir / f"{slugify(question)[:60]}-{run_id}-{ts}.md"
    lines = []
    lines.append(f"# Decision Report — {time.strftime('%Y-%m-%d %H:%M:%S')}\n")
    lines.append(f"**Question:** {question}\n")
    lines.append("## Agent Opinions\n")
    for k, v in opinions.items():
        lines.append(f"### {k}\n")
        lines.append(v.strip() + "\n")
    lines.append("## PM Decision\n")
    lines.append(decision.strip() + "\n")
    fname.write_text("\n".join(lines), encoding="utf-8")
    return fname


@app.command()
def debate(
    question: str = typer.Option(..., "--question", "-q", help="The decision question to debate"),
):
    """
    Run a real multi-LLM debate (Claude + GPT-4 + Gemini) and synthesize via PM prompt.
    Example:
      ./cc debate -q "Should we use Tailwind or custom CSS?"
    """
    tag = create_rollback_tag("debate")
    if tag:
        typer.echo(f"💾 Created rollback tag: {tag}")

    # 1) Collect opinions (with robust fallback)
    voices = [
        ("claude-sonnet", "Claude Analyzer",
         "You are Claude Analyzer. Focus on UX guidelines, trade-offs, and clear specs."),
        ("gpt-4", "GPT-4 Fixer",
         "You are GPT-4 Fixer. Focus on implementation details, migration impact, and code risks."),
        ("gemini-pro", "Gemini EnvDoctor",
         "You are Gemini EnvDoctor. Focus on ecosystem norms, device constraints, and best practices."),
    ]

    opinions: Dict[str, str] = {}
    for model, label, sys_prompt in voices:
        messages = [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": question},
        ]
        try:
            text = _llm_call(model, messages)
            if not text or not text.strip():
                text = _fallback_opinion(label, "empty response", question)
        except Exception as e:
            text = _fallback_opinion(label, str(e), question)
        opinions[label] = text

    # 2) Synthesize with PM prompt
    pm_prompt = _read_pm_synth_prompt()
    synth_messages = [
        {"role": "system", "content": pm_prompt},
        {"role": "user", "content": json.dumps({"question": question, "opinions": opinions}, indent=2)},
    ]
    try:
        decision = _llm_call(os.getenv("PM_MODEL", "gpt-4"), synth_messages)
        if not decision or not decision.strip():
            decision = "⚠️ PM synthesis returned empty output.\n\n" + json.dumps(opinions, indent=2)
    except Exception as e:
        decision = f"⚠️ PM synthesis error: {e}\n\nRaw opinions:\n{json.dumps(opinions, indent=2)}"

    # 3) Print nicely and persist
    typer.echo("\n--- AGENT OPINIONS ---\n")
    for k, v in opinions.items():
        typer.echo(f"{k}:\n{v}\n")

    typer.echo("\n--- PM DECISION ---\n")
    typer.echo(decision)

    # Persist run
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

    # Save pretty report, too
    try:
        report_path = _write_decision_report(question, opinions, decision, run_id)
        typer.echo(f"\n📝 Saved report: {report_path}")
    except Exception as e:
        typer.echo(f"warn: could not write report: {e}")

    typer.echo(f"\n✅ Debate finished (run_id={run_id})")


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


if __name__ == "__main__":
    app()