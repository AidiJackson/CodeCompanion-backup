# CodeCompanion

A Multi-LLM Development Assistant with environment-aware capabilities.

## Features

- *Environment Detection*: Automatically adapts to Replit, Docker, and local environments
- *Safe Shell Integration*: Secure command execution with built-in safety checks
- *Multi-LLM Architecture*: Specialized agents for different development tasks
- *Natural Language Interface*: Conversational interaction for development work
- *Code Analysis*: Intelligent codebase review and recommendations

## Quick Start

```bash
# Check system status
./cc --status

# Run system tests
./cc --test

# Interactive mode
./cc

# Direct commands
./cc "analyze the codebase"
./cc "create a Python script"
```

## Architecture

- `core/` - Core functionality (environment detection, shell integration)
- `agents/` - AI agent implementations
- `schemas/` - Data models and validation
- `cc` - Main launcher script

## Environment Support

✅ Replit  
✅ Docker containers  
✅ Local development  
✅ GitHub Codespaces  

## Development

Built with Python 3.8+ using async/await patterns for reliable performance across different execution environments.
