import json
import os
from typing import List, Dict, Any, Optional, Union

try:
    from pygls.server import LanguageServerProtocol
    from pygls.lsp.methods import COMPLETION, INITIALIZE, INITIALIZED, TEXT_DOCUMENT_DID_OPEN, TEXT_DOCUMENT_DID_SAVE
    from pygls.lsp.types import (InitializeParams, DidOpenTextDocumentParams,
                                DidSaveTextDocumentParams, CompletionList,
                                CompletionItem, CompletionItemKind)
except ImportError:
    # Fallback if pygls is not installed
    LanguageServerProtocol = None
    COMPLETION = 'textDocument/completion'
    INITIALIZE = 'initialize'
    INITIALIZED = 'initialized'
    TEXT_DOCUMENT_DID_OPEN = 'textDocument/didOpen'
    TEXT_DOCUMENT_DID_SAVE = 'textDocument/didSave'
    InitializeParams = None
    DidOpenTextDocumentParams = None
    DidSaveTextDocumentParams = None
    CompletionList = None
    CompletionItem = None
    CompletionItemKind = None


class RefactoringEngine:
    """Core engine for performing static analysis and planning refactoring."""

    def __init__(self, lsp_command: Optional[List[str]] = None):
        """
        Initializes the refactoring engine.

        Args:
            lsp_command: The command to start the language server.
                         e.g., ['pylsp', '--stdio'] for Python.
        """
        self.lsp_command = lsp_command
        self._symbol_cache: Dict[str, List[Dict]] = {}

    def _start_lsp(self, file_path: str):
        """Starts a language server process for a given file."""
        if not self.lsp_command or not LanguageServerProtocol:
            return None

        # For now, we just create a mock protocol.
        # In a real implementation, we'd spawn a subprocess and connect.
        # print(f"[STUB] Would start LSP with command: {' '.join(self.lsp_command)} for {file_path}")
        return LanguageServerProtocol(self.lsp_command)

    def _get_language_from_path(self, path: str) -> Optional[str]:
        """Determines the programming language from a file extension."""
        _, ext = os.path.splitext(path)
        lang_map = {
            '.py': 'python',
            '.js': 'javascript',
            '.ts': 'typescript',
            '.java': 'java',
            '.cpp': 'cpp',
            '.c': 'c',
            # Add more mappings as needed
        }
        return lang_map.get(ext)

    def analyze_file(self, file_path: str) -> Dict[str, Any]:
        """
        Analyzes a single file for symbols (functions, classes, etc.).

        Returns:
            A dictionary containing analysis results.
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except IOError as e:
            print(f"Error reading file {file_path}: {e}")
            return {'error': str(e), 'path': file_path}
        except Exception as e:
            print(f"An unexpected error occurred while reading {file_path}: {e}")
            return {'error': f"Unexpected error: {str(e)}", 'path': file_path}

        lang = self._get_language_from_path(file_path)

        # This is a placeholder for actual LSP-based analysis.
        # A real implementation would send a `textDocument/definition` or
        # `textDocument/symbols` request to the LSP server.
        analysis = {
            'path': file_path,
            'language': lang,
            'symbols': self._find_symbols_stub(content)
        }
        return analysis

    def _find_symbols_stub(self, content: str) -> List[Dict]:
        """
        A very basic stub for finding function definitions in a file.
        This replaces the need for a full LSP for initial setup.
        """
        import re
        symbols = []
        # Simple regex for function and class definitions
        # This is highly naive and only works for a few languages.
        func_regex = re.compile(r'^(def|function)\s+(\w+)\s*\(', re.MULTILINE)
        class_regex = re.compile(r'^class\s+(\w+)', re.MULTILINE)

        for match in func_regex.finditer(content):
            symbols.append({
                'kind': 'function',
                'name': match.group(2),
                'line': content[:match.start()].count('\n') + 1,
            })

        for match in class_regex.finditer(content):
            symbols.append({
                'kind': 'class',
                'name': match.group(1),
                'line': content[:match.start()].count('\n') + 1,
            })

        return symbols

    def get_callers(self, file_path: str, symbol_name: str) -> List[Dict]:
        """
        Finds all usages/callers of a given symbol in a file.

        Returns:
            A list of dictionaries, where each dict represents a caller site.
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
        except IOError as e:
            print(f"Error reading file {file_path}: {e}")
            return []
        except Exception as e:
            print(f"An unexpected error occurred while reading {file_path}: {e}")
            return []

        # Placeholder: Use a simple regex to find calls to the symbol.
        # This is a very basic implementation.
        callers = []
        lines = content.splitlines()
        for i, line in enumerate(lines):
            if symbol_name in line: # Very naive check
                # A better check would be for word boundaries, e.g. `\b{symbol_name}\b`
                # and not preceded by `def` or `class`.
                if f'def {symbol_name}' not in line and f'class {symbol_name}' not in line:
                    callers.append({
                        'file': file_path,
                        'line': i + 1,
                        'content': line.strip(),
                    })
        return callers

    def build_dependency_graph(self, root_dir: str, entry_point: str, symbol_name: str) -> Dict[str, Any]:
        """
        Builds a dependency graph for a symbol starting from an entry point.

        Returns:
            A dictionary representing the graph.
        """
        graph = {'nodes': [], 'edges': []}
        visited = set()
        queue = [(entry_point, symbol_name)]

        while queue:
            file_path, current_symbol = queue.pop(0)
            if (file_path, current_symbol) in visited:
                continue
            visited.add((file_path, current_symbol))

            analysis = self.analyze_file(file_path)
            if 'error' in analysis:
                continue

            # Add the symbol to the graph nodes
            graph['nodes'].append({
                'id': f"{file_path}:{current_symbol}",
                'file': file_path,
                'symbol': current_symbol,
                'language': analysis.get('language')
            })

            # Find callers of the symbol
            callers = self.get_callers(file_path, current_symbol)
            for caller in callers:
                # Find the symbol in the caller line
                # This is a simplification. A real implementation would use
                # LSP `textDocument/definition` to find the target symbol.
                caller_symbol_name = None # Hard to determine without context or LSP

                # For this example, we'll just link back to the file.
                # A more advanced version would create nodes for each function in the call stack.
                graph['edges'].append({
                    'from': f"{caller['file']}:{caller_symbol_name or 'unknown'}",
                    'to': f"{file_path}:{current_symbol}",
                    'location': {'file': caller['file'], 'line': caller['line']}
                })

        return graph
