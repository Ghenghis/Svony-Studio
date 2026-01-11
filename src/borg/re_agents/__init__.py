"""
Borg RE Agents - Specialized Reverse Engineering Swarm Agents

Agent types for distributed reverse engineering:
- CaptureAgent: MITM proxy and packet logging
- DecryptAgent: Real-time decryption with key management
- AnalysisAgent: Protocol analysis and pattern detection
- ExtractAgent: Data extraction and storage
- InjectAgent: Command crafting and injection
"""

from .capture_agent import CaptureAgent, get_capture_agent
from .decrypt_agent import DecryptAgent, get_decrypt_agent
from .analysis_agent import AnalysisAgent, get_analysis_agent
from .extract_agent import ExtractAgent, get_extract_agent
from .inject_agent import InjectAgent, get_inject_agent

__all__ = [
    "CaptureAgent",
    "get_capture_agent",
    "DecryptAgent",
    "get_decrypt_agent",
    "AnalysisAgent",
    "get_analysis_agent",
    "ExtractAgent",
    "get_extract_agent",
    "InjectAgent",
    "get_inject_agent",
]
