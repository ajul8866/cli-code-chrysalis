"""Core refactoring logic for applying transformations."""

import logging
from pathlib import Path
from typing import Dict, List, Optional, Union

from chrysalis.analysis import analyze_dependencies, RefactorAction
from chrysalis.git_utils import create_commit
from chrysalis.lsp_client import LSPClient

log = logging.getLogger(__name__)


class RefactorEngine:
    """The engine that executes refactoring actions."""

    def __init__(
        self,
        repo_path: Path,
        lsp_client: LSPClient,
    ):
        self.repo_path = repo_path
        self.lsp_client = lsp_client

    def _execute_action(self, action: RefactorAction) -> bool:
        """Executes a single refactoring action via the LSP."""
        log.info(
            "Applying '%s' to '%s'",
            action.action_type,
            action.file_path.relative_to(self.repo_path),
        )
        # In a real implementation, this would call the correct LSP method
        # like textDocument/rename, textDocument/codeAction, etc.
        # For now, we'll simulate success.
        # actual_changes = self.lsp_client.apply_refactor(action)
        # ...
        return True

    def execute(
        self,
        actions: List[RefactorAction],
        commit_message: str,
        preview: bool = False,
        snapshot: bool = True,
    ) -> Dict[str, bool]:
        """
        Executes a list of refactoring actions.

        Args:
            actions: A list of RefactorAction objects to apply.
            commit_message: The message for the snapshot commit.
            preview: If True, only generate a diff without applying changes.
            snapshot: If True, create a git commit before applying changes.

        Returns:
            A dictionary mapping file paths to a boolean indicating
            if the refactoring was successful for that file.
        """
        log.info("Starting refactoring process with %d actions.", len(actions))
        results: Dict[str, bool] = {}

        # 1. Analyze impact if actions aren't pre-analyzed
        # This is a placeholder, as actions are assumed to be pre-analyzed for now.
        log.debug("Performing dependency analysis...")
        impacted_files = analyze_dependencies(
            [Path(a.file_path) for a in actions], self.repo_path
        )
        log.info("Refactoring will impact %d files.", len(impacted_files))

        # 2. Generate preview diff if requested
        if preview:
            log.warning("Preview mode is not yet fully implemented.")
            # TODO: Implement unified diff generation from planned changes
            return {str(action.file_path): True for action in actions}

        # 3. Create snapshot for rollback
        if snapshot:
            try:
                create_commit(self.repo_path, commit_message)
                log.info("Created snapshot commit for rollback.")
            except Exception as e:
                log.error("Failed to create snapshot commit: %s", e)
                # Decide if we should abort or proceed without snapshot

        # 4. Execute the actions
        for action in actions:
            try:
                success = self._execute_action(action)
                results[str(action.file_path)] = success
                if not success:
                    log.error(
                        "Failed to apply action %s to %s",
                        action.action_type,
                        action.file_path,
                    )
            except Exception as e:
                log.error(
                    "Exception applying action %s to %s: %s",
                    action.action_type,
                    action.file_path,
                    e,
                )
                results[str(action.file_path)] = False

        log.info("Refactoring complete. Results: %s", results)
        return results
