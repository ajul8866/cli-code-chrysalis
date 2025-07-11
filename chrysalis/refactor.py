"""Core refactoring logic for Chrysalis.

This module contains the `RefactorEngine` class, which orchestrates the
refactoring process. It uses the `AnalysisEngine` to understand the codebase,
`GitUtils` to manage snapshots, and applies transformations to the source files.
"""

import difflib
import logging
from pathlib import Path
from typing import Dict, List, Optional, Tuple

from chrysalis.analysis import AnalysisEngine
from chrysalis.config import Config
from chrysalis.git_utils import GitUtils

log = logging.getLogger(__name__)


class RefactorError(Exception):
    """Raised when a refactoring operation fails."""


class RefactorEngine:
    """Orchestrates the application of refactoring transformations."""

    def __init__(
        self,
        config: Config,
        analysis_engine: AnalysisEngine,
        git_utils: GitUtils,
    ):
        """Initialize the refactor engine.

        Args:
            config: The project configuration.
            analysis_engine: A static analysis engine instance.
            git_utils: A git utility instance for managing snapshots.
        """
        self.config = config
        self.analysis_engine = analysis_engine
        self.git = git_utils
        self.planned_changes: Dict[Path, Tuple[str, str]] = {}

    def _generate_diff(self, original: str, modified: str, file_path: Path) -> str:
        """Generate a unified diff for a single file.

        Args:
            original: The original file content.
            modified: The modified file content.
            file_path: The path to the file.

        Returns:
            A string containing the unified diff.
        """
        diff_lines = difflib.unified_diff(
            original.splitlines(keepends=True),
            modified.splitlines(keepends=True),
            fromfile=f"a/{file_path}",
            tofile=f"b/{file_path}",
            lineterm="",
        )
        return "".join(diff_lines)

    async def preview(self, transformation: Dict) -> str:
        """Preview the changes of a transformation without applying them.

        Args:
            transformation: A dictionary defining the transformation to apply.
                               Example: {'type': 'rename', 'file': '...', ...}

        Returns:
            A unified diff string of all planned changes.
        """
        log.info("Generating preview for transformation: %s", transformation.get("type"))
        self.planned_changes.clear()

        # In a full implementation, this would dispatch to different transformation handlers.
        # For now, we'll stub out a 'rename_variable' transformation.
        if transformation["type"] == "rename_variable":
            await self._plan_rename_variable(transformation)
        else:
            raise RefactorError(f"Unsupported transformation type: {transformation['type']}")

        if not self.planned_changes:
            return "No changes planned.\n"

        full_diff = []
        for file_path, (original, modified) in sorted(self.planned_changes.items()):
            diff = self._generate_diff(original, modified, file_path)
            if diff:
                full_diff.append(diff)

        return "\n".join(full_diff)

    async def apply(self, transformation: Dict) -> bool:
        """Apply a refactoring transformation to the codebase.

        This method first creates a git snapshot, then applies the planned changes.

        Args:
            transformation: A dictionary defining the transformation.

        Returns:
            True if the refactoring was successful, False otherwise.
        """
        log.info("Applying transformation: %s", transformation.get("type"))
        # Re-run the planning phase to ensure `planned_changes` is populated.
        await self.preview(transformation)

        if not self.planned_changes:
            log.info("No changes to apply.")
            return True

        # Create a git snapshot before making changes.
        self.git.create_snapshot(
            f"chrysalis: pre-refactor snapshot for '{transformation.get('type')}'"
        )

        # Apply changes to the file system.
        try:
            for file_path, (_, modified_content) in self.planned_changes.items():
                log.debug("Writing changes to %s", file_path)
                file_path.write_text(modified_content, encoding="utf-8")
            return True
        except OSError as e:
            log.error("Failed to write changes to disk: %s", e)
            # Attempt to roll back by discarding changes.
            self.git.discard_changes()
            return False

    async def _plan_rename_variable(self, params: Dict):
        """Plan a 'rename variable' transformation."""
        # A placeholder for a real implementation. This would involve:
        # 1. Using the analysis engine to find all references of the variable.
        # 2. For each reference, reading the file, modifying the line, and storing the new content.
        file_path = Path(params["file"])
        if not file_path.exists() or not file_path.is_file():
            raise RefactorError(f"File not found: {file_path}")

        original_content = file_path.read_text(encoding="utf-8")
        original_name = params["name"]
        new_name = params["new_name"]
        line = params["line"]
        char = params["char"]

        # Find all references using the analysis engine.
        references = await self.analysis_engine.find_references(
            str(file_path.resolve()), line, char
        )
        if not references:
            log.warning("No references found for '%s' at %s:%d", original_name, file_path, line)
            return

        # Group references by file for efficient modification.
        ref_map: Dict[Path, List[Dict]] = {}
        for ref in references:
            ref_path = Path(ref["file"])
            if ref_path not in ref_map:
                ref_map[ref_path] = []
            ref_map[ref_path].append(ref)

        for ref_path, refs in ref_map.items():
            try:
                content = ref_path.read_text(encoding="utf-8")
                lines = content.splitlines()
                # Apply changes in reverse order to avoid messing up line numbers.
                for ref in sorted(refs, key=lambda r: r["line"], reverse=True):
                    ref_line = lines[ref["line"]]
                    # This is a very naive replacement. A real tool would need AST-level accuracy.
                    # This is a placeholder to demonstrate the workflow.
                    # A better approach: use regex or an LSP text edit.
                    start_col = ref["char"]
                    end_col = start_col + len(original_name)
                    modified_line = ref_line[:start_col] + new_name + ref_line[end_col:]
                    lines[ref["line"]] = modified_line

                modified_content = "\n".join(lines)
                self.planned_changes[ref_path] = (content, modified_content)

            except OSError as e:
                raise RefactorError(f"Could not process file {ref_path}: {e}")
