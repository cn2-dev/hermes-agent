#!/usr/bin/env python3
"""Repo Map - Symbol indexing for CN2.

Builds and maintains a SQLite-backed symbol index using tree-sitter.
Supports @file, @folder, @git mentions for context injection.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sqlite3
import sys
import subprocess
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from concurrent.futures import ThreadPoolExecutor, as_completed

# Language configurations for tree-sitter
LANGUAGE_CONFIG = {
    "python": {
        "extensions": [".py"],
        "grammar": "tree_sitter_python",
        "queries": {
            "definitions": """
                (function_definition name: (identifier) @name) @def
                (class_definition name: (identifier) @name) @def
                (async_function_definition name: (identifier) @name) @def
            """,
            "imports": """
                (import_statement) @import
                (import_from_statement) @import
            """,
            "calls": """
                (call function: (identifier) @name) @call
            """
        }
    },
    "typescript": {
        "extensions": [".ts", ".tsx"],
        "grammar": "tree_sitter_typescript",
        "queries": {
            "definitions": """
                (function_declaration name: (identifier) @name) @def
                (method_definition name: (property_identifier) @name) @def
                (class_declaration name: (type_identifier) @name) @def
                (interface_declaration name: (type_identifier) @name) @def
                (type_alias_declaration name: (type_identifier) @name) @def
                (export_statement) @export
            """,
            "imports": """
                (import_statement) @import
                (export_statement) @export
            """,
            "calls": """
                (call_expression function: (identifier) @name) @call
            """
        }
    },
    "javascript": {
        "extensions": [".js", ".jsx", ".mjs", ".cjs"],
        "grammar": "tree_sitter_javascript",
        "queries": {
            "definitions": """
                (function_declaration name: (identifier) @name) @def
                (method_definition name: (property_identifier) @name) @def
                (class_declaration name: (identifier) @name) @def
                (arrow_function) @def
                (export_statement) @export
            """,
            "imports": """
                (import_statement) @import
                (export_statement) @export
            """,
            "calls": """
                (call_expression function: (identifier) @name) @call
            """
        }
    },
    "rust": {
        "extensions": [".rs"],
        "grammar": "tree_sitter_rust",
        "queries": {
            "definitions": """
                (function_item name: (identifier) @name) @def
                (struct_item name: (type_identifier) @name) @def
                (enum_item name: (type_identifier) @name) @def
                (trait_item name: (type_identifier) @name) @def
                (impl_item) @impl
                (mod_item name: (identifier) @name) @def
            """,
            "imports": """
                (use_declaration) @import
            """,
            "calls": """
                (call_expression function: (scoped_identifier) @name) @call
                (call_expression function: (identifier) @name) @call
            """
        }
    },
    "go": {
        "extensions": [".go"],
        "grammar": "tree_sitter_go",
        "queries": {
            "definitions": """
                (function_declaration name: (identifier) @name) @def
                (method_declaration name: (field_identifier) @name) @def
                (type_declaration (type_spec name: (type_identifier) @name)) @def
                (interface_type) @def
            """,
            "imports": """
                (import_declaration) @import
            """,
            "calls": """
                (call_expression function: (identifier) @name) @call
            """
        }
    },
}

# Files/directories to ignore
IGNORE_PATTERNS = [
    ".git", ".hg", ".svn",
    "node_modules", "__pycache__", ".pytest_cache",
    "dist", "build", "target", ".next", ".nuxt",
    "*.pyc", "*.pyo", "*.pyd", "*.so", "*.dll", "*.dylib",
    "*.min.js", "*.min.css", "*.map",
    ".venv", "venv", "env", ".env",
    "*.lock", "package-lock.json", "yarn.lock", "pnpm-lock.yaml",
    ".idea", ".vscode", "*.swp", "*.swo", "*~",
    "*.log", "*.tmp", "*.temp",
]

# Max file size to parse (1MB)
MAX_FILE_SIZE = 1_000_000


@dataclass
class Symbol:
    """Represents a code symbol."""
    name: str
    kind: str  # function, class, method, interface, type, import, export, call
    file_path: str
    line: int
    column: int
    end_line: int
    end_column: int
    parent: Optional[str] = None  # class name for methods
    signature: Optional[str] = None


@dataclass
class FileInfo:
    """File metadata for indexing."""
    path: str
    language: str
    size: int
    mtime: float
    hash: str


class RepoMap:
    """Main repo map indexer."""

    def __init__(self, repo_root: Path, db_path: Optional[Path] = None):
        self.repo_root = repo_root.resolve()
        self.repo_hash = self._compute_repo_hash()
        
        if db_path is None:
            cn2_home = Path(os.environ.get("CN2_HOME", Path.home() / ".cn2"))
            db_dir = cn2_home / "repo_map"
            db_dir.mkdir(parents=True, exist_ok=True)
            db_path = db_dir / f"{self.repo_hash}.db"
        
        self.db_path = db_path
        self._init_db()
        self._parsers: Dict[str, Any] = {}

    def _compute_repo_hash(self) -> str:
        """Compute a hash for the repository."""
        try:
            result = subprocess.run(
                ["git", "-C", str(self.repo_root), "rev-parse", "HEAD"],
                capture_output=True, text=True, timeout=5
            )
            if result.returncode == 0:
                return result.stdout.strip()[:12]
        except Exception:
            pass
        # Fallback: hash of repo path
        return hashlib.sha256(str(self.repo_root).encode()).hexdigest()[:12]

    def _init_db(self):
        """Initialize the SQLite database schema."""
        with sqlite3.connect(self.db_path) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS symbols (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    file_path TEXT NOT NULL,
                    line INTEGER NOT NULL,
                    column INTEGER NOT NULL,
                    end_line INTEGER NOT NULL,
                    end_column INTEGER NOT NULL,
                    parent TEXT,
                    signature TEXT,
                    indexed_at INTEGER NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_symbols_name ON symbols(name)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_symbols_file ON symbols(file_path)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_symbols_kind ON symbols(kind)
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS files (
                    path TEXT PRIMARY KEY,
                    language TEXT NOT NULL,
                    size INTEGER NOT NULL,
                    mtime REAL NOT NULL,
                    hash TEXT NOT NULL,
                    indexed_at INTEGER NOT NULL
                )
            """)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS meta (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
            """)
            conn.commit()

    def _get_parser(self, language: str):
        """Get or create a tree-sitter parser for the language."""
        if language in self._parsers:
            return self._parsers[language]
        
        try:
            import tree_sitter
            from tree_sitter import Language, Parser
            
            # Try to load the grammar
            grammar_module = __import__(LANGUAGE_CONFIG[language]["grammar"])
            language_obj = Language(grammar_module.language())
            parser = Parser(language_obj)
            self._parsers[language] = parser
            return parser
        except ImportError:
            # tree-sitter not available
            return None
        except Exception as e:
            print(f"Warning: Failed to load parser for {language}: {e}", file=sys.stderr)
            return None

    def _detect_language(self, file_path: Path) -> Optional[str]:
        """Detect language from file extension."""
        suffix = file_path.suffix.lower()
        for lang, config in LANGUAGE_CONFIG.items():
            if suffix in config["extensions"]:
                return lang
        return None

    def _should_ignore(self, path: Path) -> bool:
        """Check if path should be ignored."""
        path_str = str(path)
        for pattern in IGNORE_PATTERNS:
            if pattern.startswith("*"):
                if path_str.endswith(pattern[1:]):
                    return True
            elif pattern in path_str:
                return True
        return False

    def _get_file_info(self, file_path: Path) -> Optional[FileInfo]:
        """Get file metadata."""
        try:
            stat = file_path.stat()
            if stat.st_size > MAX_FILE_SIZE:
                return None
            
            # Compute content hash for change detection
            content = file_path.read_bytes()
            file_hash = hashlib.sha256(content).hexdigest()
            
            language = self._detect_language(file_path)
            if not language:
                return None
            
            return FileInfo(
                path=str(file_path.relative_to(self.repo_root)),
                language=language,
                size=stat.st_size,
                mtime=stat.st_mtime,
                hash=file_hash
            )
        except Exception:
            return None

    def _parse_file(self, file_info: FileInfo) -> List[Symbol]:
        """Parse a file and extract symbols using tree-sitter."""
        parser = self._get_parser(file_info.language)
        if not parser:
            return []
        
        try:
            full_path = self.repo_root / file_info.path
            content = full_path.read_bytes()
            tree = parser.parse(content)
            
            symbols = []
            config = LANGUAGE_CONFIG[file_info.language]
            
            # Query definitions
            query = tree_sitter.Query(config["queries"]["definitions"])
            captures = query.captures(tree.root_node)
            
            for node, capture_name in captures:
                if capture_name in ("name", "def"):
                    name = content[node.start_byte:node.end_byte].decode("utf-8", errors="replace")
                    kind = "function" if "function" in capture_name else \
                           "class" if "class" in capture_name else \
                           "method" if "method" in capture_name else \
                           "interface" if "interface" in capture_name else \
                           "type" if "type" in capture_name else \
                           "module" if "mod" in capture_name else \
                           "export" if "export" in capture_name else "symbol"
                    
                    symbols.append(Symbol(
                        name=name,
                        kind=kind,
                        file_path=file_info.path,
                        line=node.start_point.row + 1,
                        column=node.start_point.column,
                        end_line=node.end_point.row + 1,
                        end_column=node.end_point.column,
                        signature=content[node.start_byte:min(node.start_byte+200, node.end_byte)].decode("utf-8", errors="replace").split("\n")[0]
                    ))
            
            # Query imports
            query = tree_sitter.Query(config["queries"]["imports"])
            captures = query.captures(tree.root_node)
            
            for node, capture_name in captures:
                if capture_name in ("import", "export"):
                    text = content[node.start_byte:node.end_byte].decode("utf-8", errors="replace")
                    symbols.append(Symbol(
                        name=text[:100],
                        kind="import" if capture_name == "import" else "export",
                        file_path=file_info.path,
                        line=node.start_point.row + 1,
                        column=node.start_point.column,
                        end_line=node.end_point.row + 1,
                        end_column=node.end_point.column,
                        signature=text[:200]
                    ))
            
            return symbols
        except Exception as e:
            print(f"Warning: Failed to parse {file_info.path}: {e}", file=sys.stderr)
            return []

    def build_index(self, force: bool = False, workers: int = 4) -> Dict[str, Any]:
        """Build the symbol index for the repository."""
        print(f"Building repo map for {self.repo_root}...")
        start_time = time.time()
        
        # Collect files to index
        files_to_index = []
        for file_path in self.repo_root.rglob("*"):
            if file_path.is_file() and not self._should_ignore(file_path):
                file_info = self._get_file_info(file_path)
                if file_info:
                    files_to_index.append(file_info)
        
        print(f"Found {len(files_to_index)} files to index")
        
        # Check which files need re-indexing
        if not force:
            with sqlite3.connect(self.db_path) as conn:
                cursor = conn.execute("SELECT path, hash, mtime FROM files")
                existing = {row[0]: (row[1], row[2]) for row in cursor.fetchall()}
            
            files_to_reindex = []
            for fi in files_to_index:
                if fi.path in existing:
                    existing_hash, existing_mtime = existing[fi.path]
                    if fi.hash == existing_hash and fi.mtime == existing_mtime:
                        continue
                files_to_reindex.append(fi)
            files_to_index = files_to_reindex
            print(f"{len(files_to_index)} files need indexing")
        
        # Parse files in parallel
        total_symbols = 0
        with sqlite3.connect(self.db_path) as conn:
            # Remove old symbols for files being re-indexed
            if files_to_index:
                paths = [(fi.path,) for fi in files_to_index]
                conn.executemany("DELETE FROM symbols WHERE file_path = ?", paths)
                conn.executemany("DELETE FROM files WHERE path = ?", paths)
            
            with ThreadPoolExecutor(max_workers=workers) as executor:
                future_to_file = {
                    executor.submit(self._parse_file, fi): fi 
                    for fi in files_to_index
                }
                
                for future in as_completed(future_to_file):
                    fi = future_to_file[future]
                    try:
                        symbols = future.result()
                        if symbols:
                            # Insert symbols
                            for sym in symbols:
                                conn.execute("""
                                    INSERT INTO symbols (name, kind, file_path, line, column, end_line, end_column, parent, signature, indexed_at)
                                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                                """, (sym.name, sym.kind, sym.file_path, sym.line, sym.column, sym.end_line, sym.end_column, sym.parent, sym.signature, int(time.time())))
                            total_symbols += len(symbols)
                        
                        # Update file record
                        conn.execute("""
                            INSERT OR REPLACE INTO files (path, language, size, mtime, hash, indexed_at)
                            VALUES (?, ?, ?, ?, ?, ?)
                        """, (fi.path, fi.language, fi.size, fi.mtime, fi.hash, int(time.time())))
                    except Exception as e:
                        print(f"Error processing {fi.path}: {e}", file=sys.stderr)
            
            # Update metadata
            conn.execute("""
                INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)
            """, ("last_indexed", str(int(time.time()))))
            conn.execute("""
                INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)
            """, ("symbol_count", str(total_symbols)))
            conn.execute("""
                INSERT OR REPLACE INTO meta (key, value) VALUES (?, ?)
            """, ("file_count", str(len(files_to_index))))
            conn.commit()
        
        elapsed = time.time() - start_time
        print(f"Indexed {total_symbols} symbols from {len(files_to_index)} files in {elapsed:.1f}s")
        
        return {
            "files_indexed": len(files_to_index),
            "symbols_indexed": total_symbols,
            "elapsed_seconds": elapsed,
            "db_path": str(self.db_path)
        }

    def query(self, term: str, kind: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """Query symbols by name."""
        with sqlite3.connect(self.db_path) as conn:
            conn.row_factory = sqlite3.Row
            if kind:
                cursor = conn.execute("""
                    SELECT * FROM symbols 
                    WHERE name LIKE ? AND kind = ?
                    ORDER BY 
                        CASE WHEN name = ? THEN 0
                             WHEN name LIKE ? THEN 1
                             ELSE 2 END,
                        name
                    LIMIT ?
                """, (f"%{term}%", kind, term, f"{term}%", limit))
            else:
                cursor = conn.execute("""
                    SELECT * FROM symbols 
                    WHERE name LIKE ?
                    ORDER BY 
                        CASE WHEN name = ? THEN 0
                             WHEN name LIKE ? THEN 1
                             ELSE 2 END,
                        name
                    LIMIT ?
                """, (f"%{term}%", term, f"{term}%", limit))
            return [dict(row) for row in cursor.fetchall()]

    def get_file_content(self, file_path: str, max_bytes: int = 50000) -> Optional[str]:
        """Get file content for @file mention."""
        full_path = self.repo_root / file_path
        if not full_path.exists() or not full_path.is_file():
            return None
        try:
            content = full_path.read_bytes()[:max_bytes]
            return content.decode("utf-8", errors="replace")
        except Exception:
            return None

    def get_folder_tree(self, folder_path: str, max_depth: int = 3) -> Dict[str, Any]:
        """Get directory tree for @folder mention."""
        full_path = self.repo_root / folder_path
        if not full_path.exists() or not full_path.is_dir():
            return {}
        
        def build_tree(path: Path, depth: int) -> Dict[str, Any]:
            if depth > max_depth:
                return {"truncated": True}
            
            result = {"type": "directory", "name": path.name, "children": []}
            try:
                for child in sorted(path.iterdir(), key=lambda x: (not x.is_dir(), x.name.lower())):
                    if self._should_ignore(child):
                        continue
                    if child.is_dir():
                        result["children"].append(build_tree(child, depth + 1))
                    else:
                        result["children"].append({
                            "type": "file",
                            "name": child.name,
                            "size": child.stat().st_size
                        })
            except Exception:
                pass
            return result
        
        return build_tree(full_path, 0)

    def get_git_log(self, ref: str = "HEAD", max_commits: int = 20) -> str:
        """Get git log for @git mention."""
        try:
            result = subprocess.run(
                ["git", "-C", str(self.repo_root), "log", "--oneline", "-n", str(max_commits), ref],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                return result.stdout
        except Exception:
            pass
        return ""

    def get_git_diff(self, ref: str, base: str = "HEAD") -> str:
        """Get git diff for @git mention."""
        try:
            result = subprocess.run(
                ["git", "-C", str(self.repo_root), "diff", base, ref],
                capture_output=True, text=True, timeout=10
            )
            if result.returncode == 0:
                return result.stdout
        except Exception:
            pass
        return ""

    def stats(self) -> Dict[str, Any]:
        """Get index statistics."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.execute("SELECT COUNT(*) FROM symbols")
            symbol_count = cursor.fetchone()[0]
            
            cursor = conn.execute("SELECT COUNT(*) FROM files")
            file_count = cursor.fetchone()[0]
            
            cursor = conn.execute("SELECT kind, COUNT(*) FROM symbols GROUP BY kind ORDER BY COUNT(*) DESC")
            by_kind = dict(cursor.fetchall())
            
            cursor = conn.execute("SELECT language, COUNT(*) FROM files GROUP BY language ORDER BY COUNT(*) DESC")
            by_language = dict(cursor.fetchall())
            
            cursor = conn.execute("SELECT value FROM meta WHERE key = 'last_indexed'")
            row = cursor.fetchone()
            last_indexed = int(row[0]) if row else 0
        
        return {
            "repo_root": str(self.repo_root),
            "repo_hash": self.repo_hash,
            "db_path": str(self.db_path),
            "symbol_count": symbol_count,
            "file_count": file_count,
            "by_kind": by_kind,
            "by_language": by_language,
            "last_indexed": last_indexed
        }


