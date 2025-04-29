import json
import os
import subprocess
import uuid
from typing import Any, Dict, List, Optional, Tuple

try:
    from pygls.server import LanguageServerProtocol
    from pygls.client import JsonRPCClient
    from pygls import uris
    from pygls.lsp import types
    from pygls.lsp.methods import INITIALIZE, SHUTDOWN, EXIT
except ImportError:
    # For environments where pygls is not available (e.g., docs)
    JsonRPCClient = object # type: ignore
    uris = None # type: ignore
    types = None # type: ignore

from .config import load_config, Config


class LSPClientNotInitializedError(Exception):
    """Raised when an LSP method is called before the client is initialized."""
    pass


class LSPProcessError(Exception):
    """Raised when there's an issue starting or communicating with the LSP server process."""
    pass


class LSPClient:
    """
    A client for interacting with Language Server Protocol servers.
    
    This class handles the lifecycle of an LSP server process, manages communication,
    and provides a simplified API for common LSP features needed by Chrysalis.
    """

    def __init__(self, root_uri: str):
        """
        Initializes the LSPClient.
        
        Args:
            root_uri: The URI of the workspace root (e.g., 'file:///path/to/project').
        """
        self._server_process: Optional[subprocess.Popen] = None
        self._client: Optional[JsonRPCClient] = None
        self._config: Optional[Config] = None
        self.root_uri = root_uri
        self.initialized = False

    def _load_config(self) -> Config:
        """Loads project-specific configuration, including LSP server settings."""
        if self._config is None:
            project_path = uris.to_fs_path(self.root_uri) if uris else self.root_uri.replace('file://', '')
            self._config = load_config(project_path)
        return self._config

    def _find_server_command(self, language_id: str) -> Optional[List[str]]:
        """
        Finds the command to start the LSP server for a given language based on config.
        
        Args:
            language_id: The language identifier (e.g., 'python', 'typescript').
            
        Returns:
            A list representing the command and its arguments, or None if not found.
        """
        config = self._load_config()
        language_config = config.language_servers.get(language_id)
        if not language_config:
            # A simple fallback for common languages could be added here.
            # e.g., if language_id == 'python' and 'pylsp' in shutil.which('pylsp'): ...
            print(f"Warning: No LSP server configured for language '{language_id}'.")
            return None
        
        # Replace placeholder variables if any (e.g., workspace root)
        command = language_config.command
        if not command:
            print(f"Warning: Empty command for LSP server '{language_id}'.")
            return None
            
        return command

    def start(self, language_id: str) -> None:
        """
        Starts the LSP server process and initializes the client.
        
        Args:
            language_id: The language identifier to start the server for.
            
        Raises:
            LSPProcessError: If the server process cannot be started.
        """
        if not JsonRPCClient:
            raise LSPProcessError("pygls library is not installed. Cannot start LSP client.")

        server_command = self._find_server_command(language_id)
        if not server_command:
            raise LSPProcessError(f"Could not find LSP server command for language '{language_id}'.")

        print(f"Starting LSP server for '{language_id}': {' '.join(server_command)}")
        try:
            # Use subprocess.Popen to start the server process
            self._server_process = subprocess.Popen(
                server_command,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=False, # Use bytes for communication with the LSP server
            )
        except FileNotFoundError:
             raise LSPProcessError(f"LSP server command not found: {server_command[0]}")
        except Exception as e:
            raise LSPProcessError(f"Failed to start LSP server process: {e}")

        # TODO: Initialize the JsonRPCClient and connect it to the server's stdio
        # self._client = JsonRPCClient(...)
        # self._client.start()
        # self._server_process.terminate()
        # self._server_process.wait()
        # raise NotImplementedError("LSP client connection is not fully implemented yet.")
        print("[placeholder] LSP client connection established.")
        self.initialized = True

    def shutdown(self) -> None:
        """Sends a shutdown request to the server and waits for it to exit."""
        if not self.initialized:
            return

        print("Shutting down LSP server...")
        if self._client:
            # self._client.send_request(SHUTDOWN)
            # self._client.notify(EXIT)
            print("[placeholder] Shutdown/Exit notifications sent.")
            # self._client.stop()
        
        self.initialized = False

    def stop(self) -> None:
        """Stops the LSP server process if it's running."""
        self.shutdown()

        if self._server_process and self._server_process.poll() is None:
            print("Terminating LSP server process...")
            self._server_process.terminate()
            try:
                self._server_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                print("LSP server process did not terminate, killing it.")
                self._server_process.kill()
                self._server_process.wait()
        
        self._server_process = None
        self._client = None
        print("LSP server stopped.")
    
    def ensure_initialized(self):
        """Internal helper to check if the client is ready for requests."""
        if not self.initialized or not self._client:
            raise LSPClientNotInitializedError("LSP client is not initialized. Call start() first.")

    # --- LSP Feature Wrappers ---

    def get_definitions(self, text_document_uri: str, position: types.Position) -> List[types.Location]:
        """
        Retrieves definitions for the symbol at the given position.
        
        Args:
            text_document_uri: The URI of the document.
            position: The position in the document to get definitions for.
            
        Returns:
            A list of locations where the symbol is defined.
        """
        self.ensure_initialized()
        if not types:
            return []

        # Example:
        # params = types.TextDocumentPositionParams(
        #     text_document=types.TextDocumentIdentifier(uri=text_document_uri),
        #     position=position
        # )
        # response = self._client.send_request(types.TEXT_DOCUMENT_DEFINITION, params)
        # return response
        print(f"[placeholder] Getting definitions for {text_document_uri} at {position}")
        return []

    def get_references(self, text_document_uri: str, position: types.Position) -> List[types.Location]:
        """Retrieves references to the symbol at the given position."""
        self.ensure_initialized()
        print(f"[placeholder] Getting references for {text_document_uri} at {position}")
        return []

    def get_symbols(self, text_document_uri: str) -> List[types.DocumentSymbol]:
        """Retrieves a list of all symbols (classes, functions, etc.) in a document."""
        self.ensure_initialized()
        print(f"[placeholder] Getting document symbols for {text_document_uri}")
        return []

    def get_workspace_symbols(self, query: str) -> List[types.WorkspaceSymbol]:
        """Searches the entire workspace for symbols matching the query."""
        self.ensure_initialized()
        print(f"[placeholder] Getting workspace symbols for query: '{query}'")
        return []
    
    def get_diagnostics(self) -> Dict[str, List[types.Diagnostic]]:
        """Retrieves diagnostics for all open files in the workspace."""
        self.ensure_initialized()
        # This typically involves listening for 'textDocument/publishDiagnostics'
        # notifications. For now, we can request a diagnostic refresh if the server
        # supports 'workspace/diagnostic/refresh'.
        print(f"[placeholder] Getting workspace diagnostics")
        return {}

    def apply_edit(self, edit: types.WorkspaceEdit) -> types.ApplyWorkspaceEditResult:
        """
        Applies a workspace edit, which can be a set of changes to multiple files.
        This is a key method for performing refactoring operations.
        """
        self.ensure_initialized()
        if not types:
            return types.ApplyWorkspaceEditResult(applied=False, failure_reason="Mock LSP client")
            
        # Example:
        # params = types.ApplyWorkspaceEditParams(edit=edit)
        # result = self._client.send_request(types.WORKSPACE_APPLY_EDIT, params)
        # return result
        print(f"[placeholder] Applying workspace edit")
        return types.ApplyWorkspaceEditResult(applied=True)

    def __enter__(self):
        # When starting the client, a language must be specified.
        # This context manager assumes the language is implicitly known or configured.
        # For more flexibility, a method like `start_for_file(file_path)` could be implemented.
        config = self._load_config()
        # This is a simplification. A real implementation would determine the language
        # based on the files being analyzed/refactored.
        language_id = config.language_servers.keys() # type: ignore
        if language_id:
            self.start(list(language_id)[0]) # Start the first configured server as a default
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.stop()
        return False
