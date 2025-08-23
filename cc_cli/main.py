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
from typing import Optional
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
        "gemini": bool(os.getenv("GEMINI_API_KEY")),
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
    # Basic, empty context; you can plumb richer context later
    result = agent.process_request(req, context={})
    # Print main content; keep raw opinions if provided
    content = result.get("content", "")
    typer.echo("\n--- AGENT OUTPUT ---\n")
    typer.echo(content)
    if "opinions" in result:
        typer.echo("\n--- RAW OPINIONS ---\n")
        typer.echo(json.dumps(result["opinions"], indent=2))
    # Fabricate a run-like object for storage parity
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
    # Save rollback point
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

    # Dispatch: markdown vs python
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

    # Persist run to DB
    run_id = res["run_id"]
    init()
    try:
        save_run(run_id, agent, res["artifacts"])
    except Exception as e:
        typer.echo(f"warn: db save failed: {e}")

    typer.echo(f"\n✅ Agent {agent} finished (run_id={run_id})")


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