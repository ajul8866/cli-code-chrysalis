import asyncio
import os
import logging
from typing import Dict, Optional, List
from lsprotocol.types import (InitializeParams, InitializeRequest, WorkspaceFolder)

logger = logging.getLogger(__name__)


class LSPManager:
    def __init__(self, workspace_uri: str, language: str):
        self.workspace_uri = workspace_uri
        self.language = language.lower()
        self.servers: Dict[str, asyncio.subprocess.Process] = {}
        self._readers: Dict[str, asyncio.StreamReader] = {}
        self._writers: Dict[str, asyncio.StreamWriter] = {}

    async def start(self) -> None:
        server_cmd = self._get_server_command()
        if not server_cmd:
            logger.warning(f"No LSP server configured for language '{self.language}'")
            return

        # Create a unique server instance per workspace root to handle monorepos correctly.
        server_key = f"{self.language}_{os.path.basename(self.workspace_uri)}"
        if server_key in self.servers:
            logger.debug(f"LSP server for {server_key} already running.")
            return

        try:
            # We must pass the root URI for the specific workspace segment.
            root_uri = self.workspace_uri
            process = await asyncio.create_subprocess_exec(
                *server_cmd,
                stdin=asyncio.subprocess.PIPE,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
                cwd=os.path.dirname(self.workspace_uri)
            )
            self.servers[server_key] = process
            
            # Note: LSP stdio communication is complex and requires a proper client library (e.g., pygls).
            # This is a placeholder for that logic.
            # The stream readers/writers would be managed by that library.
            logger.info(f"Started LSP server '{' '.join(server_cmd)}' for {root_uri}")
            
            # Placeholder for sending 'initialize' request
            await self._send_initialize_request(root_uri)

        except (FileNotFoundError, asyncio.SubprocessError) as e:
            logger.error(f"Failed to start LSP server for '{self.language}': {e}")
            if server_key in self.servers:
                del self.servers[server_key]

    async def stop(self) -> None:
        # Terminate all managed servers
        for key, process in list(self.servers.items()):
            logger.info(f"Stopping LSP server for {key}")
            process.terminate()
            await process.wait()
        self.servers.clear()

    def _get_server_command(self) -> Optional[List[str]]:
        # This mapping should be expanded or made configurable
        # Requires the corresponding language server to be installed and in PATH
        server_map = {
            "python": ["pylsp"],
            "javascript": ["typescript-language-server", "--stdio"],
            "typescript": ["typescript-language-server", "--stdio"],
            "go": ["gopls"],
            "rust": ["rust-analyzer"],
            "cpp": ["clangd"],
        }
        return server_map.get(self.language)

    async def _send_initialize_request(self, root_uri: str) -> None:
        # This is a conceptual placeholder.
        # In a real implementation, you'd construct an LSP InitializeRequest
        # and send it over the appropriate transport.
        # The 'rootUri' is crucial for monorepo support.
        logger.debug(f"Preparing LSP initialization for rootUri: {root_uri}")
        # The request would look something like this:
        # init_params = InitializeParams(
        #     root_uri=root_uri,
        #     capabilities=ClientCapabilities(...)
        # )
        # request = InitializeRequest(params=init_params)
        # await self.send_message(request)
        pass

    async def __aenter__(self):
        await self.start()
        return self

    async def __aexit__(self, exc_type, exc, tb):
        await self.stop()
