"""Language Server Protocol client for interacting with LSP servers."""

from __future__ import annotations

import asyncio
import json
import logging
import subprocess
from typing import Any, Dict, List, Optional, Sequence

from pygls.client import JsonRPCClient
from pygls.protocol import deserialize_message

from .config import LSPConfig, get_language_config

log = logging.getLogger(__name__)


class ChrysalisLSPClient:
    """A wrapper around pygls.client.JsonRPCClient.

    This client is responsible for starting, communicating with, and shutting down
    language servers based on the file extension.
    """

    def __init__(self, file_path: str):
        self.file_path = file_path
        self.config: Optional[LSPConfig] = get_language_config(file_path)
        self._client: Optional[JsonRPCClient] = None
        self._process: Optional[subprocess.Popen] = None

        if self.config is None:
            log.warning("Could not find LSP configuration for %s", file_path)
            return

        self._client = JsonRPCClient(loop=asyncio.new_event_loop())
        # Start the server process.
        try:
            # Using list for command avoids shell injection vulnerabilities
            cmd = self.config.command.split(" ")
            self._process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            log.debug("Started LSP server: %s", self.config.command)
        except FileNotFoundError:
            log.error(
                "LSP server command not found: %s. Is it installed and in your PATH?",
                self.config.command,
            )
            self._process = None
            self._client = None
        except Exception as e:
            log.error("Failed to start LSP server: %s", e)
            self._process = None
            self._client = None

    async def start(self) -> None:
        """Start the communication with the LSP server."""
        if not self._client or not self._process:
            log.error("Client or server process not initialized.")
            return

        # Connect the client's stdin/stdout to the server's process.
        await self._client.start_io(self._process.stdin, self._process.stdout)

    async def shutdown(self) -> None:
        """Stop the LSP server and close the client."""
        if self._client:
            await self._client.shutdown()
        if self._process:
            self._process.terminate()
            # Give the process a moment to terminate gracefully
            try:
                self._process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                log.warning("LSP server did not terminate gracefully, killing it.")
                self._process.kill()

    async def _request(self, method: str, params: Any) -> Dict[str, Any]:
        """Helper to send a request to the LSP server."""
        if not self._client:
            return {}
        log.debug("Sending LSP request: %s", method)
        try:
            result = await self._client._protocol.request(method, params)
            return result
        except Exception as e:
            log.error("LSP request %s failed: %s", method, e)
            return {}

    async def get_symbols(self) -> List[Dict[str, Any]]:
        """Request all document symbols from the server."""
        if not self.config:
            return []
        
        params = {
            "textDocument": {"uri": f"file://{self.file_path}"}
        }
        result = await self._request("textDocument/documentSymbol", params)
        return result if isinstance(result, list) else []

    async def get_references(self, line: int, character: int) -> List[Dict[str, Any]]:
        """Find all references to the symbol at the given position."""
        if not self.config:
            return []
            
        params = {
            "textDocument": {"uri": f"file://{self.file_path}"},
            "position": {"line": line, "character": character},
            "context": {"includeDeclaration": True}
        }
        result = await self._request("textDocument/references", params)
        return result if isinstance(result, list) else []

    async def get_definition(self, line: int, character: int) -> List[Dict[str, Any]]:
        """Find the definition of the symbol at the given position."""
        if not self.config:
            return []
            
        params = {
            "textDocument": {"uri": f"file://{self.file_path}"},
            "position": {"line": line, "character": character}
        }
        result = await self._request("textDocument/definition", params)
        return result if isinstance(result, list) else [result] if isinstance(result, dict) else []

    async def open_document(self, source: str) -> None:
        """Send a textDocument/didOpen notification to the server."""
        if not self._client or not self.config:
            return
            
        notification = {
            "method": "textDocument/didOpen",
            "params": {
                "textDocument": {
                    "uri": f"file://{self.file_path}",
                    "languageId": self.config.language_id,
                    "version": 1,
                    "text": source
                }
            }
        }
        await self._client._protocol.notify(notification["method"], notification["params"])

    async def rename(
        self, new_name: str, line: int, character: int
    ) -> Optional[Dict[str, Any]]:
        """Request a rename operation."""
        if not self.config:
            return None

        params = {
            "textDocument": {"uri": f"file://{self.file_path}"},
            "position": {"line": line, "character": character},
            "newName": new_name
        }
        result = await self._request("textDocument/rename", params)
        return result
