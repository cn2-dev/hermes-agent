"""Smart Repo-Map Context Compression for CN2.

Integrates the repo-map symbol index with context compression to keep
large codebases within local Ollama / free-tier context limits while
preserving the most relevant symbols and diffs.
"""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set, Tuple
from collections import defaultdict

from .conversation_compression import ContextCompressor
from .conversation_compression_prune import PruningStrategy

logger = logging.getLogger(__name__)


@dataclass
class SymbolMatch:
    """A symbol match from the repo-map."""
    name: str
    kind: str  # function, class, method, import, etc.
    file_path: str
    line: int
    column: int
    signature: str
    relevance_score: float = 0.0


@dataclass
class RepoMapContext:
    """Context assembled from repo-map for a query."""
    symbols: List[SymbolMatch]
    files: List[str]
    total_tokens: int
    query: str
    repo_root: str


class RepoMapContextCompressor:
    """Smart context compressor that uses repo-map for relevance."""
    
    def __init__(
        self,
        repo_root: Path,
        repo_map_db: Path,
        max_context_tokens: int = 8000,
        max_symbols: int = 100,
    ):
        self.repo_root = repo_root
        self.repo_map_db = repo_map_db
        self.max_context_tokens = max_context_tokens
        self.max_symbols = max_symbols
        
        # Initialize repo-map
        from skills.opencode_parity.repo_map.scripts.repo_map import RepoMap
        self.repo_map = RepoMap(repo_root, repo_map_db)
        
        # Initialize context compressor
        self.compressor = ContextCompressor(
            max_tokens=max_context_tokens,
            strategy=PruningStrategy.SMART,
        )
    
    def query_relevant_context(
        self,
        query: str,
        current_files: Optional[List[str]] = None,
        max_tokens: Optional[int] = None,
    ) -> RepoMapContext:
        """Get relevant context from repo-map for a query."""
        max_t = max_tokens or self.max_context_tokens
        
        # Search for relevant symbols
        symbols = self.repo_map.query(query, limit=self.max_symbols)
        
        # Filter and rank symbols by relevance
        ranked_symbols = self._rank_symbols(symbols, query, current_files)
        
        # Select top symbols within token budget
        selected_symbols = self._select_within_budget(ranked_symbols, max_t)
        
        # Get unique files
        files = list(set(s.file_path for s in selected_symbols))
        
        return RepoMapContext(
            symbols=selected_symbols,
            files=files,
            total_tokens=self._estimate_tokens(selected_symbols),
            query=query,
            repo_root=str(self.repo_root),
        )
    
    def _rank_symbols(
        self,
        symbols: List[Dict],
        query: str,
        current_files: Optional[List[str]] = None,
    ) -> List[SymbolMatch]:
        """Rank symbols by relevance to query."""
        query_terms = set(query.lower().split())
        ranked = []
        
        for sym in symbols:
            name = sym.get("name", "").lower()
            kind = sym.get("kind", "")
            file_path = sym.get("file_path", "")
            line = sym.get("line", 0)
            column = sym.get("column", 0)
            signature = sym.get("signature", "")
            
            # Calculate relevance score
            score = 0.0
            
            # Exact name match
            if any(term == name for term in query.lower().split()):
                score += 10.0
            
            # Partial name match
            for term in query.lower().split():
                if term in name:
                    score += 3.0
            
            # Kind bonus
            if kind in ("function", "class", "method"):
                score += 2.0
            elif kind in ("import", "export"):
                score += 1.0
            
            # Current file bonus
            if current_files and file_path in current_files:
                score += 5.0
            
            # Signature relevance
            if signature:
                sig_terms = set(signature.lower().split())
                overlap = len(query_terms & sig_terms)
                score += overlap * 1.5
            
            ranked.append(SymbolMatch(
                name=sym.get("name", ""),
                kind=kind,
                file_path=file_path,
                line=line,
                column=column,
                signature=signature,
                relevance_score=score,
            ))
        
        # Sort by relevance score descending
        ranked.sort(key=lambda s: s.relevance_score, reverse=True)
        return ranked
    
    def _select_within_budget(
        self,
        symbols: List[SymbolMatch],
        max_tokens: int,
    ) -> List[SymbolMatch]:
        """Select symbols within token budget."""
        selected = []
        token_count = 0
        
        # Rough token estimation: 1 token ≈ 4 chars
        for sym in symbols:
            # Estimate tokens for this symbol
            sym_tokens = len(sym.signature) // 4 + len(sym.name) // 4 + 50  # overhead
            
            if token_count + sym_tokens <= max_tokens:
                selected.append(sym)
                token_count += sym_tokens
            else:
                break
        
        return selected
    
    def _estimate_tokens(self, symbols: List[SymbolMatch]) -> int:
        """Estimate total tokens for symbols."""
        total = 0
        for sym in symbols:
            total += len(sym.signature) // 4 + len(sym.name) // 4 + 50
        return total
    
    def compress_context_with_repo_map(
        self,
        messages: List[dict],
        query: str,
        max_tokens: Optional[int] = None,
    ) -> Tuple[List[dict], RepoMapContext]:
        """Compress conversation context using repo-map relevance."""
        max_t = max_tokens or self.max_context_tokens
        
        # Get relevant repo-map context
        repo_context = self.query_relevant_context(query, max_tokens=max_t // 2)
        
        # Build context message with repo-map info
        repo_context_msg = self._build_repo_context_message(repo_context)
        
        # Insert repo context into messages (before last user message)
        new_messages = []
        repo_context_added = False
        
        for msg in messages:
            if not repo_context_added and msg.get("role") == "user":
                # Insert repo context before the last user message
                new_messages.append({
                    "role": "system",
                    "content": repo_context_msg,
                })
                repo_context_added = True
            new_messages.append(msg)
        
        if not repo_context_added:
            new_messages.append({
                "role": "system",
                "content": repo_context_msg,
            })
        
        # Now compress with the standard compressor
        compressed = self.compressor.compress(new_messages, max_tokens=max_t)
        
        return compressed, repo_context
    
    def _build_repo_context_message(self, context: RepoMapContext) -> str:
        """Build a context message from repo-map results."""
        lines = [
            "# Relevant Code Context (from Repo-Map)",
            f"Query: {context.query}",
            f"Symbols found: {len(context.symbols)}",
            f"Files: {len(context.files)}",
            "",
        ]
        
        # Group by file
        by_file = defaultdict(list)
        for sym in context.symbols:
            by_file[sym.file_path].append(sym)
        
        for file_path, symbols in sorted(by_file.items()):
            lines.append(f"## {file_path}")
            for sym in symbols[:10]:  # Limit per file
                kind_icon = {
                    "function": "🔧",
                    "class": "🏗️",
                    "method": "🔧",
                    "import": "📥",
                    "export": "📤",
                    "type": "📝",
                }.get(sym.kind, "📄")
                lines.append(f"  {kind_icon} {sym.name} ({sym.kind}) - line {sym.line}")
                if sym.signature:
                    lines.append(f"    {sym.signature[:100]}")
            lines.append("")
        
        return "\n".join(lines)


@dataclass
class SmartContextManager:
    """High-level manager for smart context compression with repo-map."""
    
    repo_root: Path
    repo_map_db: Path
    max_context_tokens: int = 8000
    
    def __post_init__(self):
        self.compressor = RepoMapContextCompressor(
            self.repo_root,
            self.repo_map_db,
            max_context_tokens=self.max_context_tokens,
        )
    
    def get_context_for_query(
        self,
        query: str,
        current_files: Optional[List[str]] = None,
        max_tokens: int = 4000,
    ) -> RepoMapContext:
        """Get relevant context for a query."""
        return self.compressor.query_relevant_context(
            query=query,
            current_files=current_files,
            max_tokens=max_tokens,
        )
    
    def compress_with_context(
        self,
        messages: List[dict],
        query: str,
        max_tokens: int = 8000,
    ) -> List[dict]:
        """Compress messages with repo-map context."""
        compressed, _ = self.compressor.compress_context_with_repo_map(
            messages, query, max_tokens
        )
        return compressed


__all__ = [
    "SymbolMatch",
    "RepoMapContext",
    "RepoMapContextCompressor",
    "SmartContextManager",
]