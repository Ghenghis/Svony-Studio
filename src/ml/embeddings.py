"""
Code Embedding Model for Semantic Analysis

Provides vector representations of code for:
- Semantic similarity search
- Code clustering
- Duplicate detection
- Pattern matching across files
"""

import re
import math
import logging
from dataclasses import dataclass, field
from typing import List, Dict, Optional, Set, Tuple, Any
from collections import Counter, defaultdict
import hashlib

logger = logging.getLogger(__name__)


@dataclass
class CodeEmbedding:
    """Vector representation of code"""
    file_path: str
    code_hash: str
    vector: List[float]
    tokens: List[str]
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    @property
    def dimension(self) -> int:
        return len(self.vector)
    
    def similarity(self, other: "CodeEmbedding") -> float:
        """Calculate cosine similarity with another embedding"""
        if self.dimension != other.dimension:
            raise ValueError("Embedding dimensions must match")
        
        dot_product = sum(a * b for a, b in zip(self.vector, other.vector))
        norm_a = math.sqrt(sum(a * a for a in self.vector))
        norm_b = math.sqrt(sum(b * b for b in other.vector))
        
        if norm_a == 0 or norm_b == 0:
            return 0.0
        
        return dot_product / (norm_a * norm_b)


@dataclass
class SimilarityResult:
    """Result of a similarity search"""
    query_path: str
    match_path: str
    similarity: float
    common_tokens: List[str]
    analysis: str


