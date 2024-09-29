"""Core refactoring engine and transformation implementations."""

import logging
from difflib import unified_diff
from typing import List, Dict, Any

from .analysis import AnalysisEngine, Symbol
from .git_utils import create_snapshot_commit
from .config import Config

log = logging.getLogger(__name__)


class RefactorEngine:
    """Manages the application of refactoring transformations."""

    def __init__(self, analysis_engine: AnalysisEngine, config: Config):
        self.analysis = analysis_engine
        self.config = config

    def preview_changes(self, transformations: List[Dict[str, Any]]) -> str:
        """Generates a unified diff of all planned changes."""
        diffs = []
        for transform in transformations:
            original_content = self._read_file(transform['uri'])
            modified_content = self._apply_transformation(original_content, transform)
            diff = unified_diff(
                original_content.splitlines(keepends=True),
                modified_content.splitlines(keepends=True),
                fromfile=f"a/{transform['uri']}",
                tofile=f"b/{transform['uri']}",
                lineterm='',
            )
            diffs.append("\n".join(diff))
        return "\n".join(diffs)

    def apply_refactorings(
        self,
        transformations: List[Dict[str, Any]],
        commit_message: str = "chrysalis: apply refactorings"
    ) -> bool:
        """Applies a list of refactorings, with a pre-commit snapshot."""
        if not self.config.dry_run:
            log.info("Creating pre-refactor snapshot commit...")
            create_snapshot_commit(self.config.repo_root, commit_message)

        log.info("Applying %d refactorings...", len(transformations))
        try:
            for transform in transformations:
                if not self.config.dry_run:
                    self._write_file(transform['uri'], transform['new_content'])
                else:
                    log.info("DRY RUN: Would write changes to %s", transform['uri'])
            return True
        except Exception as e:
            log.error("Refactoring failed: %s", e)
            # TODO: Implement rollback logic
            return False

    def _apply_transformation(self, content: str, transform: Dict[str, Any]) -> str:
        """Applies a single transformation to the given content."""
        # This is a placeholder for a real implementation.
        # A real implementation would use an LSP to apply text edits.
        # The `transform` dict would contain the LSP text edit objects.
        log.debug("Applying transformation: %s", transform['type'])
        # For now, just return the new content if it exists.
        return transform.get('new_content', content)

    def _read_file(self, uri: str) -> str:
        """Reads file content from disk."""
        path = self.analysis._uri_to_path(uri)
        with open(path, 'r', encoding='utf-8') as f:
            return f.read()

    def _write_file(self, uri: str, content: str):
        """Writes new content to the file."""
        path = self.analysis._uri_to_path(uri)
        with open(path, 'w', encoding='utf-8') as f:
            f.write(content)


class Transformation:
    """Represents a single refactoring operation."""

    def __init__(self, transform_type: str, params: Dict[str, Any]):
        self.type = transform_type
        self.params = params

    # Static factory methods for common transformations
    @staticmethod
    def rename(old_name: str, new_name: str, symbol: Symbol) -> 'Transformation':
        """Creates a 'rename' transformation."""
        return Transformation(
            "rename",
            {
                "old_name": old_name,
                "new_name": new_name,
                "symbol": symbol,
            },
        )

    @staticmethod
    def extract_method(
        range: Dict[str, Any], new_name: str
    ) -> 'Transformation':
        """Creates an 'extract method' transformation."""
        return Transformation(
            "extract_method",
            {
                "range": range,
                "new_name": new_name,
            },
        )
