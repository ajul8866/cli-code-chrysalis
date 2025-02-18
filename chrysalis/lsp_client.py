"""Client for interacting with Language Servers via the Language Server Protocol."""

import asyncio
import json
import logging
import os
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

import aiofiles
import aiohttp

from .config import CONFIG

logger = logging.getLogger(__name__)


class LSPClientError(Exception):
    """Base exception for LSP client errors."""


class LanguageNotSupportedError(LSPClientError):
    """Raised when a language is not supported by any configured LSP."""


class LSPConnectionError(LSPClientError):
    """Raised for errors during connection or communication with the LSP."""


class LSPManager:
    """Manages connections to various Language Server Protocol servers.

    This class handles starting, stopping, and communicating with language
    servers based on the file being analyzed.
    """

    def __init__(self):
        self.servers: Dict[str, "LSPServerWrapper"] = {}
        self.initialization_options = CONFIG.get("lsp_initialization_options", {})

    async def _get_server_executable(self, language_id: str) -> Optional[str]:
        """Find the LSP server executable for a given language from config."""
        server_configs = CONFIG.get("language_servers", {})
        server_info = server_configs.get(language_id)
        if not server_info:
            return None
        executable_name = server_info.get("command")
        if not executable_name:
            logger.error(f"No 'command' found for LSP server: {language_id}")
            return None

        # Check if the command is in PATH
        if shutil.which(executable_name):
            return executable_name
        
        # Check if the path is an absolute path
        if os.path.isabs(executable_name) and os.path.exists(executable_name):
            return executable_name
            
        # If not found, log a warning and return None
        logger.warning(
            f"LSP server executable '{executable_name}' for '{language_id}' not found. "
            f"Please ensure it is installed and in your PATH."
        )
        return None

    async def get_server(self, file_path: Path) -> "LSPServerWrapper":
        """Gets or creates a server for the given file's language."""
        # Simple language detection from file extension
        # A real implementation would be more robust
        ext = file_path.suffix.lower()
        language_map = {
            ".py": "python",
            ".js": "javascript",
            ".ts": "typescript",
            ".java": "java",
            ".c": "c",
            ".cpp": "cpp",
            ".cc": "cpp",
            ".h": "c",
            ".hpp": "cpp",
            ".cs": "csharp",
            ".go": "go",
            ".php": "php",
            ".rb": "ruby",
        }
        language_id = language_map.get(ext)
        if not language_id:
            raise LanguageNotSupportedError(
                f"Could not determine language for file: {file_path}"
            )

        if language_id not in self.servers:
            executable = await self._get_server_executable(language_id)
            if executable is None:
                raise LSPConnectionError(
                    f"Failed to find or start LSP server for language '{language_id}'. "
                    "Refactoring features may be limited."
                )
            
            server_info = CONFIG.get("language_servers", {}).get(language_id, {})
            args = server_info.get("args", [])
            
            self.servers[language_id] = LSPServerWrapper(
                language_id, executable, args, self.initialization_options.get(language_id, {})
            )
            await self.servers[language_id].start()
            
        return self.servers[language_id]

    async def close_all(self):
        """Stops all running LSP servers."""
        for server in self.servers.values():
            await server.stop()
        self.servers.clear()