class EmbeddingModel:
    """
    Generates semantic embeddings for ActionScript code.
    
    Uses a bag-of-features approach combining:
    - Token frequencies (TF-IDF style)
    - Structural features
    - API usage patterns
    - Code complexity metrics
    """
    
    # Feature dimensions
    TOKEN_DIM = 256      # Token frequency features
    STRUCT_DIM = 32      # Structural features
    API_DIM = 64         # API usage features
    METRIC_DIM = 16      # Complexity metrics
    
    TOTAL_DIM = TOKEN_DIM + STRUCT_DIM + API_DIM + METRIC_DIM
    
    # Important AS3 tokens for embedding
    IMPORTANT_TOKENS = {
        # Keywords
        "class", "function", "var", "const", "if", "else", "for", "while",
        "switch", "case", "return", "new", "this", "super", "extends",
        "implements", "import", "public", "private", "protected", "static",
        "override", "try", "catch", "throw",
        # Types
        "int", "uint", "Number", "String", "Boolean", "Object", "Array",
        "void", "null", "undefined", "true", "false",
        # Flash classes
        "Sprite", "MovieClip", "Event", "Timer", "Socket", "URLRequest",
        "ByteArray", "SharedObject", "NetConnection", "Loader",
        # Evony-specific
        "command", "response", "server", "client", "player", "city",
        "army", "troop", "resource", "alliance", "battle",
    }
    
    # API patterns to track
    API_PATTERNS = [
        r"addEventListener",
        r"removeEventListener",
        r"dispatchEvent",
        r"NetConnection\.call",
        r"Socket\.(?:connect|write|read)",
        r"URLLoader\.load",
        r"SharedObject\.getLocal",
        r"Timer\.(?:start|stop)",
        r"Loader\.loadBytes",
        r"ExternalInterface\.call",
        r"Security\.(?:allowDomain|loadPolicyFile)",
        r"ByteArray\.(?:read|write)",
        r"MD5|SHA|encrypt|decrypt",
        r"Base64\.(?:encode|decode)",
        r"XML(?:List)?\.(?:parse|load)",
        r"JSON\.(?:parse|stringify)",
    ]
    
    def __init__(self):
        self._embeddings: Dict[str, CodeEmbedding] = {}
        self._idf_weights: Dict[str, float] = {}
        self._document_count = 0
        
    def embed(self, code: str, file_path: str = "<unknown>") -> CodeEmbedding:
        """
        Generate embedding for code.
        
        Args:
            code: Source code to embed
            file_path: Path to source file
            
        Returns:
            CodeEmbedding with vector representation
        """
        code_hash = hashlib.md5(code.encode()).hexdigest()
        
        # Check cache
        cache_key = f"{file_path}:{code_hash}"
        if cache_key in self._embeddings:
            return self._embeddings[cache_key]
        
        # Tokenize
        tokens = self._tokenize(code)
        
        # Generate feature vectors
        token_features = self._extract_token_features(tokens)
        struct_features = self._extract_structural_features(code)
        api_features = self._extract_api_features(code)
        metric_features = self._extract_metric_features(code)
        
        # Combine into single vector
        vector = token_features + struct_features + api_features + metric_features
        
        # Normalize
        vector = self._normalize(vector)
        
        embedding = CodeEmbedding(
            file_path=file_path,
            code_hash=code_hash,
            vector=vector,
            tokens=tokens[:100],  # Keep first 100 for debugging
            metadata={
                "lines": code.count('\n') + 1,
                "chars": len(code),
                "unique_tokens": len(set(tokens)),
            }
        )
        
        self._embeddings[cache_key] = embedding
        self._update_idf(tokens)
        
        return embedding
    
    def _tokenize(self, code: str) -> List[str]:
        """Tokenize code into meaningful units"""
        # Remove comments
        code = re.sub(r'//.*$', '', code, flags=re.MULTILINE)
        code = re.sub(r'/\*.*?\*/', '', code, flags=re.DOTALL)
        
        # Remove strings (replace with placeholder)
        code = re.sub(r'"[^"]*"', '"STRING"', code)
        code = re.sub(r"'[^']*'", "'STRING'", code)
        
        # Split into tokens
        tokens = re.findall(r'[a-zA-Z_][a-zA-Z0-9_]*|\d+|[^\s\w]', code)
        
        # Filter and normalize
        tokens = [t.lower() for t in tokens if len(t) > 1 or not t.isalnum()]
        
        return tokens
    
    def _extract_token_features(self, tokens: List[str]) -> List[float]:
        """Extract token frequency features"""
        features = [0.0] * self.TOKEN_DIM
        
        # Count token frequencies
        freq = Counter(tokens)
        total = max(1, len(tokens))
        
        # Map important tokens to fixed positions
        for i, token in enumerate(sorted(self.IMPORTANT_TOKENS)):
            if i < self.TOKEN_DIM // 2:
                tf = freq.get(token, 0) / total
                idf = self._idf_weights.get(token, 1.0)
                features[i] = tf * idf
        
        # Use hashing for remaining tokens
        for token, count in freq.items():
            if token not in self.IMPORTANT_TOKENS:
                # Hash to bucket
                bucket = hash(token) % (self.TOKEN_DIM // 2)
                bucket += self.TOKEN_DIM // 2  # Second half of vector
                tf = count / total
                idf = self._idf_weights.get(token, 1.0)
                features[bucket] += tf * idf
        
        return features
    
    def _extract_structural_features(self, code: str) -> List[float]:
        """Extract structural features"""
        features = [0.0] * self.STRUCT_DIM
        
        lines = code.split('\n')
        total_lines = max(1, len(lines))
        
        # Basic counts (normalized)
        features[0] = len(re.findall(r'\bclass\b', code)) / 10
        features[1] = len(re.findall(r'\bfunction\b', code)) / 50
        features[2] = len(re.findall(r'\bif\b', code)) / total_lines
        features[3] = len(re.findall(r'\bfor\b', code)) / total_lines
        features[4] = len(re.findall(r'\bwhile\b', code)) / total_lines
        features[5] = len(re.findall(r'\bswitch\b', code)) / total_lines
        features[6] = len(re.findall(r'\btry\b', code)) / total_lines
        features[7] = len(re.findall(r'\breturn\b', code)) / total_lines
        
        # Nesting depth (approximate)
        max_depth = 0
        current = 0
        for c in code:
            if c == '{':
                current += 1
                max_depth = max(max_depth, current)
            elif c == '}':
                current = max(0, current - 1)
        features[8] = max_depth / 10
        
        # Import count
        features[9] = len(re.findall(r'\bimport\b', code)) / 20
        
        # Line length statistics
        line_lens = [len(l) for l in lines if l.strip()]
        if line_lens:
            features[10] = sum(line_lens) / len(line_lens) / 100  # Avg
            features[11] = max(line_lens) / 200  # Max
        
        # Comment density
        comment_lines = len(re.findall(r'//|/\*|\*/', code))
        features[12] = comment_lines / total_lines
        
        # Complexity indicators
        features[13] = len(re.findall(r'&&|\|\|', code)) / total_lines
        features[14] = len(re.findall(r'\?.*:', code)) / total_lines  # Ternary
        features[15] = len(re.findall(r'new\s+\w+', code)) / total_lines
        
        return features
    
    def _extract_api_features(self, code: str) -> List[float]:
        """Extract API usage features"""
        features = [0.0] * self.API_DIM
        
        # Check each API pattern
        for i, pattern in enumerate(self.API_PATTERNS):
            if i < self.API_DIM:
                matches = len(re.findall(pattern, code, re.IGNORECASE))
                features[i] = min(1.0, matches / 5)  # Normalize
        
        # Additional API categories
        features[len(self.API_PATTERNS)] = len(re.findall(r'Event\w*', code)) / 20
        features[len(self.API_PATTERNS) + 1] = len(re.findall(r'Net\w+', code)) / 10
        features[len(self.API_PATTERNS) + 2] = len(re.findall(r'URL\w+', code)) / 10
        
        return features
    
    def _extract_metric_features(self, code: str) -> List[float]:
        """Extract code metric features"""
        features = [0.0] * self.METRIC_DIM
        
        # Size metrics
        features[0] = min(1.0, len(code) / 50000)  # Total chars
        features[1] = min(1.0, code.count('\n') / 1000)  # Total lines
        
        # Token density
        tokens = self._tokenize(code)
        features[2] = len(tokens) / max(1, len(code)) * 100
        
        # Unique token ratio
        features[3] = len(set(tokens)) / max(1, len(tokens))
        
        # Identifier length distribution
        identifiers = re.findall(r'\b[a-zA-Z_][a-zA-Z0-9_]*\b', code)
        if identifiers:
            avg_len = sum(len(i) for i in identifiers) / len(identifiers)
            features[4] = avg_len / 20
        
        # Numeric literal density
        features[5] = len(re.findall(r'\b\d+\b', code)) / max(1, len(tokens))
        
        # String literal density
        features[6] = len(re.findall(r'"[^"]*"', code)) / max(1, len(tokens))
        
        # Operator density
        features[7] = len(re.findall(r'[+\-*/%=<>!&|^~]', code)) / max(1, len(code)) * 100
        
        return features
    
    def _normalize(self, vector: List[float]) -> List[float]:
        """L2 normalize vector"""
        magnitude = math.sqrt(sum(v * v for v in vector))
        if magnitude == 0:
            return vector
        return [v / magnitude for v in vector]
    
    def _update_idf(self, tokens: List[str]) -> None:
        """Update IDF weights with new document"""
        self._document_count += 1
        
        unique_tokens = set(tokens)
        for token in unique_tokens:
            if token not in self._idf_weights:
                self._idf_weights[token] = 0
            # Simplified IDF: just track document frequency for now
            self._idf_weights[token] = math.log(
                self._document_count / (1 + self._idf_weights.get(token, 0))
            )
    
    def find_similar(self, code: str, top_k: int = 5,
                     min_similarity: float = 0.5) -> List[SimilarityResult]:
        """
        Find similar code in the embedding database.
        
        Args:
            code: Query code
            top_k: Number of results to return
            min_similarity: Minimum similarity threshold
            
        Returns:
            List of SimilarityResult objects
        """
        query_embedding = self.embed(code, "<query>")
        
        results = []
        for path, embedding in self._embeddings.items():
            if path == "<query>":
                continue
                
            sim = query_embedding.similarity(embedding)
            
            if sim >= min_similarity:
                # Find common tokens
                query_tokens = set(query_embedding.tokens)
                match_tokens = set(embedding.tokens)
                common = list(query_tokens & match_tokens)[:20]
                
                results.append(SimilarityResult(
                    query_path="<query>",
                    match_path=embedding.file_path,
                    similarity=sim,
                    common_tokens=common,
                    analysis=self._analyze_similarity(sim, common),
                ))
        
        # Sort by similarity
        results.sort(key=lambda r: -r.similarity)
        
        return results[:top_k]
    
    def _analyze_similarity(self, similarity: float, 
                            common_tokens: List[str]) -> str:
        """Generate analysis of similarity"""
        if similarity > 0.95:
            return "Near duplicate - possible copy"
        elif similarity > 0.85:
            return "Very similar - likely same pattern/template"
        elif similarity > 0.7:
            return "Similar structure and API usage"
        elif similarity > 0.5:
            return "Moderate similarity - some common patterns"
        return "Low similarity - different code"
    
    def cluster(self, threshold: float = 0.7) -> List[List[str]]:
        """
        Cluster similar embeddings.
        
        Args:
            threshold: Similarity threshold for clustering
            
        Returns:
            List of clusters (each cluster is list of file paths)
        """
        if not self._embeddings:
            return []
        
        embeddings = list(self._embeddings.values())
        n = len(embeddings)
        
        # Simple greedy clustering
        used = set()
        clusters = []
        
        for i, emb in enumerate(embeddings):
            if i in used:
                continue
                
            cluster = [emb.file_path]
            used.add(i)
            
            for j in range(i + 1, n):
                if j in used:
                    continue
                    
                sim = emb.similarity(embeddings[j])
                if sim >= threshold:
                    cluster.append(embeddings[j].file_path)
                    used.add(j)
            
            if len(cluster) > 1:
                clusters.append(cluster)
        
        return clusters
    
    def clear(self) -> None:
        """Clear all embeddings"""
        self._embeddings.clear()
        self._idf_weights.clear()
        self._document_count = 0
        
    def get_statistics(self) -> Dict[str, Any]:
        """Get model statistics"""
        return {
            "total_embeddings": len(self._embeddings),
            "document_count": self._document_count,
            "vocabulary_size": len(self._idf_weights),
            "embedding_dimension": self.TOTAL_DIM,
            "feature_breakdown": {
                "token": self.TOKEN_DIM,
                "structural": self.STRUCT_DIM,
                "api": self.API_DIM,
                "metric": self.METRIC_DIM,
            },
        }


# Singleton
_model: Optional[EmbeddingModel] = None

def get_embedding_model() -> EmbeddingModel:
    """Get singleton embedding model instance"""
    global _model
    if _model is None:
        _model = EmbeddingModel()
    return _model
