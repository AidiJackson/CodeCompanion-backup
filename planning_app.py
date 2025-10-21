"""
CodeCompanion Planning UI - AI-Powered Project Architect
Transform ideas into complete codebases using AI
"""

import streamlit as st
import asyncio
import json
from pathlib import Path
from typing import Dict, List, Any, Optional
import tempfile
import shutil

# Import our AI and file operation modules
from services.real_models import call_openrouter
from services.openrouter_models import get_best_model, OPENROUTER_MODELS, TaskType
from cli_editor import FileOps, GitOps

# Page config
st.set_page_config(
    page_title="CodeCompanion Planning UI",
    page_icon="🏗️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize session state
if 'project_plan' not in st.session_state:
    st.session_state.project_plan = None
if 'generated_files' not in st.session_state:
    st.session_state.generated_files = []
if 'workspace_path' not in st.session_state:
    st.session_state.workspace_path = None

def create_workspace():
    """Create a temporary workspace for the project"""
    if not st.session_state.workspace_path:
        workspace = tempfile.mkdtemp(prefix="codecompanion_")
        st.session_state.workspace_path = workspace
    return st.session_state.workspace_path

async def generate_project_plan(requirements: str, project_type: str) -> Dict[str, Any]:
    """Use AI to generate a complete project plan"""
    
    prompt = f"""You are an expert software architect. Create a detailed project plan for the following:

PROJECT REQUIREMENTS:
{requirements}

PROJECT TYPE: {project_type}

Generate a comprehensive project plan in JSON format with:
1. project_name: A suitable name for the project
2. description: Brief project description
3. tech_stack: List of technologies to use
4. folder_structure: Complete folder/file tree
5. files: List of files to create with descriptions

Return ONLY valid JSON, no markdown or explanations.

Example format:
{{
  "project_name": "my-app",
  "description": "A web application for...",
  "tech_stack": ["Python", "Flask", "SQLite"],
  "folder_structure": [
    "app.py",
    "templates/",
    "templates/index.html",
    "static/",
    "static/style.css"
  ],
  "files": [
    {{"path": "app.py", "description": "Main Flask application"}},
    {{"path": "templates/index.html", "description": "Homepage template"}},
    {{"path": "static/style.css", "description": "CSS styles"}}
  ]
}}"""
    
    response = await call_openrouter(
        prompt=prompt,
        task_type="planning",
        temperature=0.3,
        max_tokens=3000
    )
    
    # Try to extract JSON from response
    try:
        if not response:
            return {"error": "No response from AI"}
        # Find JSON in response
        start = response.find('{')
        end = response.rfind('}') + 1
        json_str = response[start:end]
        return json.loads(json_str)
    except Exception as e:
        # Fallback: return error
        return {"error": "Failed to parse AI response", "raw": response or "", "exception": str(e)}

async def generate_file_content(file_path: str, description: str, project_context: str) -> str:
    """Generate content for a specific file using AI"""
    
    prompt = f"""Generate the complete content for this file:

FILE: {file_path}
DESCRIPTION: {description}

PROJECT CONTEXT:
{project_context}

Generate ONLY the file content, no explanations or markdown formatting.
Make it production-ready and well-commented."""
    
    content = await call_openrouter(
        prompt=prompt,
        task_type="coding",
        temperature=0.2,
        max_tokens=2000
    )
    
    return content or "# Error: Failed to generate content"

# Header
st.title("🏗️ CodeCompanion Project Architect")
st.markdown("Transform your ideas into complete, production-ready codebases using AI")

# Sidebar - Configuration
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # Check OpenRouter status
    import os
    if os.getenv('OPENROUTER_API_KEY'):
        st.success("✅ OpenRouter Connected")
    else:
        st.error("❌ OpenRouter API Key Missing")
        st.stop()
    
    st.markdown("---")
    
    # Model selection
    st.subheader("🤖 AI Model")
    model_mode = st.radio(
        "Selection",
        ["Auto (Recommended)", "Manual"],
        help="Auto mode picks the best model for each task"
    )
    
    if model_mode == "Manual":
        tier = st.selectbox("Model Tier", ["premium", "advanced", "standard", "efficient"])
        models = list(OPENROUTER_MODELS[tier].keys())
        selected_model = st.selectbox(
            "Model",
            models,
            format_func=lambda x: OPENROUTER_MODELS[tier][x]["name"]
        )
        st.caption(OPENROUTER_MODELS[tier][selected_model]["description"])
    else:
        selected_model = None
    
    st.markdown("---")
    
    # Project settings
    st.subheader("📁 Project Settings")
    export_to_github = st.checkbox("Export to GitHub", value=False)
    github_repo = ""
    if export_to_github:
        github_repo = st.text_input("Repository name", placeholder="my-awesome-project")
    
    st.markdown("---")
    
    # Help Section
    with st.expander("📚 Help & CLI Documentation"):
        st.markdown("""
        ### CodeCompanion CLI Code Editor
        
        A terminal-based code editor with file operations and Git integration that you can install into any project.
        
        #### 🚀 Installation
        
        **First Time Setup:**
        
        1. **Navigate to your project directory:**
        ```bash
        cd /path/to/your/project
        ```
        
        2. **Install CodeCompanion CLI:**
        ```bash
        # Clone or copy the cli_editor folder into your project
        # The CLI editor is a standalone Python module
        ```
        
        3. **Start the CLI:**
        ```bash
        python -m cli_editor
        ```
        
        #### 💻 Quick Start
        
        **Interactive Mode (Recommended):**
        ```bash
        # Start in current directory
        python -m cli_editor
        
        # Start in specific directory
        python -m cli_editor /path/to/project
        
        # Disable git integration
        python -m cli_editor --no-git
        ```
        
        **Single Commands:**
        ```bash
        # Quick file operations without interactive mode
        python -m cli_editor read myfile.py
        python -m cli_editor list "*.py"
        python -m cli_editor git status
        ```
        
        #### 📝 Available Commands
        
        **File Operations:**
        - `read <file>` - Display file contents with syntax highlighting
        - `write <file>` - Create/write file (end with `---END---`)
        - `edit <file>` - Find and replace text in file
        - `delete <file>` - Delete file (automatic backup created)
        - `move <src> <dst>` - Move or rename file
        - `list [dir] [pattern]` - List files in directory
        
        **Git Commands:**
        - `git status` - Show working tree status
        - `git commit <msg>` - Stage and commit all changes
        - `git branch <name>` - Create new branch
        - `git log` - Show commit history
        
        **Other Commands:**
        - `diff <file>` - Show changes to file
        - `rollback <file>` - Restore file from backup
        - `help` - Show all commands
        - `exit` or `quit` - Exit CLI
        
        #### 🔒 Security Features
        
        - **Path Validation** - Prevents directory traversal attacks
        - **Automatic Backups** - All edits create timestamped backups
        - **Rollback Support** - Restore files to previous versions
        - **Operation Logging** - Complete audit trail
        
        #### 📂 Backup Location
        
        Backups are stored in `.codecompanion/backups/`:
        ```
        .codecompanion/
        └── backups/
            ├── config_20250108_143022.json
            ├── main_20250108_143045.py
            └── ...
        ```
        
        #### 🔧 Example Usage
        
        **Edit a Python file:**
        ```
        codecompanion> read main.py
        codecompanion> edit main.py
        String to replace: old_function
        Replace with: new_function
        Replace all occurrences? [y/n]: y
        ✓ Made 3 replacement(s) in main.py
        ```
        
        **Commit changes:**
        ```
        codecompanion> git status
        codecompanion> git commit Updated main function
        ✓ Committed: abc123 - Updated main function
        ```
        
        **Rollback a file:**
        ```
        codecompanion> rollback config.json
        ✓ Rolled back config.json
        ```
        
        #### ⚠️ Troubleshooting
        
        **Command not found:**
        - Make sure you're in the project root
        - Use `python -m cli_editor` format
        
        **Path validation errors:**
        - File paths must be relative to workspace
        - Absolute paths outside workspace are blocked
        
        **Git errors:**
        - Initialize git: `git init`
        - Set config: `git config user.name "Your Name"`
        """)
        
        st.info("💡 Tip: Use the CLI editor to make real-time code changes to projects generated by this Planning UI!")

# Main content - 3 columns
col1, col2 = st.columns([1, 1])

with col1:
    st.header("1️⃣ Project Requirements")
    
    # Project type
    project_type = st.selectbox(
        "Project Type",
        [
            "Web Application",
            "API Service",
            "CLI Tool",
            "Data Pipeline",
            "Machine Learning Project",
            "Mobile App",
            "Desktop Application",
            "Other"
        ]
    )
    
    # Requirements input
    requirements = st.text_area(
        "Describe your project",
        height=200,
        placeholder="Example: Build a task management web app with user authentication, "
                   "task creation/editing, categories, and a clean dashboard. "
                   "Use Python Flask and SQLite database."
    )
    
    # Generate button
    if st.button("🚀 Generate Project Plan", type="primary", disabled=not requirements):
        with st.spinner("AI is architecting your project..."):
            # Generate plan
            plan = asyncio.run(generate_project_plan(requirements, project_type))
            st.session_state.project_plan = plan
            st.rerun()

with col2:
    st.header("2️⃣ Project Plan")
    
    if st.session_state.project_plan:
        plan = st.session_state.project_plan
        
        if "error" in plan:
            st.error(f"Error: {plan['error']}")
            with st.expander("Raw Response"):
                st.code(plan.get('raw', 'No response'))
        else:
            # Display plan
            st.subheader(f"📦 {plan.get('project_name', 'Untitled Project')}")
            st.caption(plan.get('description', 'No description'))
            
            # Tech stack
            st.markdown("**🛠️ Tech Stack:**")
            tech_cols = st.columns(min(len(plan.get('tech_stack', [])), 4))
            for idx, tech in enumerate(plan.get('tech_stack', [])[:8]):
                with tech_cols[idx % 4]:
                    st.badge(tech)
            
            # Folder structure
            with st.expander("📂 Folder Structure", expanded=True):
                for item in plan.get('folder_structure', []):
                    if item.endswith('/'):
                        st.markdown(f"📁 `{item}`")
                    else:
                        st.markdown(f"📄 `{item}`")
            
            # Files to generate
            st.markdown(f"**📝 Files to Generate:** {len(plan.get('files', []))}")
            
            # Generate files button
            if st.button("⚡ Generate All Files", type="primary"):
                workspace = create_workspace()
                if not workspace:
                    st.error("Failed to create workspace")
                    st.stop()
                file_ops = FileOps(workspace)
                
                progress_bar = st.progress(0)
                status_text = st.empty()
                
                total_files = len(plan.get('files', []))
                generated = []
                
                for idx, file_info in enumerate(plan.get('files', [])):
                    file_path = file_info['path']
                    description = file_info['description']
                    
                    status_text.text(f"Generating {file_path}...")
                    
                    # Generate content
                    project_context = f"""
                    Project: {plan.get('project_name')}
                    Description: {plan.get('description')}
                    Tech Stack: {', '.join(plan.get('tech_stack', []))}
                    """
                    
                    content = asyncio.run(generate_file_content(
                        file_path, description, project_context
                    ))
                    
                    # Write file
                    file_ops.write_file(file_path, content)
                    generated.append(file_path)
                    
                    progress_bar.progress((idx + 1) / total_files)
                
                st.session_state.generated_files = generated
                status_text.text("✅ All files generated!")
                st.success(f"Created {len(generated)} files in {workspace}")
                
                # GitHub export
                if export_to_github and github_repo:
                    with st.spinner("Pushing to GitHub..."):
                        git_ops = GitOps(workspace)
                        try:
                            # Initialize repo
                            git_ops.add()
                            git_ops.commit("Initial commit - Generated by CodeCompanion")
                            
                            st.success(f"✅ Ready to push to {github_repo}")
                            st.info("Use `git remote add origin <url>` and `git push` to upload")
                        except Exception as e:
                            st.error(f"Git error: {e}")
                
                st.rerun()
    else:
        st.info("👈 Enter project requirements and click 'Generate Project Plan'")

# Generated files section
if st.session_state.generated_files:
    st.header("3️⃣ Generated Files")
    
    workspace = st.session_state.workspace_path
    if not workspace:
        st.error("Workspace not found")
        st.stop()
    file_ops = FileOps(workspace)
    
    col1, col2 = st.columns([1, 2])
    
    with col1:
        st.markdown("**📁 Project Files:**")
        selected_file = st.radio(
            "Select file to view",
            st.session_state.generated_files,
            label_visibility="collapsed"
        )
    
    with col2:
        if selected_file:
            st.markdown(f"**📄 {selected_file}**")
            try:
                content = file_ops.read_file(selected_file)
                st.code(content, language="python" if selected_file.endswith('.py') else None)
            except Exception as e:
                st.error(f"Error reading file: {e}")
    
    # Download button
    st.markdown("---")
    if st.button("📦 Download Project ZIP"):
        import zipfile
        import io
        
        zip_buffer = io.BytesIO()
        with zipfile.ZipFile(zip_buffer, 'w', zipfile.ZIP_DEFLATED) as zip_file:
            for file_path in st.session_state.generated_files:
                full_path = Path(workspace) / file_path
                if full_path.exists():
                    content = file_ops.read_file(file_path)
                    zip_file.writestr(file_path, content)
        
        plan = st.session_state.project_plan or {}
        st.download_button(
            label="⬇️ Download ZIP",
            data=zip_buffer.getvalue(),
            file_name=f"{plan.get('project_name', 'project')}.zip",
            mime="application/zip"
        )

# Footer
st.markdown("---")
st.caption("🤖 Powered by OpenRouter • Built with CodeCompanion Orchestra")
