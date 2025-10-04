"""Local chat command router for offline testing."""

import os
from pathlib import Path


def parse_and_execute(text: str) -> str:
    """Parse and execute local chat commands."""
    text = text.strip()
    
    if text == "/help":
        return _help_command()
    elif text == "/scan":
        return _scan_command()
    elif text == "/diff":
        return _diff_command()
    elif text == "/apply":
        return _apply_command()
    else:
        return f"Unknown command: {text}. Type /help for available commands."


def _help_command() -> str:
    """Show available commands."""
    return """Available commands:
/help  - Show this help message
/scan  - Scan for hello.py files
/diff  - Generate unified diff and save to .cc/artifacts/PATCH.diff
/apply - Apply the patch from .cc/artifacts/PATCH.diff"""


def _scan_command() -> str:
    """Scan for hello.py files."""
    hello_files = []
    for root, dirs, files in os.walk("."):
        for file in files:
            if file == "hello.py":
                hello_files.append(os.path.join(root, file))
    
    if hello_files:
        return f"Found hello.py files:\n" + "\n".join(hello_files)
    else:
        return "No hello.py files found."


def _diff_command() -> str:
    """Generate unified diff for hello.py."""
    # Ensure artifacts directory exists
    artifacts_dir = Path(".cc/artifacts")
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    
    # Create a simple patch that adds hello.py to sandbox/
    patch_content = """--- /dev/null
+++ b/sandbox/hello.py
@@ -0,0 +1,3 @@
+def hello() -> str:
+    return "Hello, World!"
+
"""
    
    patch_file = artifacts_dir / "PATCH.diff"
    patch_file.write_text(patch_content)
    
    return f"Generated unified diff and saved to {patch_file}"


def _apply_command() -> str:
    """Apply the patch from .cc/artifacts/PATCH.diff."""
    patch_file = Path(".cc/artifacts/PATCH.diff")
    
    if not patch_file.exists():
        return f"Patch file not found: {patch_file}"
    
    # Simple patch application - create sandbox/hello.py
    sandbox_dir = Path("sandbox")
    sandbox_dir.mkdir(exist_ok=True)
    
    hello_file = sandbox_dir / "hello.py"
    hello_content = '''def hello() -> str:
    return "Hello, World!"
'''
    
    hello_file.write_text(hello_content)
    
    return f"Applied patch: created {hello_file}"


def _write_artifact(filename: str, content: str) -> Path:
    """Write content to .cc/artifacts/ and return the path."""
    artifacts_dir = Path(".cc/artifacts")
    artifacts_dir.mkdir(parents=True, exist_ok=True)
    artifact_file = artifacts_dir / filename
    artifact_file.write_text(content)
    return artifact_file