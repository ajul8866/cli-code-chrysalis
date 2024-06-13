"""Git integration utilities for Chrysalis."""

import subprocess
from pathlib import Path
from typing import List, Optional

from .config import CONFIG


class GitRepo:
    """A wrapper for git commands."""

    def __init__(self, path: str = CONFIG.repo_path):
        self.path = Path(path).resolve()
        if not self.path.is_dir():
            raise ValueError(f"Not a valid git repository: {self.path}")

    def _run_git(self, args: List[str]) -> str:
        """Run a git command and return its stdout."""
        command = ["git", "-C", str(self.path)] + args
        try:
            result = subprocess.run(
                command,
                check=True,
                capture_output=True,
                text=True,
            )
            return result.stdout.strip()
        except subprocess.CalledProcessError as e:
            # Re-raise with more context
            error_message = f"Git command '{' '.join(command)}' failed with error: {e.stderr.strip()}"
            raise RuntimeError(error_message) from e

    def is_dirty(self) -> bool:
        """Check if the repository has uncommitted changes."""
        return bool(self._run_git(["status", "--porcelain"]))

    def get_current_branch(self) -> str:
        """Get the name of the current git branch."""
        return self._run_git(["rev-parse", "--abbrev-ref", "HEAD"])

    def create_snapshot(self, message: str) -> str:
        """Create a new commit as a snapshot of the current state."""
        # Stage all changes
        self._run_git(["add", "."])
        
        # Create the commit
        commit_hash = self._run_git(["commit", "-m", message])
        
        # Return the hash of the new commit
        return self._run_git(["rev-parse", "HEAD"])
        
    def checkout(self, ref: str):
        """Checkout a specific branch or commit."""
        self._run_git(["checkout", ref])

    def get_diff(self, staged: bool = False) -> str:
        """Get the diff of the current state."""
        if staged:
            return self._run_git(["diff", "--cached"])
        return self._run_git(["diff"])
        
    def has_untracked_files(self) -> bool:
        """Check if there are untracked files in the repository."""
        status = self._run_git(["status", "--porcelain"])
        return any(line.startswith("??") for line in status.splitlines())

