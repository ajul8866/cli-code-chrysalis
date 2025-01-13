import json
import logging
import subprocess
import threading
import uuid
from typing import Any, Dict, Optional

from .config import CONFIG

log = logging.getLogger(__name__)

class LSPClient:
    """A client for communicating with a Language Server Protocol server.

    This client is designed to be language-agnostic by interfacing
    with various LSP server executables defined in the project's configuration.
    It handles starting the server, sending requests, and processing responses.
    """

    def __init__(self, language: str):
        """Initializes the LSP client for a specific language.

        Args:
            language: The programming language (e.g., 'python', 'typescript').

        Raises:
            ValueError: If the language is not configured in the project.
        """
        self.language = language.lower()
        try:
            self.server_cmd = CONFIG['lsp_servers'][self.language]
        except KeyError:
            raise ValueError(
                f"LSP server not configured for language '{self.language}'. "
                f"Please check your configuration file."
            )

        self._process: Optional[subprocess.Popen] = None
        self._init_server()
        self._sequence_number = 0

    def _init_server(self):
        """Starts the LSP server as a subprocess."""
        log.info(f"Starting LSP server for '{self.language}': {' '.join(self.server_cmd)}")
        try:
            # Use PIPE to capture stdout and stderr for communication
            self._process = subprocess.Popen(
                self.server_cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=False,  # Work with bytes for proper header handling
            )
        except FileNotFoundError:
            log.error(f"LSP server executable not found: {self.server_cmd[0]}")
            raise

        # Initialize the server with the 'initialize' request
        self._initialize()

    def _send_message(self, message: Dict[str, Any]):
        """Sends a JSON-RPC message to the LSP server.

        Args:
            message: The JSON-RPC message to send.
        """
        if not self._process or not self._process.stdin:
            log.error("LSP server process is not running or is not writable.")
            return

        message_body = json.dumps(message)
        header = (
            f"Content-Length: {len(message_body)}\r\n"
            f"Content-Type: application/vscode-jsonrpc; charset=utf-8\r\n"
            f"\r\n"
        )
        full_message = header.encode('utf-8') + message_body.encode('utf-8')
        
        log.debug(f"Sending to LSP server: {message_body}")
        self._process.stdin.write(full_message)
        self._process.stdin.flush()

    def _read_message(self) -> Optional[Dict[str, Any]]:
        """Reads a JSON-RPC message from the LSP server's stdout."""
        if not self._process or not self._process.stdout:
            return None

        # Read headers to get content length
        headers = {}
        while True:
            line = self._process.stdout.readline()
            if not line:
                return None # EOF
            line = line.decode('utf-8').strip()
            if line == '':
                break # End of headers
            key, value = line.split(": ", 1)
            headers[key.lower()] = value

        content_length = int(headers.get('content-length', 0))
        if content_length == 0:
            log.warning("Received message with Content-Length of 0.")
            return None

        # Read the message body
        content = self._process.stdout.read(content_length).decode('utf-8')
        log.debug(f"Received from LSP server: {content}")
        return json.loads(content)

    def _request(self, method: str, params: Optional[Dict[str, Any]]) -> Dict[str, Any]:
        """Sends a request to the LSP server and waits for a response.

        Args:
            method: The LSP method name (e.g., 'textDocument/definition').
            params: The parameters for the request.

        Returns:
            The 'result' field from the server's response, or an empty dict
            if an error occurs.
        """
        request_id = str(uuid.uuid4())
        message = {
            "jsonrpc": "2.0",
            "id": request_id,
            "method": method,
            "params": params,
        }
        self._send_message(message)

        while True:
            response = self._read_message()
            if not response:
                log.error(f"No response from LSP server for request {request_id}")
                return {}
            # Ignore notifications, which do not have an 'id'.
            if "id" in response and response["id"] == request_id:
                if "error" in response:
                    log.error(f"LSP server returned an error: {response['error']}")
                    return {}
                return response.get("result", {})

    def _initialize(self):
        """Sends the 'initialize' request and waits for 'initialized' notification."""
        # Parameters for the 'initialize' request
        params = {
            "processId": None,  # Indicates parent process unknown to server
            "rootUri": None,    # Let the server assume the current working directory
            "capabilities": {
                "textDocument": {
                    "definition": {"dynamicRegistration": True},
                    "references": {"dynamicRegistration": True},
                    "rename": {"dynamicRegistration": True},
                }
            }
        }
        log.debug("Initializing LSP server connection.")
        init_result = self._request("initialize", params)
        if not init_result:
            raise ConnectionError("Failed to initialize LSP server.")
        
        # After initialize response, send 'initialized' notification
        notification = {
            "jsonrpc": "2.0",
            "method": "initialized",
            "params": {}
        }
        self._send_message(notification)
        log.debug("LSP server connection initialized.")

    def open_document(self, uri: str, language_id: str, content: str):
        """Notifies the server that a document has been opened.
        
        This makes the server aware of the file's content and allows it to
        provide diagnostics and other features for it.

        Args:
            uri: The URI of the file (e.g., 'file:///path/to/file.py').
            language_id: The language identifier (e.g., 'python').
            content: The full text of the file.
        """
        params = {
            "textDocument": {
                "uri": uri,
                "languageId": language_id,
                "version": 1,
                "text": content,
            }
        }
        notification = {
            "jsonrpc": "2.0",
            "method": "textDocument/didOpen",
            "params": params
        }
        self._send_message(notification)

    def get_definition(self, uri: str, line: int, character: int) -> Dict[str, Any]:
        """Requests the definition of the symbol at a given position.
        
        Args:
            uri: The URI of the document.
            line: The 0-based line number.
            character: The 0-based character offset on the line.
            
        Returns:
            A list of Location objects, or an empty list if not found.
        """
        params = {
            "textDocument": {"uri": uri},
            "position": {"line": line, "character": character},
        }
        return self._request("textDocument/definition", params)

    def get_references(self, uri: str, line: int, character: int) -> Dict[str, Any]:
        """Requests all references to the symbol at a given position.

        Args:
            uri: The URI of the document.
            line: The 0-based line number.
            character: The 0-based character offset on the line.
            
        Returns:
            A list of Location objects, or an empty list if not found.
        """
        params = {
            "textDocument": {"uri": uri},
            "position": {"line": line, "character": character},
            "context": {"includeDeclaration": True},
        }
        return self._request("textDocument/references", params)

    def rename_symbol(self, uri: str, line: int, character: int, new_name: str) -> Dict[str, Any]:
        """Requests to rename the symbol at a given position.

        Args:
            uri: The URI of the document.
            line: The 0-based line number.
            character: The 0-based character offset on the line.
            new_name: The new name for the symbol.
            
        Returns:
            A WorkspaceEdit object describing the changes, or an empty dict.
        """
        params = {
            "textDocument": {"uri": uri},
            "position": {"line": line, "character": character},
            "newName": new_name,
        }
        return self._request("textDocument/rename", params)

    def shutdown(self):
        """Sends a 'shutdown' request and terminates the server process."""
        if not self._process:
            return
        
        log.debug("Shutting down LSP server.")
        self._request("shutdown", {})
        
        # After shutdown, send an 'exit' notification to terminate the process.
        exit_notification = {"jsonrpc": "2.0", "method": "exit", "params": {}}
        self._send_message(exit_notification)
        
        self._process.wait()
        self._process = None
        log.debug("LSP server terminated.")

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.shutdown()
