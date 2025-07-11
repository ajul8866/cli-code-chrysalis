"""Static analysis engine for Chrysalis.

This module provides the `AnalysisEngine` class, which is responsible for
interacting with a Language Server Protocol (LSP) server to understand
the structure of a project, locate symbols, and identify dependencies
between files.
"""

import asyncio
import json
import logging
from typing import Any, Dict, List, Optional

from chrysalis.lsp_client import LspClient

log = logging.getLogger(__name__)


class AnalysisError(Exception):
    """Raised when static analysis fails."""


class AnalysisEngine:
    """Analyzes a codebase using an LSP server.

    The engine connects to a language server for a given file extension
    and provides methods to inspect the code, such as finding definitions,
    references, and dependencies.
    """

    def __init__(
        self,
        client: LspClient,
        root_path: str,
    ):
        """Initialize the analysis engine.

        Args:
            client: A connected and initialized LSP client.
            root_path: The root path of the project being analyzed.
        """
        self.client = client
        self.root_path = root_path
        self.dependency_graph: Dict[str, Dict[str, List[str]]] = {}

    async def find_definition(self, file_path: str, line: int, char: int) -> Optional[Dict[str, Any]]:
        """Find the definition of the symbol at the given position.

        Args:
            file_path: The absolute path to the file.
            line: The 0-based line number.
            char: The 0-based character offset.

        Returns:
            A dictionary representing the location of the definition,
            or None if not found.
        """
        try:
            params = {
                "textDocument": {"uri": f"file://{file_path}"},
                "position": {"line": line, "character": char},
            }
            response = await self.client.send_request("textDocument/definition", params)
            if not response:
                return None
            # For simplicity, we only handle a single location result.
            if isinstance(response, list):
                if not response:
                    return None
                location = response[0]
            else:
                location = response
            return {
                "file": location["uri"].replace("file://", ""),
                "line": location["range"]["start"]["line"],
                "char": location["range"]["start"]["character"],
            }
        except Exception as e:
            log.error("Failed to find definition for %s:%s:%s", file_path, line, char, exc_info=True)
            raise AnalysisError(f"LSP request failed: {e}")

    async def find_references(
        self, file_path: str, line: int, char: int
    ) -> List[Dict[str, Any]]:
        """Find all references to the symbol at the given position.

        Args:
            file_path: The absolute path to the file.
            line: The 0-based line number.
            char: The 0-based character offset.

        Returns:
            A list of dictionaries, where each dictionary represents a
            reference location.
        """
        try:
            params = {
                "textDocument": {"uri": f"file://{file_path}"},
                "position": {"line": line, "character": char},
            }
            # The context argument helps include the declaration itself.
            context = {"includeDeclaration": True}
            response = await self.client.send_request(
                "textDocument/references", {**params, "context": context}
            )
            if not response:
                return []

            references = []
            for location in response:
                references.append(
                    {
                        "file": location["uri"].replace("file://", ""),
                        "line": location["range"]["start"]["line"],
                        "char": location["range"]["start"]["character"],
                    }
                )
            return references
        except Exception as e:
            log.error("Failed to find references for %s:%s:%s", file_path, line, char, exc_info=True)
            raise AnalysisError(f"LSP request failed: {e}")

    async def analyze_dependencies(self, file_path: str) -> Dict[str, List[str]]:
        """Analyze dependencies for a given file.

        This method identifies symbols imported from other modules and records
        them as dependencies. This is a simplified implementation.

        Args:
            file_path: The absolute path to the file to analyze.

        Returns:
            A dictionary mapping files to a list of files they depend on.
        """
        log.info("Analyzing dependencies for %s", file_path)
        # In a real implementation, this would be much more complex,
        # likely involving syntax tree parsing and LSP calls for each symbol.
        # For now, we'll use a placeholder.
        # This would be enhanced by a full LSP feature like 'textDocument/semanticTokens/full'
        # or a custom server-side analysis.
        return {file_path: []}

    def get_dependency_graph(self) -> Dict[str, Dict[str, List[str]]]:
        """Return the computed dependency graph for the project."""
        return self.dependency_graph

    async def shutdown(self):
        """Shut down the analysis engine and the LSP client."""
        log.info("Shutting down LSP client.")
        await self.client.shutdown()
