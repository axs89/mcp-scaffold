# Claude.md - MCP Scaffold Development Guide

This document contains Claude Code-specific instructions and context for developing the MCP Scaffold utility.

## Project Context

MCP Scaffold is a command-line utility designed to solve limitations in Claude Code's built-in MCP server management. The tool focuses on providing better visibility into scope configurations and safer operations through automatic backups.

## Development Instructions for Claude

When working on this project, please follow these guidelines:

### Project Structure

Create the following structure in the `~/dev/mcp-scaffold` directory:

```
mcp-scaffold/
├── src/
│   └── mcp_scaffold/
│       ├── __init__.py
│       ├── cli.py              # Main CLI using Click framework
│       ├── config.py           # Configuration file management
│       ├── backup.py           # Backup/restore operations
│       ├── operations.py       # Copy/move server operations
│       ├── validation.py       # Configuration validation
│       ├── health.py           # Server health checks
│       └── utils.py            # Utility functions
├── tests/
│   ├── test_config.py
│   ├── test_operations.py
│   ├── test_backup.py
│   └── test_cli.py
├── templates/                  # Project templates for common setups
├── pyproject.toml
├── requirements.txt
├── README.md                   # Main documentation (already created)
└── Claude.md                   # This file
```

### Key Implementation Priorities

1. **Safety First**: Every operation that modifies configuration files must create a backup first
2. **Scope Awareness**: Always be explicit about which scope operations affect
3. **Error Handling**: Provide clear, actionable error messages
4. **User Experience**: Make common operations simple and intuitive

### Configuration File Locations

The tool works with these Claude Code configuration files:

- **User scope**: `~/.claude/settings.json` - Cross-project personal servers
- **Project scope**: `.mcp.json` - Team-shared servers (version controlled)
- **Local scope**: `~/.claude.json` - Project-specific personal servers

### Core Classes to Implement

```python
# config.py
class ConfigManager:
    """Handles loading/saving configurations for all scopes."""
    
    def load_config(self, scope: str) -> MCPConfig
    def save_config(self, scope: str, config: MCPConfig) -> None
    def get_config_path(self, scope: str) -> Path
    def list_servers_by_scope(self) -> Dict[str, Dict[str, MCPServerConfig]]

# backup.py
class BackupManager:
    """Manages configuration backups."""
    
    def create_backup(self, config_path: Path) -> Path
    def restore_backup(self, backup_path: Path) -> None
    def list_backups(self) -> List[BackupInfo]
    def cleanup_old_backups(self, keep_count: int) -> None

# operations.py
class ServerOperations:
    """Handles server copy/move operations."""
    
    def copy_server(self, name: str, from_scope: str, to_scope: str) -> None
    def move_server(self, name: str, from_scope: str, to_scope: str) -> None
    def copy_all_servers(self, from_scope: str, to_scope: str) -> None
    def remove_server(self, name: str, scope: str) -> None
```

### Command Line Interface

Use Click framework for the CLI. Main commands structure:

```python
@click.group()
def cli():
    """MCP Scaffold - Enhanced MCP server management for Claude Code."""
    pass

@cli.command()
@click.option('--by-scope', is_flag=True, help='Group output by scope')
@click.option('--scope', type=click.Choice(['user', 'project', 'local']))
def list(by_scope, scope):
    """List MCP servers with scope information."""
    pass

@cli.command()
@click.argument('server_name')
@click.option('--from', 'from_scope', required=True, type=click.Choice(['user', 'project', 'local']))
@click.option('--to', 'to_scope', required=True, type=click.Choice(['user', 'project', 'local']))
@click.option('--overwrite', is_flag=True, help='Overwrite if server exists in target scope')
def copy(server_name, from_scope, to_scope, overwrite):
    """Copy server configuration between scopes."""
    pass
```

### Testing Approach

- Create temporary configuration files for testing
- Mock file system operations where appropriate
- Test both successful operations and error conditions
- Include tests for backup/restore functionality

### Example Code Snippets

Use these as starting points for implementation:

#### Configuration Loading

