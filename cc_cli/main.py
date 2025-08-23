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
        subprocess.run(
            ["git", "add", "-A"], check=False
        )
        subprocess.run(
            ["git", "commit", "-m", f"checkpoint before {prefix}"], check=False
        )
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


@app.command()
def run(agent: str):
    """
    Run a CodeCompanion agent by name (like Claude Code).
    Example:
      ./cc run EnvDoctor
      ./cc run Analyzer
    """
    from pathlib import Path

    # Save rollback point
    tag = create_rollback_tag(agent)
    if tag:
        typer.echo(f"💾 Created rollback tag: {tag}")

    pack_path = Path(".cc/agent_pack.json")
    if not pack_path.exists():
        typer.echo("No .cc/agent_pack.json found.")
        raise typer.Exit(1)

    data = json.loads(pack_path.read_text())
    agents = data.get("agents", {})
    order = data.get("order", [])

    if agent not in agents and agent not in order:
        typer.echo(f"Unknown agent: {agent}")
        typer.echo("Available agents: " + ", ".join(order))
        raise typer.Exit(1)

    agent_file = agents.get(agent)
    if not agent_file:
        typer.echo(f"No file found for agent {agent}")
        raise typer.Exit(1)

    typer.echo(f"▶ Running agent: {agent} ({agent_file})")

    # Load the agent's markdown prompt
    prompt_text = Path(agent_file).read_text(encoding="utf-8")

    # Run it through the real_e2e pipeline
    async def go():
        res = await real_e2e(prompt_text)
        return res

    res = asyncio.run(go())

    # Print artifacts returned by the model
    for art in res.get("artifacts", []):
        typer.echo(f"\n--- {art['type'].upper()} ---\n")
        typer.echo(art["content"] or "")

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
    """
    from pathlib import Path

    # Save rollback point
    tag = create_rollback_tag("auto")
    if tag:
        typer.echo(f"💾 Created rollback tag: {tag}")

    pack_path = Path(".cc/agent_pack.json")
    if not pack_path.exists():
        typer.echo("No .cc/agent_pack.json found.")
        raise typer.Exit(1)

    data = json.loads(pack_path.read_text())
    order = data.get("order", [])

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