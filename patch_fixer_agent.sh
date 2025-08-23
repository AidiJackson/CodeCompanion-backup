#!/usr/bin/env bash
set -euo pipefail

# Patch script to reapply fixer_agent configuration to codecompanion runner.py
# Run this after any `pip install --upgrade` to restore custom fixer_agent functionality

RUNNER_FILE=".ccenv/lib/python3.11/site-packages/codecompanion/runner.py"

echo "[patch] Patching codecompanion runner.py for fixer_agent functionality..."

if [ ! -f "$RUNNER_FILE" ]; then
    echo "[patch] ERROR: runner.py not found at $RUNNER_FILE"
    echo "[patch] Make sure codecompanion is installed in .ccenv"
    exit 1
fi

# Create backup
cp "$RUNNER_FILE" "${RUNNER_FILE}.backup.$(date +%s)"
echo "[patch] Created backup of original runner.py"

# 1. Inject fixer_agent function after imports if not present
if ! grep -q "def fixer_agent():" "$RUNNER_FILE"; then
    echo "[patch] Adding fixer_agent() function..."
    sed -i '/^from \.llm import complete$/a\\ndef fixer_agent():\n    import os\n    print("[fixer] Looking for self-update script at ./.cc/agents/fixer.sh …")\n    if os.path.exists(".cc/agents/fixer.sh"):\n        import subprocess\n        r = subprocess.run(["bash", ".cc/agents/fixer.sh"], capture_output=True, text=True)\n        if r.stdout: print(r.stdout.strip())\n        if r.stderr: print(r.stderr.strip())\n        if r.returncode != 0:\n            print("[fixer] Self-update script returned non-zero exit code")\n        return r.returncode\n    else:\n        print("[fixer] No self-update script found. Nothing to do.")\n        return 0' "$RUNNER_FILE"
else
    echo "[patch] fixer_agent() function already exists"
fi

# 2. Add "func": fixer_agent to Fixer entry in AGENT_WORKFLOW if not present
if ! grep -q '"func": fixer_agent' "$RUNNER_FILE"; then
    echo "[patch] Adding 'func': fixer_agent to AGENT_WORKFLOW..."
    sed -i 's/{"name": "Fixer", "provider": "gpt4"}/{"name": "Fixer", "provider": "gpt4", "func": fixer_agent}/' "$RUNNER_FILE"
else
    echo "[patch] 'func': fixer_agent already present in AGENT_WORKFLOW"
fi

# 3. Comment out "Fixer": FixImplementerPatch mapping if not already commented
if grep -q '"Fixer": FixImplementerPatch' "$RUNNER_FILE" && ! grep -q '# "Fixer": FixImplementerPatch' "$RUNNER_FILE"; then
    echo "[patch] Commenting out 'Fixer': FixImplementerPatch mapping..."
    sed -i 's/"Fixer": FixImplementerPatch,/# "Fixer": FixImplementerPatch,  # Commented out - using fixer_agent function instead/' "$RUNNER_FILE"
else
    echo "[patch] 'Fixer': FixImplementerPatch mapping already commented out"
fi

# 4. Update run_single_agent function to support "func" key if not already updated
if ! grep -q 'if "func" in agent_config:' "$RUNNER_FILE"; then
    echo "[patch] Updating run_single_agent function to support 'func' key..."
    
    # Replace the existing run_single_agent function
    cat > /tmp/new_run_single_agent.py << 'EOF'
def run_single_agent(name: str, provider: str = None):
    # Find agent config
    agent_config = next((a for a in AGENT_WORKFLOW if a["name"] == name), None)
    if not agent_config:
        print(f"Unknown agent: {name}")
        return 2

    # Use specified provider or agent's default
    selected_provider = provider or agent_config["provider"]
    
    # Check if agent has custom function defined
    if "func" in agent_config:
        fn = agent_config["func"]
        return fn()
    else:
        fn = _get(name)
        return fn(selected_provider)