```python
def load_config_for_scope(scope: str) -> MCPConfig:
    """Load configuration for specified scope."""
    config_path = get_config_path_for_scope(scope)
    
    if not config_path.exists():
        return MCPConfig(mcpServers={})
    
    try:
        with open(config_path, 'r') as f:
            data = json.load(f)
        return MCPConfig(**data)
    except (json.JSONDecodeError, ValidationError) as e:
        raise ConfigurationError(f"Invalid configuration in {config_path}: {e}")
```

#### Backup Creation

```python
def create_backup_before_operation(config_path: Path) -> Path:
    """Create timestamped backup before modifying configuration."""
    backup_dir = Path.home() / ".mcp-scaffold" / "backups" / config_path.parent.name
    backup_dir.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
    backup_name = f"{config_path.name}.{timestamp}.bak"
    backup_path = backup_dir / backup_name
    
    if config_path.exists():
        shutil.copy2(config_path, backup_path)
        click.echo(f"✓ Created backup: {backup_path}")
        return backup_path
    
    return None
```

#### Enhanced Server Listing

```python
def list_servers_with_scopes() -> None:
    """Display servers with scope information and precedence."""
    config_manager = ConfigManager()
    servers_by_scope = config_manager.list_servers_by_scope()
    
    # Collect all unique server names
    all_server_names = set()
    for scope_servers in servers_by_scope.values():
        all_server_names.update(scope_servers.keys())
    
    click.echo("MCP Servers with Scope Information:\n")
    
    for server_name in sorted(all_server_names):
        click.echo(f"📡 {server_name}")
        
        # Show all scopes where this server exists
        for scope in ["local", "project", "user"]:
            if server_name in servers_by_scope.get(scope, {}):
                server_config = servers_by_scope[scope][server_name]
                command = server_config.command
                args = " ".join(server_config.args)
                
                # Mark which scope takes precedence
                precedence_marker = " ← ACTIVE" if scope == "local" else ""
                click.echo(f"  [{scope.upper()}] {command} {args}{precedence_marker}")
        
        click.echo()  # Empty line between servers
```

### Development Workflow

1. **Start with core classes** - ConfigManager, BackupManager first
2. **Implement basic commands** - list, copy, move
3. **Add safety features** - backup creation, validation
4. **Enhance user experience** - rich output, progress indicators
5. **Add advanced features** - templates, bulk operations

### Error Handling Strategy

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

### Dependencies

Add these to requirements.txt:

```
click>=8.0.0
rich>=13.0.0
pydantic>=2.0.0
pyyaml>=6.0.0
```

### Output Formatting

Use Rich library for enhanced terminal output:

```python
from rich.console import Console
from rich.table import Table
from rich.panel import Panel

console = Console()

def display_servers_table(servers_by_scope):
    """Display servers in a formatted table."""
    table = Table(title="MCP Servers by Scope")
    table.add_column("Server Name", style="cyan")
    table.add_column("Scope", style="magenta")
    table.add_column("Command", style="green")
    table.add_column("Status", style="yellow")
    
    for scope, servers in servers_by_scope.items():
        for name, config in servers.items():
            table.add_row(name, scope.upper(), config.command, "Active" if scope == "local" else "Override")
    
    console.print(table)
```

### Integration with Claude Code

The tool should integrate smoothly with existing Claude Code workflows:

- Respect Claude Code's configuration file formats exactly
- Provide commands that complement `claude mcp` commands
- Offer migration paths from manual JSON editing
- Support team collaboration through project-scoped configurations

### Testing Commands

Create these test commands for development:

```bash
# Test basic functionality
mcp-scaffold list
mcp-scaffold list --by-scope

# Test copy operations
mcp-scaffold copy postgres --from user --to project

# Test backup functionality
mcp-scaffold backup
mcp-scaffold backup list
```

### Future Integration Points

Consider these areas for future enhancement:

- Integration with Claude Code's import commands
- VS Code extension for GUI management
- GitHub Actions for automated configuration validation
- Template marketplace for common server configurations

## Development Notes

- **File Path Handling**: Use pathlib.Path for all file operations
- **JSON Formatting**: Maintain consistent 2-space indentation like Claude Code
- **Cross-platform**: Ensure Windows/macOS/Linux compatibility
- **Permissions**: Handle various file permission scenarios gracefully
- **Atomic Operations**: Use temporary files for safe configuration updates

This tool should feel like a natural extension of Claude Code's existing MCP management capabilities while providing the missing features for professional development workflows.
