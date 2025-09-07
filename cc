#!/bin/bash
set -e

export PYTHONPATH="$PWD:$PYTHONPATH"

if [[ -f ".env" ]]; then
    export $(grep -v '^#' .env | xargs)
fi

show_help() {
    echo "CodeCompanion - Multi-LLM Development Assistant"
    echo
    echo "Usage: ./cc [COMMAND] [OPTIONS]"
    echo
    echo "Commands:"
    echo "  (no command)     Start interactive chat mode"
    echo "  --status         Show environment and system status"
    echo "  --test           Run system tests"
    echo "  --help           Show this help message"
    echo "  \"<request>\"      Process direct request"
    echo
    echo "Examples:"
    echo "  ./cc                           # Interactive mode"
    echo "  ./cc --status                  # Check system"
    echo "  ./cc \"create a Python script\" # Direct command"
}

check_status() {
    echo "🔍 CodeCompanion System Status"
    echo "================================"
    echo
    
    echo "Environment: $CODECOMPANION_ENVIRONMENT"
    echo "Python: $(python3 --version)"
    echo "Workspace: $(pwd)"
    echo
    
    echo "Capabilities:"
    python3 -c "
from core.environment_detection import get_environment_capabilities
caps = get_environment_capabilities()
print(f'  File operations: {\"✓\" if caps.can_write_files else \"✗\"}')
print(f'  Command execution: {\"✓\" if caps.can_execute_commands else \"✗\"}')
print(f'  Package installation: {\"✓\" if caps.can_install_packages else \"✗\"}')
"
    echo
    
    echo "API Keys:"
    echo "  Anthropic: ${ANTHROPIC_API_KEY:+configured}"
    echo "  OpenAI: ${OPENAI_API_KEY:+configured}"
    echo "  Gemini: ${GEMINI_API_KEY:+configured}"
}

run_tests() {
    echo "🧪 Running CodeCompanion Tests"
    echo "================================"
    echo
    
    python3 -c "
import asyncio
from core.environment_detection import get_environment_capabilities
from core.shell_integration import get_shell_executor

async def test_basic_functionality():
    print('Testing environment detection...')
    caps = get_environment_capabilities()
    print(f'✓ Environment: {caps.environment_type.value}')
    
    print('Testing shell integration...')
    executor = get_shell_executor()
    result = await executor.execute_command('echo \"test\"')
    if result.success:
        print('✓ Shell integration working')
    else:
        print('✗ Shell integration failed')
    
    print('Testing file operations...')
    if caps.can_write_files:
        op = await executor.write_file('test_file.tmp', 'test content')
        if op.success:
            print('✓ File operations working')
            import os
            try:
                os.remove('test_file.tmp')
            except:
                pass
        else:
            print('✗ File operations failed')
    else:
        print('⚠ File operations disabled in this environment')
    
    print('\nBasic functionality test complete!')

asyncio.run(test_basic_functionality())
"
}

start_interactive() {
    echo "🤖 Starting CodeCompanion Interactive Mode"
    echo "==========================================="
    echo
    python3 -c "
import asyncio
from core.conversational_interface import chat_mode
asyncio.run(chat_mode())
"
}

process_command() {
    echo "🎯 Processing: $1"
    echo "=================="
    echo
    python3 -c "
import asyncio
from core.conversational_interface import get_conversational_interface

async def process_direct_command():
    interface = get_conversational_interface()
    response = await interface.process_message('$1')
    print(response)

asyncio.run(process_direct_command())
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
        run_tests
        ;;
    "")
        start_interactive
        ;;
    *)
        process_command "$1"
        ;;
esac