def main():
    parser = argparse.ArgumentParser(description="CN2 Repo Map - Symbol Indexing")
    subparsers = parser.add_subparsers(dest="command", required=True)
    
    # Build command
    build_parser = subparsers.add_parser("build", help="Build the symbol index")
    build_parser.add_argument("--force", action="store_true", help="Force rebuild all files")
    build_parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Repository root")
    build_parser.add_argument("--workers", type=int, default=4, help="Number of worker threads")
    
    # Stats command
    subparsers.add_parser("stats", help="Show index statistics")
    stats_parser = subparsers.add_parser("stats", help="Show index statistics")
    stats_parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Repository root")
    
    # Query command
    query_parser = subparsers.add_parser("query", help="Query symbols")
    query_parser.add_argument("term", help="Search term")
    query_parser.add_argument("--kind", help="Filter by symbol kind")
    query_parser.add_argument("--limit", type=int, default=50, help="Max results")
    query_parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Repository root")
    
    # File mention command
    file_parser = subparsers.add_parser("file", help="Get file content for @file mention")
    file_parser.add_argument("path", help="File path relative to repo root")
    file_parser.add_argument("--max-bytes", type=int, default=50000, help="Max bytes to return")
    file_parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Repository root")
    
    # Folder mention command
    folder_parser = subparsers.add_parser("folder", help="Get folder tree for @folder mention")
    folder_parser.add_argument("path", help="Folder path relative to repo root")
    folder_parser.add_argument("--max-depth", type=int, default=3, help="Max tree depth")
    folder_parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Repository root")
    
    # Git mention command
    git_parser = subparsers.add_parser("git", help="Get git info for @git mention")
    git_parser.add_argument("ref", help="Git reference (commit, branch, tag)")
    git_parser.add_argument("--diff", action="store_true", help="Show diff instead of log")
    git_parser.add_argument("--base", default="HEAD", help="Base for diff")
    git_parser.add_argument("--max-commits", type=int, default=20, help="Max commits for log")
    git_parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Repository root")
    
    # Watch command
    watch_parser = subparsers.add_parser("watch", help="Watch for file changes")
    watch_parser.add_argument("--repo", type=Path, default=Path.cwd(), help="Repository root")
    watch_parser.add_argument("--interval", type=float, default=2.0, help="Check interval in seconds")
    
    args = parser.parse_args()
    
    repo_map = RepoMap(args.repo)
    
    if args.command == "build":
        result = repo_map.build_index(force=args.force, workers=args.workers)
        print(json.dumps(result, indent=2))
    elif args.command == "stats":
        result = repo_map.stats()
        print(json.dumps(result, indent=2))
    elif args.command == "query":
        result = repo_map.query(args.term, kind=args.kind, limit=args.limit)
        print(json.dumps(result, indent=2))
    elif args.command == "file":
        content = repo_map.get_file_content(args.path, max_bytes=args.max_bytes)
        if content:
            print(content)
        else:
            print(f"Error: File not found or unreadable: {args.path}", file=sys.stderr)
            sys.exit(1)
    elif args.command == "folder":
        tree = repo_map.get_folder_tree(args.path, max_depth=args.max_depth)
        print(json.dumps(tree, indent=2))
    elif args.command == "git":
        if args.diff:
            result = repo_map.get_git_diff(args.ref, base=args.base)
        else:
            result = repo_map.get_git_log(args.ref, max_commits=args.max_commits)
        print(result)
    elif args.command == "watch":
        print("Watching for changes... (not yet implemented)")
        # TODO: Implement file watching with watchdog


if __name__ == "__main__":
    main()