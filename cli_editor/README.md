# CodeCompanion CLI Code Editor

Terminal-based code editor with AI assistance, file operations, and Git integration.

## Features

### 🔧 File Operations
- **Read**: Display file contents with syntax highlighting
- **Write**: Create new files or overwrite existing ones
- **Edit**: Find and replace text in files
- **Delete**: Remove files with automatic backup
- **Move**: Rename or move files
- **List**: Browse directories with pattern matching

### 🔒 Safety Features
- **Automatic Backups**: All destructive operations create timestamped backups
- **Path Validation**: Prevents directory traversal attacks
- **Rollback Support**: Restore files to previous versions
- **Operation Logging**: Complete audit trail of all changes

### 🔀 Git Integration
- **Status**: View working tree status
- **Commit**: Stage and commit changes
- **Branch**: Create and switch branches
- **Log**: View commit history
- **Rollback Tags**: Easy reversion to previous states

### 💻 Interactive CLI
- Rich terminal UI with syntax highlighting
- Command-based interface
- Session logging
- Context-aware operations

## Installation

```bash
# The CLI editor is already installed as part of the project
# No additional installation needed
```

## Usage

### Interactive Mode

Start interactive mode in current directory:
```bash
python -m cli_editor
```

Start in specific directory:
```bash
python -m cli_editor /path/to/project
```

Disable git integration:
```bash
python -m cli_editor --no-git
```

### Available Commands

#### File Operations
```
read <file>              # Display file contents
write <file>             # Create/write file (enter content, end with ---END---)
edit <file>              # Find and replace in file
delete <file>            # Delete file (creates backup)
move <source> <dest>     # Move/rename file
list [dir] [pattern]     # List files in directory
```

#### Git Commands
```
git status               # Show working tree status
git commit <message>     # Stage and commit all changes
git branch <name>        # Create new branch
git log                  # Show commit history
```

#### Other Commands
```
diff <file>              # Show changes to file
rollback <file>          # Restore file from backup
help                     # Show all commands
exit / quit              # Exit CLI
```

### Quick Commands

Execute single command without interactive mode:
```bash
python -m cli_editor read myfile.py
python -m cli_editor list "*.py"
python -m cli_editor git status
```

## Programmatic Usage

```python
from cli_editor import FileOps, GitOps

# File operations
file_ops = FileOps(workspace='.')
result = file_ops.write_file('test.py', 'print("Hello")')
content = file_ops.read_file('test.py')
edit_result = file_ops.edit_file('test.py', 'Hello', 'Hi')

# Git operations
git_ops = GitOps(workspace='.')
git_ops.add()
git_ops.commit('Initial commit')
status = git_ops.status()
```

## Security

- **Path Validation**: All file paths are validated to prevent directory traversal
- **Workspace Confinement**: Operations are restricted to the workspace directory
- **Backup System**: Automatic backups before destructive operations
- **Error Handling**: Comprehensive error messages and safe failure modes

## Examples

### Example 1: Edit a Python file
```
codecompanion> read main.py
# [displays file with syntax highlighting]

codecompanion> edit main.py
String to replace: old_function
Replace with: new_function
Replace all occurrences? [y/n]: y
✓ Made 3 replacement(s) in main.py
```

### Example 2: Commit changes
```
codecompanion> git status
# [shows modified files]

codecompanion> git commit Updated main function
✓ Committed: abc123 - Updated main function
```

### Example 3: Rollback a file
```
codecompanion> rollback config.json
✓ Rolled back config.json
Restored from: .codecompanion/backups/config_20250108_143022.json
```

## Backup Location

All backups are stored in `.codecompanion/backups/` with timestamped filenames:
```
.codecompanion/
└── backups/
    ├── config_20250108_143022.json
    ├── main_20250108_143045.py
    └── ...
```

## Operation Logs

Session logs are saved automatically in `.codecompanion/logs/`:
```
.codecompanion/
└── logs/
    ├── operations_20250108_143000.log
    └── ...
```

## Troubleshooting

**Command not found**
- Make sure you're running from the project root
- Use `python -m cli_editor` instead of direct execution

**Path validation errors**
- Ensure file paths are relative to workspace
- Absolute paths outside workspace are blocked for security

**Git errors**
- Check if git is initialized: `git init`
- Verify git configuration: `git config user.name` and `git config user.email`
