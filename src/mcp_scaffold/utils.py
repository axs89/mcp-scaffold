"""Utility functions and exceptions for MCP Scaffold."""

from pathlib import Path
from typing import Optional
from datetime import datetime


class MCPScaffoldError(Exception):
    """Base exception for MCP Scaffold operations."""
    pass


class ConfigurationError(MCPScaffoldError):
    """Raised when configuration files are invalid."""
    pass


class ServerNotFoundError(MCPScaffoldError):
    """Raised when specified server doesn't exist."""
    pass


class ConflictError(MCPScaffoldError):
    """Raised when operation would create conflicts."""
    pass


class BackupError(MCPScaffoldError):
    """Raised when backup operations fail."""
    pass


def get_timestamp() -> str:
    """Get current timestamp for backup naming."""
    return datetime.now().strftime("%Y-%m-%d_%H-%M-%S")


def ensure_directory(path: Path) -> None:
    """Ensure directory exists, creating if necessary."""
    path.mkdir(parents=True, exist_ok=True)


def format_server_command(command: str, args: list, server_type: str = None, url: str = None) -> str:
    """Format server command for display."""
    if server_type == "http" and url:
        return f"{url} (HTTP)"
    elif command:
        if args:
            return f"{command} {' '.join(args)}"
        return command
    else:
        return "(no command)"


def get_scope_symbol(scope: str) -> str:
    """Get emoji/symbol for scope display."""
    symbols = {
        "local": "📍",
        "project": "📁",
        "user": "👤"
    }
    return symbols.get(scope, "❓")


def get_backup_dir() -> Path:
    """Get the default backup directory."""
    return Path.home() / ".mcp-scaffold" / "backups"


def validate_scope(scope: str) -> bool:
    """Validate scope name."""
    return scope in ["user", "project", "local"]


def pluralize(count: int, singular: str, plural: Optional[str] = None) -> str:
    """Return singular or plural form based on count."""
    if count == 1:
        return f"{count} {singular}"
    return f"{count} {plural or singular + 's'}"