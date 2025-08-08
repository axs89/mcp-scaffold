# MCP Scaffold - Architecture Documentation

This document contains technical implementation details for developers and contributors.

## Code Structure

```
mcp-scaffold/
├── src/
│   ├── mcp_scaffold/
│   │   ├── __init__.py
│   │   ├── cli.py              # Main CLI interface using Click
│   │   ├── config.py           # Configuration management
│   │   ├── backup.py           # Backup operations
│   │   ├── operations.py       # Copy/move operations
│   │   └── utils.py            # Utility functions
│   └── tests/
├── templates/                  # Project templates
├── docs/                       # Documentation
├── pyproject.toml
├── README.md
└── LICENSE
```

## Configuration Schema

### MCPServerConfig Model

```python
from pydantic import BaseModel
from typing import Dict, List, Optional

class MCPServerConfig(BaseModel):
    """MCP Server configuration."""
    command: str = ""  # Optional for HTTP servers
    args: List[str] = []
    env: Dict[str, str] = {}
    type: Optional[str] = None  # stdio, http, etc.
    url: Optional[str] = None  # For HTTP type servers
    
    class Config:
        extra = "allow"  # Allow additional fields
```

### MCPConfig Model

```python
class MCPConfig(BaseModel):
    mcpServers: Dict[str, MCPServerConfig] = {}
```

## Configuration File Locations

MCP Scaffold works with Claude Code's three configuration scopes:

1. **User Scope**: `~/.claude.json` - User-wide settings and MCP servers
2. **Project Scope**: `.mcp.json` - Shared with team via version control
3. **Local Scope**: `.claude.json` (in current directory) - Project-specific user settings

Note: The user scope uses `~/.claude.json` which contains both MCP servers and other Claude Code settings. The tool preserves all other settings when modifying MCP servers.

## Backup Implementation

### Backup Directory Structure

```
~/.mcp-scaffold/backups/
├── user/
│   ├── .claude.json.2025-08-07_14-30-15.bak
│   └── .claude.json.2025-08-07_14-25-10.bak
├── project/
│   ├── .mcp.json.2025-08-07_14-30-15.bak
│   └── .mcp.json.2025-08-07_14-25-10.bak
└── local/
    ├── .claude.json.2025-08-07_14-30-15.bak
    └── .claude.json.2025-08-07_14-25-10.bak
```

### Backup Creation Process

```python
def create_backup(config_path: Path, backup_dir: Path) -> Path:
    """Create timestamped backup of configuration file."""
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backup_name = f"{config_path.name}.{timestamp}.bak"
    backup_path = backup_dir / backup_name
    
    backup_dir.mkdir(parents=True, exist_ok=True)
    shutil.copy2(config_path, backup_path)
    
    return backup_path
```

## Scope Precedence Logic

When the same server exists in multiple scopes, the precedence order is:
1. Local (highest priority)
2. Project
3. User (lowest priority)

```python
def get_active_server(server_name: str) -> Tuple[str, MCPServerConfig]:
    """Determine which scope's server config takes precedence."""
    for scope in ["local", "project", "user"]:
        config = load_config_for_scope(scope)
        if server_name in config.mcpServers:
            return scope, config.mcpServers[server_name]
    
    raise ServerNotFoundError(f"Server {server_name} not found in any scope")
```

## Copy Operation Implementation

```python
def copy_server(server_name: str, from_scope: str, to_scope: str, 
                overwrite: bool = False) -> None:
    """Copy server configuration between scopes."""
    # Create backups
    backup_target_config(to_scope)
    
    # Load source configuration
    source_config = load_config_for_scope(from_scope)
    if server_name not in source_config.mcpServers:
        raise ServerNotFoundError(f"Server {server_name} not found in {from_scope}")
    
    # Load target configuration
    target_config = load_config_for_scope(to_scope)
    
    # Check for conflicts
    if not overwrite and server_name in target_config.mcpServers:
        raise ConflictError(f"Server {server_name} already exists in {to_scope}")
    
    # Perform copy
    target_config.mcpServers[server_name] = source_config.mcpServers[server_name]
    
    # Save configuration
    save_config_for_scope(to_scope, target_config)
```

## Error Handling Strategy

Custom exception hierarchy for clear error reporting:

```python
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
```

## File Handling Best Practices

- **Path Handling**: Use `pathlib.Path` for all file operations
- **JSON Formatting**: Maintain consistent 2-space indentation like Claude Code
- **Cross-platform**: Ensure Windows/macOS/Linux compatibility
- **Permissions**: Handle various file permission scenarios gracefully
- **Atomic Operations**: Use temporary files for safe configuration updates
- **Settings Preservation**: When modifying `~/.claude.json`, preserve all non-MCP settings

## Testing Strategy

- **Unit tests** - Test individual functions and operations
- **Integration tests** - Test full command workflows
- **Configuration tests** - Test various Claude Code configuration scenarios
- **Backup tests** - Verify backup and restore functionality
- **Edge case tests** - Handle malformed configs, missing files, etc.

## Dependencies

- **Python 3.8+** - Core runtime
- **Click** - Command-line interface framework
- **Rich** - Enhanced terminal output and formatting
- **Pydantic** - Configuration validation and parsing
- **PyYAML** - YAML configuration support

## Special Considerations

### HTTP Type Servers

Some MCP servers (like context7) use HTTP instead of stdio. These have:
- `type: "http"`
- `url` field instead of command/args
- Special display handling to show the URL

### Configuration File Preservation

When modifying `~/.claude.json`, the tool:
1. Loads the entire file
2. Updates only the `mcpServers` section
3. Preserves all other settings (tips history, preferences, etc.)
4. Saves with proper formatting

### Backup Safety

Every operation that modifies configurations:
1. Checks if the target file exists
2. Creates a timestamped backup if it does
3. Only then proceeds with modifications
4. Shows the backup location to the user

This ensures users can always recover from mistakes or unintended changes.