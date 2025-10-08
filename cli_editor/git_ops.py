"""
Git integration for CLI code editor.
"""

import subprocess
from pathlib import Path
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime

class GitOperationError(Exception):
    """Exception raised for git operation errors"""
    pass

class GitOps:
    """Git operations for version control integration"""
    
    def __init__(self, workspace: str = "."):
        self.workspace = Path(workspace).resolve()
        self._ensure_git_repo()
    
    def _ensure_git_repo(self):
        """Ensure workspace is a git repository"""
        git_dir = self.workspace / ".git"
        if not git_dir.exists():
            try:
                self._run_git("init")
            except:
                pass  # Not critical if git is not available
    
    def _run_git(self, *args, check: bool = True) -> Tuple[str, str, int]:
        """Run git command and return (stdout, stderr, returncode)"""
        cmd = ["git", "-C", str(self.workspace)] + list(args)
        
        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=30
            )
            
            if check and result.returncode != 0:
                raise GitOperationError(f"Git command failed: {result.stderr}")
            
            return result.stdout.strip(), result.stderr.strip(), result.returncode
        
        except subprocess.TimeoutExpired:
            raise GitOperationError("Git command timed out")
        except FileNotFoundError:
            raise GitOperationError("Git not found. Please install git.")
        except Exception as e:
            raise GitOperationError(f"Git error: {e}")
    
    def status(self) -> Dict[str, Any]:
        """Get git status"""
        stdout, _, _ = self._run_git("status", "--porcelain")
        
        modified = []
        added = []
        deleted = []
        untracked = []
        
        for line in stdout.splitlines():
            if not line.strip():
                continue
            
            status_code = line[:2]
            file_path = line[3:]
            
            if status_code.strip() == "M":
                modified.append(file_path)
            elif status_code.strip() == "A":
                added.append(file_path)
            elif status_code.strip() == "D":
                deleted.append(file_path)
            elif status_code.strip() == "??":
                untracked.append(file_path)
        
        return {
            "modified": modified,
            "added": added,
            "deleted": deleted,
            "untracked": untracked,
            "clean": not any([modified, added, deleted, untracked])
        }
    
    def add(self, files: Optional[List[str]] = None) -> Dict[str, Any]:
        """Stage files for commit"""
        if files is None:
            # Add all
            stdout, _, _ = self._run_git("add", "-A")
        else:
            # Add specific files
            stdout, _, _ = self._run_git("add", *files)
        
        return {"success": True, "files": files or ["all"]}
    
    def commit(self, message: str, author: Optional[str] = None) -> Dict[str, Any]:
        """Create a commit"""
        args = ["commit", "-m", message]
        
        if author:
            args.extend(["--author", author])
        
        stdout, _, _ = self._run_git(*args)
        
        # Get commit hash
        commit_hash, _, _ = self._run_git("rev-parse", "HEAD")
        
        return {
            "success": True,
            "commit": commit_hash[:8],
            "message": message,
            "output": stdout
        }
    
    def create_branch(self, branch_name: str, checkout: bool = True) -> Dict[str, Any]:
        """Create a new branch"""
        try:
            if checkout:
                self._run_git("checkout", "-b", branch_name)
            else:
                self._run_git("branch", branch_name)
            
            return {
                "success": True,
                "branch": branch_name,
                "checked_out": checkout
            }
        
        except GitOperationError as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def checkout(self, branch_or_commit: str) -> Dict[str, Any]:
        """Checkout a branch or commit"""
        stdout, _, _ = self._run_git("checkout", branch_or_commit)
        
        return {
            "success": True,
            "checked_out": branch_or_commit,
            "output": stdout
        }
    
    def current_branch(self) -> str:
        """Get current branch name"""
        stdout, _, _ = self._run_git("branch", "--show-current")
        return stdout
    
    def list_branches(self) -> List[str]:
        """List all branches"""
        stdout, _, _ = self._run_git("branch")
        
        branches = []
        for line in stdout.splitlines():
            branch = line.strip().lstrip("* ")
            if branch:
                branches.append(branch)
        
        return branches
    
    def diff(self, file_path: Optional[str] = None, staged: bool = False) -> str:
        """Show diff for file or all changes"""
        args = ["diff"]
        
        if staged:
            args.append("--staged")
        
        if file_path:
            args.append(file_path)
        
        stdout, _, _ = self._run_git(*args)
        return stdout
    
    def log(self, limit: int = 10, oneline: bool = True) -> List[Dict[str, str]]:
        """Get commit log"""
        if oneline:
            format_str = "%h|%an|%ar|%s"
            stdout, _, _ = self._run_git("log", f"-{limit}", f"--pretty=format:{format_str}")
            
            commits = []
            for line in stdout.splitlines():
                if not line.strip():
                    continue
                
                parts = line.split("|", 3)
                if len(parts) == 4:
                    commits.append({
                        "hash": parts[0],
                        "author": parts[1],
                        "date": parts[2],
                        "message": parts[3]
                    })
            
            return commits
        else:
            stdout, _, _ = self._run_git("log", f"-{limit}")
            return [{"output": stdout}]
    
    def push(self, remote: str = "origin", branch: Optional[str] = None, 
             set_upstream: bool = False) -> Dict[str, Any]:
        """Push commits to remote"""
        args = ["push"]
        
        if set_upstream:
            args.append("-u")
        
        args.append(remote)
        
        if branch:
            args.append(branch)
        
        try:
            stdout, stderr, _ = self._run_git(*args)
            
            return {
                "success": True,
                "output": stdout or stderr
            }
        
        except GitOperationError as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def pull(self, remote: str = "origin", branch: Optional[str] = None) -> Dict[str, Any]:
        """Pull changes from remote"""
        args = ["pull", remote]
        
        if branch:
            args.append(branch)
        
        try:
            stdout, stderr, _ = self._run_git(*args)
            
            return {
                "success": True,
                "output": stdout or stderr
            }
        
        except GitOperationError as e:
            return {
                "success": False,
                "error": str(e)
            }
    
    def create_rollback_tag(self, prefix: str = "cc") -> str:
        """Create a rollback tag for easy reversion"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        tag_name = f"{prefix}_rollback_{timestamp}"
        
        # Ensure everything is committed
        status = self.status()
        if not status["clean"]:
            self.add()
            self.commit(f"Auto-checkpoint before {prefix}")
        
        # Create tag
        self._run_git("tag", tag_name)
        
        return tag_name
    
    def rollback_to_tag(self, tag: str) -> Dict[str, Any]:
        """Rollback to a specific tag"""
        try:
            self._run_git("reset", "--hard", tag)
            
            return {
                "success": True,
                "tag": tag
            }
        
        except GitOperationError as e:
            return {
                "success": False,
                "error": str(e)
            }
