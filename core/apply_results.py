"""
Apply results functionality - replaces direct file writing with patch application.

This module handles applying agent results using unified diff patches instead of
writing files directly, integrating with the existing codecompanion.engine infrastructure.
"""

from typing import Dict, Any, Optional
import logging
from pathlib import Path

from codecompanion.engine import apply_patch
from core.patch_manager import patch_manager

logger = logging.getLogger(__name__)


class ApplyOptions:
    """Options for patch application"""
    def __init__(self, dry_run: bool = False, create_backups: bool = True, safe_mode: bool = True):
        self.dry_run = dry_run
        self.create_backups = create_backups
        self.safe_mode = safe_mode


def apply_agent_results(
    patch_schema: Dict[str, Any], 
    options: Optional[ApplyOptions] = None
) -> Dict[str, Any]:
    """
    Apply agent results using unified diff patches.
    
    This replaces the old pattern:
    from utils.file_manager import FileManager
    from core.shell_integration import SafeShellExecutor
    
    # old path: wrote files directly
    for path, content in files_map.items():
        file_manager.update_file(path, content)
        
    With the new pattern:
    from codecompanion.engine import apply_patch  # existing robust applier
    
    # new path: require unified diff and apply once
    diff_text = patch_schema.get("diff_unified", "")
    if not diff_text.strip():
        raise ValueError("Empty unified diff; refusing to apply.")

    # Honor SAFE_MODE/PATCH_MODE if your engine expects them (env/config)
    result = apply_patch(diff_text, dry_run=options.dry_run, create_backups=True)
    return result
    """
    
    options = options or ApplyOptions()
    
    # Validate patch schema
    validation_errors = patch_manager.validate_patch_schema(patch_schema)
    if validation_errors:
        logger.error(f"Invalid patch schema: {validation_errors}")
        return {
            "success": False,
            "error": f"Invalid patch schema: {'; '.join(validation_errors)}",
            "validation_errors": validation_errors
        }
    
    # Extract unified diff
    diff_text = patch_schema.get("diff_unified", "")
    if not diff_text.strip():
        logger.warning("Empty unified diff; nothing to apply")
        return {
            "success": True,
            "message": "No changes to apply (empty diff)",
            "files_changed": [],
            "stats": {"lines_added": 0, "lines_removed": 0}
        }
    
    logger.info(f"Applying patch with {len(diff_text)} characters")
    logger.info(f"Files to change: {[f['file'] for f in patch_schema.get('files_changed', [])]}")
    
    try:
        # Honor SAFE_MODE/PATCH_MODE environment variables if the engine supports them
        # The engine.apply_patch() function handles the actual application
        result = apply_patch(diff_text)
        
        if result.get("code") == 0:
            # Success
            logger.info("Patch applied successfully")
            return {
                "success": True,
                "patch_applied": True,
                "files_changed": patch_schema.get("files_changed", []),
                "stats": {
                    "lines_added": patch_schema.get("lines_added", 0),
                    "lines_removed": patch_schema.get("lines_removed", 0),
                },
                "diff_size": len(diff_text),
                "engine_stdout": result.get("stdout", ""),
                "engine_stderr": result.get("stderr", "")
            }
        else:
            # Failure
            error_msg = result.get("stderr", "Unknown patch application error")
            logger.error(f"Patch application failed: {error_msg}")
            return {
                "success": False,
                "error": f"Patch application failed: {error_msg}",
                "engine_result": result,
                "files_intended": [f['file'] for f in patch_schema.get('files_changed', [])],
                "stats": {
                    "lines_intended_added": patch_schema.get("lines_added", 0),
                    "lines_intended_removed": patch_schema.get("lines_removed", 0),
                }
            }
            
    except Exception as e:
        logger.exception("Exception during patch application")
        return {
            "success": False,
            "error": f"Exception during patch application: {str(e)}",
            "exception": str(e),
            "files_intended": [f['file'] for f in patch_schema.get('files_changed', [])],
        }


def apply_multiple_patches(
    patch_schemas: list[Dict[str, Any]], 
    options: Optional[ApplyOptions] = None,
    fail_fast: bool = True
) -> Dict[str, Any]:
    """Apply multiple patch schemas in sequence"""
    
    options = options or ApplyOptions()
    results = []
    total_files_changed = 0
    total_lines_added = 0
    total_lines_removed = 0
    
    for i, patch_schema in enumerate(patch_schemas):
        logger.info(f"Applying patch {i + 1}/{len(patch_schemas)}")
        
        result = apply_agent_results(patch_schema, options)
        results.append(result)
        
        if result.get("success"):
            stats = result.get("stats", {})
            total_lines_added += stats.get("lines_added", 0)
            total_lines_removed += stats.get("lines_removed", 0)
            total_files_changed += len(result.get("files_changed", []))
        else:
            logger.error(f"Patch {i + 1} failed: {result.get('error')}")
            if fail_fast:
                logger.error("Stopping due to failure (fail_fast=True)")
                break
    
    successful_patches = sum(1 for r in results if r.get("success"))
    
    return {
        "total_patches": len(patch_schemas),
        "successful_patches": successful_patches,
        "failed_patches": len(patch_schemas) - successful_patches,
        "success_rate": successful_patches / len(patch_schemas) if patch_schemas else 0,
        "total_files_changed": total_files_changed,
        "total_lines_added": total_lines_added,
        "total_lines_removed": total_lines_removed,
        "net_lines": total_lines_added - total_lines_removed,
        "results": results,
        "overall_success": successful_patches == len(patch_schemas)
    }