EOF

    # Use Python to replace the function safely
    python3 << 'EOF'
import re

with open(".ccenv/lib/python3.11/site-packages/codecompanion/runner.py", "r") as f:
    content = f.read()

# Pattern to match the entire run_single_agent function
pattern = r'def run_single_agent\(name: str, provider: str = None\):.*?return fn\(selected_provider\)'
replacement = '''def run_single_agent(name: str, provider: str = None):
    # Find agent config
    agent_config = next((a for a in AGENT_WORKFLOW if a["name"] == name), None)
    if not agent_config:
        print(f"Unknown agent: {name}")
        return 2

    # Use specified provider or agent's default
    selected_provider = provider or agent_config["provider"]
    
    # Check if agent has custom function defined
    if "func" in agent_config:
        fn = agent_config["func"]
        return fn()
    else:
        fn = _get(name)
        return fn(selected_provider)'''

# Use DOTALL flag to match across newlines
new_content = re.sub(pattern, replacement, content, flags=re.DOTALL)

with open(".ccenv/lib/python3.11/site-packages/codecompanion/runner.py", "w") as f:
    f.write(new_content)
EOF
else
    echo "[patch] run_single_agent function already supports 'func' key"
fi

# 5. Remove any duplicate fixer_agent functions at the end of the file
if grep -n "def fixer_agent():" "$RUNNER_FILE" | wc -l | grep -q "2"; then
    echo "[patch] Removing duplicate fixer_agent function..."
    # Keep only the first occurrence, remove any duplicates
    python3 << 'EOF'
with open(".ccenv/lib/python3.11/site-packages/codecompanion/runner.py", "r") as f:
    lines = f.readlines()

# Find all occurrences of "def fixer_agent():"
fixer_lines = []
for i, line in enumerate(lines):
    if "def fixer_agent():" in line:
        fixer_lines.append(i)

# If there are multiple occurrences, remove all but the first
if len(fixer_lines) > 1:
    # Find the end of each fixer_agent function and remove duplicates
    new_lines = []
    skip_until = -1
    
    for i, line in enumerate(lines):
        if i in fixer_lines[1:]:  # Skip duplicate function definitions
            # Find the end of this function (next def or end of file)
            j = i + 1
            indent_level = len(line) - len(line.lstrip())
            while j < len(lines):
                if lines[j].strip() == "" or lines[j].startswith(" " * (indent_level + 1)) or lines[j].startswith("\t"):
                    j += 1
                elif lines[j].startswith("def ") and len(lines[j]) - len(lines[j].lstrip()) <= indent_level:
                    break
                else:
                    j += 1
            skip_until = j - 1
            continue
        
        if i <= skip_until:
            continue
            
        new_lines.append(line)
    
    with open(".ccenv/lib/python3.11/site-packages/codecompanion/runner.py", "w") as f:
        f.writelines(new_lines)
EOF
else
    echo "[patch] No duplicate fixer_agent functions found"
fi

# Verify the patch was successful
echo "[patch] Verifying patch..."
if python3 -c "
import sys
sys.path.insert(0, '.ccenv/lib/python3.11/site-packages')
try:
    from codecompanion.runner import AGENT_WORKFLOW, fixer_agent
    fixer_config = next((a for a in AGENT_WORKFLOW if a['name'] == 'Fixer'), None)
    if fixer_config and 'func' in fixer_config and fixer_config['func'] == fixer_agent:
        print('[patch] SUCCESS: fixer_agent configuration is correct')
        exit(0)
    else:
        print('[patch] ERROR: fixer_agent configuration is incorrect')
        exit(1)
except Exception as e:
    print(f'[patch] ERROR: {e}')
    exit(1)
"; then
    echo "[patch] Patch applied successfully!"
    echo "[patch] You can now run: ./cc run Fixer"
else
    echo "[patch] Patch verification failed. Check the runner.py file manually."
    exit 1
fi