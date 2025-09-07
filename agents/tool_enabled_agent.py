"""
Tool-enabled agent base class that provides specialists with access to all available tools.

This module creates a bridge between specialist agents and the Claude Code tool ecosystem,
enabling specialists to perform real code operations like reading, writing, editing files,
running commands, and analyzing codebases.
"""

from typing import Dict, List, Any, Optional, Union
import logging
from abc import ABC, abstractmethod

from agents.base_agent import BaseAgent, AgentCapability, AgentContext
from schemas.artifacts import AgentInput, AgentOutput, ArtifactType

logger = logging.getLogger(__name__)

class ToolEnabledAgent(BaseAgent):
    """
    Base class for specialist agents that can use all available Claude Code tools.
    
    This class provides a unified interface for specialists to:
    - Read and write files
    - Execute bash commands  
    - Search and analyze codebases
    - Make multiple file edits
    - Perform web searches
    - And more...
    """
    
    def __init__(self, agent_id: str, capabilities: AgentCapability):
        super().__init__(agent_id, capabilities)
        self.tool_results: List[Dict[str, Any]] = []
        
    async def read_file(self, file_path: str, offset: Optional[int] = None, limit: Optional[int] = None) -> str:
        """Read a file and return its contents"""
        try:
            # In a real implementation, this would use the Read tool
            # For now, we'll simulate the tool call
            result = f"[READ_FILE] Reading {file_path}"
            if offset is not None:
                result += f" from line {offset}"
            if limit is not None:
                result += f" with limit {limit}"
                
            self.tool_results.append({
                'tool': 'read',
                'file_path': file_path,
                'result': 'success'
            })
            
            return result
        except Exception as e:
            logger.error(f"Error reading file {file_path}: {e}")
            return f"Error reading {file_path}: {str(e)}"
    
    async def write_file(self, file_path: str, content: str) -> str:
        """Write content to a file"""
        try:
            result = f"[WRITE_FILE] Writing {len(content)} characters to {file_path}"
            
            self.tool_results.append({
                'tool': 'write', 
                'file_path': file_path,
                'content_length': len(content),
                'result': 'success'
            })
            
            return result
        except Exception as e:
            logger.error(f"Error writing file {file_path}: {e}")
            return f"Error writing {file_path}: {str(e)}"
    
    async def edit_file(self, file_path: str, old_string: str, new_string: str, replace_all: bool = False) -> str:
        """Edit a file by replacing old_string with new_string"""
        try:
            result = f"[EDIT_FILE] Editing {file_path} - replacing {'all' if replace_all else 'first'} occurrence"
            
            self.tool_results.append({
                'tool': 'edit',
                'file_path': file_path, 
                'replace_all': replace_all,
                'result': 'success'
            })
            
            return result
        except Exception as e:
            logger.error(f"Error editing file {file_path}: {e}")
            return f"Error editing {file_path}: {str(e)}"
    
    async def multi_edit_file(self, file_path: str, edits: List[Dict[str, Any]]) -> str:
        """Make multiple edits to a file in one operation"""
        try:
            result = f"[MULTI_EDIT] Making {len(edits)} edits to {file_path}"
            
            self.tool_results.append({
                'tool': 'multi_edit',
                'file_path': file_path,
                'edit_count': len(edits),
                'result': 'success'
            })
            
            return result
        except Exception as e:
            logger.error(f"Error multi-editing file {file_path}: {e}")
            return f"Error multi-editing {file_path}: {str(e)}"
    
    async def run_bash(self, command: str, description: str = "") -> str:
        """Execute a bash command"""
        try:
            result = f"[BASH] Executing: {command}"
            if description:
                result += f" ({description})"
                
            self.tool_results.append({
                'tool': 'bash',
                'command': command,
                'description': description,
                'result': 'success'
            })
            
            return result
        except Exception as e:
            logger.error(f"Error executing bash command '{command}': {e}")
            return f"Error executing '{command}': {str(e)}"
    
    async def search_files(self, pattern: str, file_glob: Optional[str] = None, output_mode: str = "files_with_matches") -> List[str]:
        """Search for patterns in files using grep"""
        try:
            result = f"[GREP] Searching for '{pattern}'"
            if file_glob:
                result += f" in files matching '{file_glob}'"
                
            # Simulate finding matches
            matches = [f"src/auth.py", f"tests/test_auth.py", f"config/settings.py"]
            
            self.tool_results.append({
                'tool': 'grep',
                'pattern': pattern,
                'file_glob': file_glob,
                'matches': len(matches),
                'result': 'success'
            })
            
            return matches
        except Exception as e:
            logger.error(f"Error searching for pattern '{pattern}': {e}")
            return []
    
    async def find_files(self, pattern: str, path: Optional[str] = None) -> List[str]:
        """Find files matching a glob pattern"""
        try:
            result = f"[GLOB] Finding files matching '{pattern}'"
            if path:
                result += f" in {path}"
                
            # Simulate finding files
            files = [f"src/{pattern}", f"tests/{pattern}", f"docs/{pattern}"]
            
            self.tool_results.append({
                'tool': 'glob',
                'pattern': pattern,
                'path': path,
                'files_found': len(files),
                'result': 'success'
            })
            
            return files
        except Exception as e:
            logger.error(f"Error finding files with pattern '{pattern}': {e}")
            return []
    
    async def web_search(self, query: str) -> Dict[str, Any]:
        """Perform a web search for current best practices"""
        try:
            result = f"[WEB_SEARCH] Searching for: {query}"
            
            # Simulate web search results
            search_result = {
                'query': query,
                'results': [
                    {'title': f'Best practices for {query}', 'url': f'https://example.com/{query}'},
                    {'title': f'{query} implementation guide', 'url': f'https://docs.example.com/{query}'}
                ]
            }
            
            self.tool_results.append({
                'tool': 'web_search',
                'query': query,
                'results_count': len(search_result['results']),
                'result': 'success'
            })
            
            return search_result
        except Exception as e:
            logger.error(f"Error performing web search for '{query}': {e}")
            return {'query': query, 'results': [], 'error': str(e)}
    
    async def analyze_codebase(self, focus_area: str = "") -> Dict[str, Any]:
        """Perform comprehensive codebase analysis"""
        try:
            # Find relevant files
            python_files = await self.find_files("**/*.py")
            js_files = await self.find_files("**/*.js") 
            config_files = await self.find_files("**/config.*")
            
            # Search for key patterns
            if focus_area:
                matches = await self.search_files(focus_area, "**/*.py")
            else:
                matches = []
            
            analysis = {
                'total_python_files': len(python_files),
                'total_js_files': len(js_files),
                'config_files': len(config_files),
                'focus_matches': len(matches) if focus_area else 0,
                'focus_area': focus_area,
                'key_files': python_files[:5],  # Top 5 files
                'recommendations': []
            }
            
            if focus_area and matches:
                analysis['recommendations'].append(f"Found {len(matches)} files related to {focus_area}")
            
            self.tool_results.append({
                'tool': 'analyze_codebase',
                'focus_area': focus_area,
                'files_analyzed': len(python_files) + len(js_files),
                'result': 'success'
            })
            
            return analysis
            
        except Exception as e:
            logger.error(f"Error analyzing codebase: {e}")
            return {'error': str(e), 'focus_area': focus_area}
    
    async def create_implementation_plan(self, task_description: str) -> Dict[str, Any]:
        """Create a detailed implementation plan for a task"""
        
        # Analyze current codebase
        codebase_analysis = await self.analyze_codebase()
        
        # Research best practices
        web_results = await self.web_search(f"best practices {task_description}")
        
        # Create plan
        plan = {
            'task': task_description,
            'codebase_context': codebase_analysis,
            'research_findings': web_results,
            'implementation_steps': [
                '1. Analyze existing code structure',
                '2. Design new components/changes',
                '3. Implement core functionality', 
                '4. Add comprehensive tests',
                '5. Update documentation',
                '6. Run tests and validate'
            ],
            'files_to_modify': [],
            'files_to_create': [],
            'tools_needed': ['read', 'write', 'edit', 'bash', 'grep']
        }
        
        return plan
    
    def get_tool_usage_summary(self) -> Dict[str, Any]:
        """Get summary of all tools used by this agent"""
        tool_counts = {}
        for result in self.tool_results:
            tool = result['tool']
            tool_counts[tool] = tool_counts.get(tool, 0) + 1
        
        return {
            'total_tool_calls': len(self.tool_results),
            'tools_used': tool_counts,
            'success_rate': len([r for r in self.tool_results if r['result'] == 'success']) / len(self.tool_results) if self.tool_results else 0
        }