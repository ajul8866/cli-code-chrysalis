"""Core refactoring orchestration logic."""

import logging
import subprocess
from typing import List, Dict, Optional

from .config import Config
from .git_utils import GitUtils
from .analysis import AnalysisEngine
from .lsp_client import LspClient

log = logging.getLogger(__name__)


class Refactor:
    """Orchestrates the refactoring process."""

    def __init__(self, config: Config):
        self.config = config
        self.git = GitUtils()
        self.analysis = AnalysisEngine(config)
        self.lsp = LspClient()

    def _take_snapshot(self) -> None:
        """Creates a pre-refactor git snapshot for rollback."""
        log.info("Creating pre-refactor snapshot...")
        message = "chrysalis: snapshot before automatic refactor"
        try:
            self.git.commit(message=message, allow_empty=True)
        except subprocess.CalledProcessError as e:
            log.error("Failed to create git snapshot: %s", e)
            # Decide if we should abort or continue

    def preview_changes(self, target: str, transformation: str, **kwargs) -> str:
        """Generates a unified diff of planned changes."""
        log.info("Generating preview for transformation '%s' on '%s'", transformation, target)
        plan = self._create_refactor_plan(target, transformation, **kwargs)
        # The core of this function will involve using the diff library.
        # Placeholder for now.
        return "--- a/example.py\n+++ b/example.py\n@@ -1,1 +1,1 @@\n-old_code\n+new_code"

    def execute(self, target: str, transformation: str, **kwargs) -> bool:
        """Executes a refactoring transformation."""
        # Plan is a list of (file_path, edits) tuples
        plan = self._create_refactor_plan(target, transformation, **kwargs)
        if not plan:
            log.warning("Refactor plan is empty. Nothing to do.")
            return False

        if self.config.snapshot_before_refactor:
            self._take_snapshot()

        # Apply edits to the plan
        # This will likely involve applying edits via the LSP client
        # and writing files.
        log.info("Executing refactor plan...")
        for file_path, edits in plan.items():
            log.debug("Applying %d edits to %s", len(edits), file_path)
            # self.lsp.apply_edits(file_path, edits)
            # with open(file_path, 'w') as f: f.write(new_content)

        return True

    def _create_refactor_plan(self, target: str, transformation: str, **kwargs) -> Dict[str, List]:
        """Creates a plan of changes to be made."""
        log.info("Creating refactor plan...")
        # This is the core logic that will use the analysis engine and LSP client.
        # It will identify the target, collect the required edits from the LSP,
        # and return a structured plan.
        # Placeholder for now.
        return {"example.py": [{"range": {"start": {"line": 0, "character": 0}, "end": {"line": 0, "character": 3}}, "newText": "def"}]}

    def rollback(self) -> None:
        """Rolls back to the last chrysalis snapshot."""
        log.info("Rolling back to last chrysalis snapshot...")
        try:
            self.git.reset_hard(target="HEAD~1")
        except subprocess.CalledProcessError as e:
            log.error("Failed to rollback: %s", e)
            raise
