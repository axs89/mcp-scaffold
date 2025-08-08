"""MCP Scaffold - Enhanced MCP server management for Claude Code."""

__version__ = "0.1.0"

from .config import ConfigManager, MCPConfig, MCPServerConfig
from .backup import BackupManager
from .operations import ServerOperations

__all__ = [
    "ConfigManager",
    "MCPConfig",
    "MCPServerConfig",
    "BackupManager",
    "ServerOperations",
]