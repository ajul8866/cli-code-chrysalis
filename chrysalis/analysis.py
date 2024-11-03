"""Static analysis engine for code understanding and dependency mapping."""

import ast
import logging
import os
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple

from .config import AnalysisConfig
from .lsp_client import ChrysalisLSPClient

log = logging.getLogger(__name__)


class DependencyNode:
    """Represents a file, function, or class in the dependency graph."""

    def __init__(self, name: str, kind: str, file_path: str):
        self.name: str = name
        self.kind: str = kind  # 'file', 'function', 'class'
        self.file_path: str = file_path
        self.dependencies: Set["DependencyNode"] = set()
        self.dependents: Set["DependencyNode"] = set()

    def __repr__(self) -> str:
        return f"<Node {self.kind} '{self.name}' in {self.file_path}>"

    def __hash__(self) -> int:
        return hash((self.name, self.file_path))

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, DependencyNode):
            return NotImplemented
        return self.name == other.name and self.file_path == other.file_path


class DependencyGraph:
    """Manages the web of dependencies between different code elements."""

    def __init__(self):
        self.nodes: Dict[str, DependencyNode] = {}  # key: file_path
        self.lookup: Dict[Tuple[str, str], DependencyNode] = {}  # key: (name, file_path)

    def add_node(self, name: str, kind: str, file_path: str) -> DependencyNode:
        key = (name, file_path)
        if key in self.lookup:
            return self.lookup[key]
        
        node = DependencyNode(name, kind, file_path)
        self.lookup[key] = node
        self.nodes[file_path] = node
        return node

    def add_dependency(self, from_node: DependencyNode, to_node: DependencyNode):
        from_node.dependencies.add(to_node)
        to_node.dependents.add(from_node)

    def find_node(self, name: str, file_path: Optional[str] = None) -> Optional[DependencyNode]:
        if file_path:
            return self.lookup.get((name, file_path))
        
        # Search all nodes if file_path is not specified
        for (n, f), node in self.lookup.items():
            if n == name:
                return node
        return None

    def get_impacted(self, node: DependencyNode) -> Set[DependencyNode]:
        """Perform a breadth-first search to find all impacted nodes."""
        visited: Set[DependencyNode] = set()
        queue: List[DependencyNode] = [node]

        while queue:
            current = queue.pop(0)
            if current in visited:
                continue
            visited.add(current)
            queue.extend(current.dependents - visited)
            
        return visited


class AnalysisEngine:
    """Orchestrates static analysis using multiple techniques."""

    def __init__(self, root_path: Path, config: AnalysisConfig):
        self.root_path = root_path
        self.config = config
        self._dependency_graph: Optional[DependencyGraph] = None

    def build_dependency_graph(self) -> DependencyGraph:
        """Analyzes the project and builds the dependency graph."""
        if self._dependency_graph:
            return self._dependency_graph

        log.info("Building dependency graph for %s", self.root_path)
        graph = DependencyGraph()
        
        for file_path in self._get_source_files():
            relative_path = os.path.relpath(file_path, self.root_path)
            # Add file node
            file_node = graph.add_node(relative_path, "file", relative_path)

            try:
                # Use AST for Python files
                if file_path.suffix == ".py":
                    self._parse_python_ast(file_path, graph, relative_path)
                # Use LSP for other configured languages
                else:
                    self._parse_with_lsp(file_path, graph, relative_path)
            except Exception as e:
                log.error("Failed to analyze %s: %s", relative_path, e)
                # Continue processing other files
        
        self._dependency_graph = graph
        return graph

    def _get_source_files(self) -> List[Path]:
        """Recursively finds all source files in the project."""
        source_files = []
        for ext in self.config.get_supported_extensions():
            source_files.extend(self.root_path.rglob(f"*{ext}"))
        return sorted(list(set(source_files))) # unique and sorted

    def _parse_python_ast(self, file_path: Path, graph: DependencyGraph, relative_path: str):
        """Parses a Python file using the `ast` module."""
        with open(file_path, "r", encoding="utf-8") as f:
            source = f.read()
        
        tree = ast.parse(source, filename=str(file_path))
        
        for node in ast.walk(tree):
            if isinstance(node, ast.FunctionDef):
                func_node = graph.add_node(node.name, "function", relative_path)
                graph.add_dependency(graph.nodes[relative_path], func_node)
            elif isinstance(node, ast.ClassDef):
                class_node = graph.add_node(node.name, "class", relative_path)
                graph.add_dependency(graph.nodes[relative_path], class_node)
            
            # Add imports as dependencies
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                for alias in node.names:
                    dependency_name = alias.name
                    dep_node = graph.add_node(dependency_name, "module", "") # External module
                    graph.add_dependency(graph.nodes[relative_path], dep_node)

    async def _parse_with_lsp(self, file_path: Path, graph: DependencyGraph, relative_path: str):
        """Parses a non-Python file using its Language Server."""
        client = ChrysalisLSPClient(str(file_path))
        if not client.config:
            log.warning("Skipping %s: no LSP configuration found.", relative_path)
            return

        try:
            await client.start()
            with open(file_path, "r", encoding="utf-8") as f:
                await client.open_document(f.read())
            
            symbols = await client.get_symbols()
            for symbol in symbols:
                # Normalize symbol kinds
                kind = "unknown"
                if symbol.get("kind") == 12:  # Function
                    kind = "function"
                elif symbol.get("kind") == 5:  # Class
                    kind = "class"
                
                name = symbol.get("name")
                if name:
                    symbol_node = graph.add_node(name, kind, relative_path)
                    graph.add_dependency(graph.nodes[relative_path], symbol_node)
        finally:
            await client.shutdown()

    def find_impacted_files(self, target_file: str, target_symbol: Optional[str] = None) -> Set[str]:
        """Returns a set of file paths that might be impacted by a change."""
        graph = self.build_dependency_graph()
        node = graph.nodes.get(target_file)

        if not node:
            return set()
        
        if target_symbol:
            symbol_node = graph.find_node(target_symbol, target_file)
            if not symbol_node:
                return set()
            impacted_nodes = graph.get_impacted(symbol_node)
        else:
            # If no symbol, the whole file is the target
            impacted_nodes = graph.get_impacted(node)

        return {n.file_path for n in impacted_nodes if n.kind == 'file'}
