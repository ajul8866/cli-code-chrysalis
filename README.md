# cli-code-chrysalis

A CLI tool for automated, reversible, and language-agnostic software refactoring.

## Installation

```bash
pip install -r requirements.txt
```

## Usage

```bash
python main.py
```

## Features

- Static analysis engine using Language Server Protocol for language-agnostic refactoring across multiple files
- Git-integrated snapshot system that creates pre-refactor commits for safe, one-step rollbacks
- Preview mode that generates a detailed, unified diff of all planned changes before any file is modified
- Interactive refactoring wizard with pre-defined transformations (e.g., 'extract method', 'rename variable') and custom scriptable actions
- Dependency graph visualization that highlights all files and functions impacted by a proposed change.
