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
from typing import Optional, List, Dict, Any

# Existing helpers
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
# Multi-LLM Debate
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


def _call_anthropic(prompt: str) -> str:
    key = os.getenv("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("Missing ANTHROPIC_API_KEY")
    from anthropic import Anthropic
    client = Anthropic(api_key=key)
    resp = client.messages.create(
        model=os.getenv("ANTHROPIC_MODEL", "claude-3-5-sonnet-20240620"),
        max_tokens=500,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.content[0].text


def _call_gemini(prompt: str) -> str:
    key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not key:
        raise RuntimeError("Missing GEMINI_API_KEY/GOOGLE_API_KEY")
    import google.generativeai as genai
    genai.configure(api_key=key)
    model = os.getenv("GEMINI_MODEL", "gemini-1.5-pro")
    resp = genai.GenerativeModel(model).generate_content(prompt)
    return resp.text


@app.command()
def debate(
    question: str = typer.Option(
        "Should the mobile app use a sidebar or a hamburger menu?",
        "--question", "-q",
        help="Question for the Project Manager debate"
    )
):
    """Run a multi-LLM debate with Claude, GPT-4, and Gemini."""
    tag = create_rollback_tag("debate")
    if tag:
        typer.echo(f"💾 Created rollback tag: {tag}")

    claude = _call_anthropic(f"Project debate question: {question}")
    gpt4 = _call_openai([{"role": "user", "content": question}])
    try:
        gemini = _call_gemini(question)
    except Exception as e:
        gemini = f"Gemini error: {e}"

    opinions = {
        "Claude Analyzer": claude,
        "GPT-4 Fixer": gpt4,
        "Gemini EnvDoctor": gemini,
    }

    typer.echo("\n--- AGENT OPINIONS ---\n")
    for k, v in opinions.items():
        typer.echo(f"{k}:\n{v}\n")

    final_decision = f"Final decision for '{question}':\n"
    if "sidebar" in claude.lower() or "sidebar" in gpt4.lower() or "sidebar" in gemini.lower():
        final_decision += "- Sidebar is recommended"
    elif "hamburger" in claude.lower() or "hamburger" in gpt4.lower() or "hamburger" in gemini.lower():
        final_decision += "- Hamburger menu is recommended"
    else:
        final_decision += "- Mixed or inconclusive"

    typer.echo("\n--- PM DECISION ---\n")
    typer.echo(final_decision)

    outdir = Path("output/decisions")
    outdir.mkdir(parents=True, exist_ok=True)
    fname = slugify(question)[:80]
    fpath = outdir / f"{fname}-DEBATE-{int(time.time())}.md"
    fpath.write_text(json.dumps({"opinions": opinions, "decision": final_decision}, indent=2))
    typer.echo(f"\n📝 Saved report: {fpath}")


# -----------------------------
# Apply (patches/diffs)
# -----------------------------

@app.command()
def apply(f: Path = typer.Option(..., "-f", "--file", help="Unified diff file to apply")):
    """Apply a unified diff file (like git apply)."""
    tag = create_rollback_tag("apply")
    if tag:
        typer.echo(f"💾 Created rollback tag: {tag}")

    diff_text = Path(f).read_text()

    with tempfile.NamedTemporaryFile(mode="w+", delete=False) as tmp:
        tmp.write(diff_text)
        tmp_path = tmp.name

    try:
        subprocess.run(["git", "apply", tmp_path], check=True)
        typer.echo("✅ Patch applied successfully")
    except subprocess.CalledProcessError as e:
        typer.echo(f"❌ git apply failed: {e}")
    finally:
        os.unlink(tmp_path)


if __name__ == "__main__":
    app()