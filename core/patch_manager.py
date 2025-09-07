"""
Patch-based management for CodeCompanion - replaces file-based workflows with unified diff handling.

This manager orchestrates code generation agents to produce CodePatchSchema instances
and applies them using the existing engine infrastructure.
"""

from typing import Dict, Any, List, Optional
from pathlib import Path
import logging
from datetime import datetime

from codecompanion.engine import apply_patch
from cc.diff_generator import read_text_if_exists

logger = logging.getLogger(__name__)


class PatchManager:
    """
    Manages patch-based code generation workflow.
    Replaces the old file-based approach with unified diff handling.
    """

    def __init__(self, base_path: Optional[Path] = None):
        self.base_path = base_path or Path.cwd()
        self.applied_patches: List[Dict[str, Any]] = []
        self.patch_history: List[Dict[str, Any]] = []
        
    def coordinate_code_generation(self, code_agent, task_payload: Dict[str, Any]) -> Dict[str, Any]:
        """
        Coordinate with coding agents to produce patches instead of whole files.
        
        This replaces the old pattern of:
        result = code_agent.produce_files(task_payload)
        
        With the new pattern that requires CodePatchSchema:
        patch_schema = code_agent.produce_patch(task_payload)
        """
        
        # Ensure the agent has the new produce_patch method
        if not hasattr(code_agent, 'produce_patch'):
            raise RuntimeError(
                f"Coding agent {type(code_agent).__name__} does not implement produce_patch(). "
                "Please update the agent to emit CodePatchSchema with unified diff."
            )
        
        # Get patch schema from agent
        patch_schema = code_agent.produce_patch(task_payload)
        
        # Validate patch schema structure
        if not patch_schema or "diff_unified" not in patch_schema:
            raise RuntimeError(
                f"Coding agent {type(code_agent).__name__} did not return a valid patch schema "
                "with unified diff. Expected: {diff_unified: str, files_changed: [...], ...}"
            )
        
        logger.info(f"Received patch schema from {type(code_agent).__name__}")
        logger.info(f"Files changed: {len(patch_schema.get('files_changed', []))}")
        logger.info(f"Lines added: {patch_schema.get('lines_added', 0)}")
        logger.info(f"Lines removed: {patch_schema.get('lines_removed', 0)}")
        
        return patch_schema
    
    def apply_patch_schema(
        self, 
        patch_schema: Dict[str, Any], 
        dry_run: bool = False,
        create_backups: bool = True
    ) -> Dict[str, Any]:
        """
        Apply a patch schema using the existing engine infrastructure.
        
        This replaces the old pattern of writing files directly:
        for path, content in files_map.items():
            file_manager.update_file(path, content)
            
        With the new pattern that applies unified diffs:
        result = apply_patch(diff_text, dry_run=options.dry_run, create_backups=True)
        """
        
        diff_text = patch_schema.get("diff_unified", "")
        if not diff_text.strip():
            raise ValueError("Empty unified diff; refusing to apply.")
        
        logger.info(f"Applying patch with {len(diff_text)} characters")
        
        try:
            # Use existing robust patch applier
            result = apply_patch(diff_text)
            
            if result.get("code") == 0:
                # Success - log the applied patch
                patch_record = {
                    "timestamp": datetime.now().isoformat(),
                    "files_changed": patch_schema.get("files_changed", []),
                    "lines_added": patch_schema.get("lines_added", 0),
                    "lines_removed": patch_schema.get("lines_removed", 0),
                    "diff_size": len(diff_text),
                    "success": True,
                    "stdout": result.get("stdout", ""),
                    "stderr": result.get("stderr", "")
                }
                self.applied_patches.append(patch_record)
                self.patch_history.append(patch_record)
                
                logger.info("Patch applied successfully")
                return {
                    "success": True,
                    "patch_applied": True,
                    "files_changed": patch_schema.get("files_changed", []),
                    "stats": {
                        "lines_added": patch_schema.get("lines_added", 0),
                        "lines_removed": patch_schema.get("lines_removed", 0),
                    },
                    "engine_result": result
                }
            else:
                # Failure - log the error
                error_record = {
                    "timestamp": datetime.now().isoformat(),
                    "files_changed": patch_schema.get("files_changed", []),
                    "diff_size": len(diff_text),
                    "success": False,
                    "error": result.get("stderr", "Unknown error"),
                    "stdout": result.get("stdout", ""),
                    "stderr": result.get("stderr", "")
                }
                self.patch_history.append(error_record)
                
                logger.error(f"Patch application failed: {result.get('stderr', 'Unknown error')}")
                return {
                    "success": False,
                    "patch_applied": False,
                    "error": result.get("stderr", "Patch application failed"),
                    "engine_result": result
                }
                
        except Exception as e:
            error_msg = f"Exception during patch application: {str(e)}"
            logger.error(error_msg)
            
            error_record = {
                "timestamp": datetime.now().isoformat(),
                "files_changed": patch_schema.get("files_changed", []),
                "diff_size": len(diff_text),
                "success": False,
                "error": error_msg,
                "exception": str(e)
            }
            self.patch_history.append(error_record)
            
            return {
                "success": False,
                "patch_applied": False,
                "error": error_msg,
                "exception": str(e)
            }
    
    def get_patch_stats(self) -> Dict[str, Any]:
        """Get statistics about applied patches"""
        successful_patches = [p for p in self.patch_history if p.get("success")]
        failed_patches = [p for p in self.patch_history if not p.get("success")]
        
        total_lines_added = sum(p.get("lines_added", 0) for p in successful_patches)
        total_lines_removed = sum(p.get("lines_removed", 0) for p in successful_patches)
        
        return {
            "total_patches": len(self.patch_history),
            "successful_patches": len(successful_patches),
            "failed_patches": len(failed_patches),
            "success_rate": len(successful_patches) / len(self.patch_history) if self.patch_history else 0,
            "total_lines_added": total_lines_added,
            "total_lines_removed": total_lines_removed,
            "net_lines": total_lines_added - total_lines_removed
        }
    
    def validate_patch_schema(self, patch_schema: Dict[str, Any]) -> List[str]:
        """Validate a patch schema structure"""
        errors = []
        
        if not isinstance(patch_schema, dict):
            errors.append("Patch schema must be a dictionary")
            return errors
        
        # Required fields
        required_fields = ["diff_unified", "files_changed", "lines_added", "lines_removed"]
        for field in required_fields:
            if field not in patch_schema:
                errors.append(f"Missing required field: {field}")
        
        # Type validation
        if "diff_unified" in patch_schema and not isinstance(patch_schema["diff_unified"], str):
            errors.append("diff_unified must be a string")
        
        if "files_changed" in patch_schema and not isinstance(patch_schema["files_changed"], list):
            errors.append("files_changed must be a list")
        
        if "lines_added" in patch_schema and not isinstance(patch_schema["lines_added"], int):
            errors.append("lines_added must be an integer")
        
        if "lines_removed" in patch_schema and not isinstance(patch_schema["lines_removed"], int):
            errors.append("lines_removed must be an integer")
        
        # Validate files_changed structure
        if "files_changed" in patch_schema:
            for i, file_change in enumerate(patch_schema["files_changed"]):
                if not isinstance(file_change, dict):
                    errors.append(f"files_changed[{i}] must be a dictionary")
                    continue
                
                required_file_fields = ["file", "diff_unified", "lines_added", "lines_removed"]
                for field in required_file_fields:
                    if field not in file_change:
                        errors.append(f"files_changed[{i}] missing field: {field}")
        
        return errors


# Global patch manager instance
patch_manager = PatchManager()


def coordinate_code_generation(code_agent, task_payload: Dict[str, Any]) -> Dict[str, Any]:
    """Helper function for coordinating code generation with patch output"""
    return patch_manager.coordinate_code_generation(code_agent, task_payload)


def apply_code_patches(patch_schema: Dict[str, Any], dry_run: bool = False) -> Dict[str, Any]:
    """Helper function for applying code patches"""
    return patch_manager.apply_patch_schema(patch_schema, dry_run=dry_run)