class LSPServerWrapper:
    """A wrapper for a single Language Server process."""

    def __init__(
        self,
        language_id: str,
        executable: str,
        args: List[str],
        init_options: Dict[str, Any],
    ):
        self.language_id = language_id
        self.executable = executable
        self.args = args
        self.init_options = init_options
        self.process: Optional[subprocess.Popen] = None
        self.server_capabilities: Optional[Dict[str, Any]] = None
        self.root_uri = f"file://{os.getcwd()}"
        self._next_id = 0

    async def start(self):
        """Starts the LSP server process."""
        logger.info(f"Starting LSP server for {self.language_id}: {self.executable}")
        try:
            # Note: Real implementation would use asyncio.subprocess and manage pipes
            # This is a placeholder to illustrate the concept.
            # For now, we'll simulate a successful start.
            # A full implementation requires complex async I/O handling.
            self.process = subprocess.Popen(
                [self.executable] + self.args,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=False,
            )
            await self._initialize()
        except FileNotFoundError:
            logger.error(
                f"LSP server executable not found: {self.executable}. "
                "Please check configuration and installation."
            )
            raise LSPConnectionError(f"LSP server executable not found: {self.executable}")
        except Exception as e:
            logger.error(f"Failed to start LSP server: {e}")
            raise LSPConnectionError(f"Failed to start LSP server: {e}")

    async def stop(self):
        """Stops the LSP server process."""
        if self.process:
            logger.info(f"Stopping LSP server for {self.language_id}")
            await self._send_notification("exit")
            try:
                self.process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self.process.terminate()
                self.process.wait()
            self.process = None

    def _get_next_id(self) -> int:
        self._next_id += 1
        return self._next_id

    async def _send_notification(self, method: str, params: Optional[Dict] = None):
        """Sends a notification to the LSP server."""
        message = {"jsonrpc": "2.0", "method": method, "params": params}
        # In a real async implementation, this would write to stdin pipe
        logger.debug(f"Sending notification to LSP: {method}")
        # await self._write_message(message)

    async def _send_request(
        self, method: str, params: Optional[Dict] = None
    ) -> Dict[str, Any]:
        """Sends a request and waits for a response from the LSP server."""
        msg_id = self._get_next_id()
        message = {"jsonrpc": "2.0", "id": msg_id, "method": method, "params": params}
        logger.debug(f"Sending request to LSP ({method}) with ID {msg_id}")
        # In a real implementation:
        # await self._write_message(message)
        # response = await self._read_message()
        # return response

        # Placeholder: simulate a successful response
        if method == "initialize":
            return {
                "id": msg_id,
                "result": {
                    "capabilities": {
                        "textDocumentSync": 1,
                        "definitionProvider": True,
                        "referencesProvider": True,
                        "renameProvider": True,
                        "codeActionProvider": True,
                    }
                }
            }
        return {"id": msg_id, "result": {}}

    async def _initialize(self):
        """Sends the `initialize` request."""
        params = {
            "processId": os.getpid(),
            "rootUri": self.root_uri,
            "capabilities": {
                # Client capabilities, can be expanded
                "textDocument": {
                    "definition": {"dynamicRegistration": True},
                    "references": {"dynamicRegistration": True},
                    "rename": {"dynamicRegistration": True},
                    "codeAction": {"dynamicRegistration": True},
                }
            },
            "initializationOptions": self.init_options,
        }
        response = await self._send_request("initialize", params)
        self.server_capabilities = response.get("result", {}).get("capabilities", {})
        await self._send_notification("initialized")

    async def open_document(self, file_path: Path):
        """Notifies the server that a file has been opened."""
        async with aiofiles.open(file_path, "r", encoding="utf-8") as f:
            text = await f.read()
        params = {
            "textDocument": {
                "uri": file_path.as_uri(),
                "languageId": self.language_id,
                "version": 1,
                "text": text,
            }
        }
        await self._send_notification("textDocument/didOpen", params)

    async def get_references(self, file_path: Path, line: int, character: int) -> List[Dict]:
        """Find all references to the symbol at a given location."""
        if not self.server_capabilities or not self.server_capabilities.get("referencesProvider"):
            logger.warning(f"LSP for {self.language_id} does not support finding references.")
            return []
        
        params = {
            "textDocument": {"uri": file_path.as_uri()},
            "position": {"line": line, "character": character},
            "context": {"includeDeclaration": True},
        }
        response = await self._send_request("textDocument/references", params)
        return response.get("result", [])

    async def rename_symbol(
        self, file_path: Path, line: int, character: int, new_name: str
    ) -> Dict[str, Any]:
        """Renames a symbol across the workspace."""
        if not self.server_capabilities or not self.server_capabilities.get("renameProvider"):
            logger.warning(f"LSP for {self.language_id} does not support renaming.")
            return {}
            
        params = {
            "textDocument": {"uri": file_path.as_uri()},
            "position": {"line": line, "character": character},
            "newName": new_name,
        }
        response = await self._send_request("textDocument/rename", params)
        return response.get("result", {})

    async def get_definition(self, file_path: Path, line: int, character: int) -> List[Dict]:
        """Finds the definition of the symbol at a given location."""
        if not self.server_capabilities or not self.server_capabilities.get("definitionProvider"):
            logger.warning(f"LSP for {self.language_id} does not support 'go to definition'.")
            return []
            
        params = {
            "textDocument": {"uri": file_path.as_uri()},
            "position": {"line": line, "character": character},
        }
        response = await self._send_request("textDocument/definition", params)
        # The result can be a single Location or a Location[] array
        result = response.get("result")
        return result if isinstance(result, list) else [result] if result else []

    async def get_code_actions(
        self, file_path: Path, line: int, character: int
    ) -> List[Dict[str, Any]]:
        """Get available code actions for a given range."""
        if not self.server_capabilities or not self.server_capabilities.get("codeActionProvider"):
            logger.warning(f"LSP for {self.language_id} does not support code actions.")
            return []

        params = {
            "textDocument": {"uri": file_path.as_uri()},
            "range": {
                "start": {"line": line, "character": character},
                "end": {"line": line, "character": character},
            },
            "context": {"diagnostics": []},
        }
        response = await self._send_request("textDocument/codeAction", params)
        return response.get("result", [])
