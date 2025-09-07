#!/bin/bash
set -e

RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}🚀 CodeCompanion Setup${NC}"

# Detect environment
if [[ -n "$REPL_ID" ]]; then
    ENV_TYPE="replit"
    echo -e "${GREEN}✓ Replit detected${NC}"
else
    ENV_TYPE="local" 
    echo -e "${GREEN}✓ Local environment${NC}"
fi

# Create directories
echo "Creating directory structure..."
mkdir -p {core,agents,schemas,services,storage,scripts,data}
touch core/__init__.py agents/__init__.py schemas/__init__.py

# Create .env file
echo "Creating environment configuration..."
cat > .env << EOF
CODECOMPANION_ENVIRONMENT=${ENV_TYPE}
CODECOMPANION_ALLOW_FILE_OPS=true
ANTHROPIC_API_KEY=
OPENAI_API_KEY=
GEMINI_API_KEY=
USE_REAL_API=false
SIMULATION_MODE=true
DATABASE_URL=sqlite:///./data/codecompanion.db
EOF

# Create launcher script
echo "Creating launcher..."
cat > cc << 'EOF'
#!/bin/bash
set -e

export PYTHONPATH="$PWD:$PYTHONPATH"

if [[ -f ".env" ]]; then
    export $(grep -v '^#' .env | xargs)
fi

show_help() {
    echo "CodeCompanion - Multi-LLM Development Assistant"
    echo "Usage: ./cc [COMMAND]"
    echo "Commands:"
    echo "  (no command)     Start interactive mode"
    echo "  --status         Show environment status"
    echo "  --test           Run system tests"
    echo "  --help           Show this help"
}

check_status() {
    echo "🔍 CodeCompanion Status"
    echo "Environment: $CODECOMPANION_ENVIRONMENT"
    echo "Python: $(python3 --version)"
    echo "Workspace: $(pwd)"
    
    python3 -c "
from core.environment_detection import get_environment_capabilities
caps = get_environment_capabilities()
print(f'File operations: {\"✓\" if caps.can_write_files else \"✗\"}')
print(f'Command execution: {\"✓\" if caps.can_execute_commands else \"✗\"}')
"
}

run_test() {
    echo "🧪 Testing system..."
    python3 -c "
import asyncio
from core.shell_integration import get_shell_executor

async def test():
    executor = get_shell_executor()
    result = await executor.execute_command('echo test')
    print(f'Shell test: {\"✓\" if result.success else \"✗\"}')

asyncio.run(test())
"
}

case "$1" in
    --help|-h)
        show_help
        ;;
    --status)
        check_status
        ;;
    --test)
        run_test
        ;;
    "")
        echo "🤖 CodeCompanion Interactive Mode"
        echo "Type 'exit' to quit"
        while true; do
            read -p "You: " input
            if [[ "$input" == "exit" ]]; then
                break
            fi
            echo "CodeCompanion: Basic shell ready. Full implementation coming in next steps."
        done
        ;;
    *)
        echo "Unknown command: $1"
        show_help
        ;;
esac
EOF

chmod +x cc
echo -e "${GREEN}✓ Setup complete${NC}"
echo "Run './cc --status' to verify installation"