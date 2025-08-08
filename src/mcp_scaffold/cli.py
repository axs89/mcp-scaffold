"""Command-line interface for MCP Scaffold."""

import sys
from pathlib import Path
from typing import Optional, List
import click
from rich.console import Console
from rich.table import Table
from rich.panel import Panel
from rich.text import Text

from .config import ConfigManager
from .backup import BackupManager
from .operations import ServerOperations
from .utils import (
    get_scope_symbol,
    format_server_command,
    pluralize,
    MCPScaffoldError
)

console = Console()


@click.group()
@click.version_option(version="0.1.0", prog_name="mcp-scaffold")
def cli():
    """MCP Scaffold - Enhanced MCP server management for Claude Code.
    
    Manage Model Context Protocol (MCP) server configurations across
    different scopes with backup, copy, and move operations.
    """
    pass


@cli.command()
@click.option(
    "--by-scope",
    is_flag=True,
    help="Group output by scope"
)
@click.option(
    "--scope",
    type=click.Choice(["user", "project", "local"]),
    help="List servers in specific scope only"
)
def list(by_scope: bool, scope: Optional[str]):
    """List MCP servers with scope information."""
    config_manager = ConfigManager()
    
    if scope:
        # List servers in specific scope
        config = config_manager.load_config(scope)
        if not config.mcpServers:
            console.print(f"No servers configured in {scope} scope", style="yellow")
            return
        
        table = Table(title=f"MCP Servers in {scope.title()} Scope")
        table.add_column("Server Name", style="cyan", no_wrap=True)
        table.add_column("Command", style="green")
        table.add_column("Args", style="blue")
        
        for server_name, server_config in config.mcpServers.items():
            args_str = " ".join(server_config.args) if server_config.args else "—"
            table.add_row(server_name, server_config.command, args_str)
        
        console.print(table)
        return
    
    servers_by_scope = config_manager.list_servers_by_scope()
    
    if by_scope:
        # Display grouped by scope
        for check_scope in ["local", "project", "user"]:
            scope_servers = servers_by_scope.get(check_scope, {})
            if not scope_servers:
                continue
            
            console.print(f"\n{get_scope_symbol(check_scope)} {check_scope.title()} Scope:", style="bold")
            
            for server_name, server_config in scope_servers.items():
                command_str = format_server_command(
                    server_config.command, 
                    server_config.args,
                    server_config.type,
                    server_config.url
                )
                console.print(f"  • {server_name}: {command_str}", style="cyan")
    else:
        # Display all servers with scope information
        all_server_names = config_manager.get_all_server_names()
        
        if not all_server_names:
            console.print("No MCP servers configured", style="yellow")
            return
        
        console.print("MCP Servers with Scope Information:\n")
        
        for server_name in sorted(all_server_names):
            console.print(f"📡 {server_name}", style="bold cyan")
            
            # Show all scopes where this server exists
            for check_scope in ["local", "project", "user"]:
                if server_name in servers_by_scope.get(check_scope, {}):
                    server_config = servers_by_scope[check_scope][server_name]
                    command_str = format_server_command(
                        server_config.command, 
                        server_config.args,
                        server_config.type,
                        server_config.url
                    )
                    
                    # Mark which scope takes precedence
                    active_scope = config_manager.get_active_scope_for_server(server_name)
                    precedence_marker = " ← ACTIVE" if check_scope == active_scope else ""
                    
                    scope_icon = get_scope_symbol(check_scope)
                    console.print(f"  {scope_icon} [{check_scope.upper()}] {command_str}{precedence_marker}")
            
            console.print()  # Empty line between servers


@cli.command()
@click.argument("server_name")
@click.option(
    "--from",
    "from_scope",
    required=True,
    type=click.Choice(["user", "project", "local"]),
    help="Source scope"
)
@click.option(
    "--to",
    "to_scope",
    required=True,
    type=click.Choice(["user", "project", "local"]),
    help="Target scope"
)
@click.option(
    "--overwrite",
    is_flag=True,
    help="Overwrite if server exists in target scope"
)
def copy(server_name: str, from_scope: str, to_scope: str, overwrite: bool):
    """Copy server configuration between scopes."""
    try:
        operations = ServerOperations()
        operations.copy_server(server_name, from_scope, to_scope, overwrite)
    except MCPScaffoldError as e:
        console.print(f"Error: {e}", style="red")
        sys.exit(1)


@cli.command()
@click.argument("server_name")
@click.option(
    "--from",
    "from_scope",
    required=True,
    type=click.Choice(["user", "project", "local"]),
    help="Source scope"
)
@click.option(
    "--to",
    "to_scope",
    required=True,
    type=click.Choice(["user", "project", "local"]),
    help="Target scope"
)
@click.option(
    "--overwrite",
    is_flag=True,
    help="Overwrite if server exists in target scope"
)
def move(server_name: str, from_scope: str, to_scope: str, overwrite: bool):
    """Move server configuration between scopes."""
    try:
        operations = ServerOperations()
        operations.move_server(server_name, from_scope, to_scope, overwrite)
    except MCPScaffoldError as e:
        console.print(f"Error: {e}", style="red")
        sys.exit(1)


@cli.command(name="copy-all")
@click.option(
    "--from",
    "from_scope",
    required=True,
    type=click.Choice(["user", "project", "local"]),
    help="Source scope"
)
@click.option(
    "--to",
    "to_scope",
    required=True,
    type=click.Choice(["user", "project", "local"]),
    help="Target scope"
)
@click.option(
    "--overwrite",
    is_flag=True,
    help="Overwrite existing servers in target scope"
)
def copy_all(from_scope: str, to_scope: str, overwrite: bool):
    """Copy all servers from one scope to another."""
    try:
        operations = ServerOperations()
        count = operations.copy_all_servers(from_scope, to_scope, overwrite)
        if count == 0:
            console.print("No servers copied", style="yellow")
    except MCPScaffoldError as e:
        console.print(f"Error: {e}", style="red")
        sys.exit(1)


@cli.command()
@click.argument("server_name")
@click.option(
    "--scope",
    required=True,
    type=click.Choice(["user", "project", "local"]),
    help="Scope to remove from"
)
@click.option(
    "--yes",
    "-y",
    is_flag=True,
    help="Skip confirmation"
)
def remove(server_name: str, scope: str, yes: bool):
    """Remove server from specific scope."""
    if not yes:
        if not click.confirm(f"Remove '{server_name}' from {scope} scope?"):
            console.print("Cancelled", style="yellow")
            return
    
    try:
        operations = ServerOperations()
        operations.remove_server(server_name, scope)
    except MCPScaffoldError as e:
        console.print(f"Error: {e}", style="red")
        sys.exit(1)


@cli.group()
def backup():
    """Backup operations for MCP configurations."""
    pass


@backup.command(name="create")
@click.option(
    "--scope",
    type=click.Choice(["user", "project", "local"]),
    help="Backup specific scope only"
)
def backup_create(scope: Optional[str]):
    """Create manual backup of configurations."""
    backup_manager = BackupManager()
    
    if scope:
        config_manager = ConfigManager()
        config_path = config_manager.get_config_path(scope)
        if not config_path.exists():
            console.print(f"No configuration file for {scope} scope", style="yellow")
            return
        
        try:
            backup_manager.create_backup(config_path, scope)
        except MCPScaffoldError as e:
            console.print(f"Error: {e}", style="red")
            sys.exit(1)
    else:
        # Backup all scopes
        backup_paths = backup_manager.create_full_backup()
        if backup_paths:
            console.print(f"\n✓ Created {len(backup_paths)} backup(s)", style="green")
        else:
            console.print("No configuration files to backup", style="yellow")


@backup.command(name="list")
@click.option(
    "--scope",
    type=click.Choice(["user", "project", "local"]),
    help="List backups for specific scope"
)
def backup_list(scope: Optional[str]):
    """List available backups."""
    backup_manager = BackupManager()
    backups = backup_manager.list_backups(scope)
    
    if not backups:
        console.print("No backups found", style="yellow")
        return
    
    table = Table(title="Available Backups")
    table.add_column("Timestamp", style="cyan")
    table.add_column("Scope", style="magenta")
    table.add_column("File", style="green")
    table.add_column("Size", style="blue")
    
    for backup_info in backups:
        timestamp_str = backup_info.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        size_str = f"{backup_info.size:,} bytes"
        table.add_row(
            timestamp_str,
            backup_info.scope,
            backup_info.path.name,
            size_str
        )
    
    console.print(table)


@backup.command(name="restore")
@click.option(
    "--backup",
    "backup_timestamp",
    help="Backup timestamp (YYYY-MM-DD_HH-MM-SS)"
)
@click.option(
    "--latest",
    is_flag=True,
    help="Restore from latest backup"
)
@click.option(
    "--scope",
    type=click.Choice(["user", "project", "local"]),
    help="Scope to restore"
)
def backup_restore(backup_timestamp: Optional[str], latest: bool, scope: Optional[str]):
    """Restore from backup."""
    backup_manager = BackupManager()
    
    if latest:
        backup_info = backup_manager.get_latest_backup(scope)
        if not backup_info:
            console.print("No backups found", style="yellow")
            return
        
        try:
            backup_manager.restore_backup(backup_info.path)
        except MCPScaffoldError as e:
            console.print(f"Error: {e}", style="red")
            sys.exit(1)
    elif backup_timestamp:
        # Find backup by timestamp
        backups = backup_manager.list_backups(scope)
        matching = [
            b for b in backups
            if backup_timestamp in b.path.name
        ]
        
        if not matching:
            console.print(f"No backup found with timestamp: {backup_timestamp}", style="red")
            sys.exit(1)
        
        if len(matching) > 1:
            console.print("Multiple backups match. Please be more specific.", style="yellow")
            for backup_info in matching:
                console.print(f"  • {backup_info.path.name}")
            sys.exit(1)
        
        try:
            backup_manager.restore_backup(matching[0].path)
        except MCPScaffoldError as e:
            console.print(f"Error: {e}", style="red")
            sys.exit(1)
    else:
        console.print("Please specify --backup or --latest", style="red")
        sys.exit(1)


@backup.command(name="clean")
@click.option(
    "--keep",
    default=10,
    type=int,
    help="Number of backups to keep (default: 10)"
)
@click.option(
    "--keep-days",
    type=int,
    help="Keep backups newer than N days"
)
def backup_clean(keep: int, keep_days: Optional[int]):
    """Clean old backups."""
    backup_manager = BackupManager()
    
    try:
        removed = backup_manager.cleanup_old_backups(keep, keep_days)
        if removed == 0:
            console.print("No backups removed", style="yellow")
    except MCPScaffoldError as e:
        console.print(f"Error: {e}", style="red")
        sys.exit(1)


@cli.command()
@click.option(
    "--scope",
    required=True,
    type=click.Choice(["user", "project", "local"]),
    help="Scope to export from"
)
@click.option(
    "--output",
    "-o",
    required=True,
    type=click.Path(),
    help="Output file path"
)
def export(scope: str, output: str):
    """Export servers from a scope to a file."""
    config_manager = ConfigManager()
    config = config_manager.load_config(scope)
    
    if not config.mcpServers:
        console.print(f"No servers in {scope} scope to export", style="yellow")
        return
    
    import json
    output_path = Path(output)
    
    try:
        with open(output_path, 'w') as f:
            json.dump(config.dict(), f, indent=2)
        
        console.print(
            f"✓ Exported {len(config.mcpServers)} server(s) to {output_path}",
            style="green"
        )
    except Exception as e:
        console.print(f"Error exporting: {e}", style="red")
        sys.exit(1)


@cli.command()
@click.option(
    "--scope",
    required=True,
    type=click.Choice(["user", "project", "local"]),
    help="Scope to import to"
)
@click.option(
    "--input",
    "-i",
    "input_file",
    required=True,
    type=click.Path(exists=True),
    help="Input file path"
)
@click.option(
    "--merge",
    is_flag=True,
    help="Merge with existing servers (otherwise replace)"
)
def import_(scope: str, input_file: str, merge: bool):
    """Import servers from a file to a scope."""
    import json
    from .config import MCPConfig
    
    config_manager = ConfigManager()
    backup_manager = BackupManager()
    
    # Load input file
    try:
        with open(input_file, 'r') as f:
            data = json.load(f)
        import_config = MCPConfig(**data)
    except Exception as e:
        console.print(f"Error reading input file: {e}", style="red")
        sys.exit(1)
    
    if not import_config.mcpServers:
        console.print("No servers in import file", style="yellow")
        return
    
    # Backup current configuration
    config_path = config_manager.get_config_path(scope)
    if config_path.exists():
        backup_manager.create_backup(config_path, scope)
    
    # Load current configuration
    current_config = config_manager.load_config(scope)
    
    if merge:
        # Merge servers
        for server_name, server_config in import_config.mcpServers.items():
            current_config.mcpServers[server_name] = server_config
    else:
        # Replace servers
        current_config = import_config
    
    # Save configuration
    try:
        config_manager.save_config(scope, current_config)
        console.print(
            f"✓ Imported {len(import_config.mcpServers)} server(s) to {scope} scope",
            style="green"
        )
    except Exception as e:
        console.print(f"Error saving configuration: {e}", style="red")
        sys.exit(1)


def main():
    """Main entry point for the CLI."""
    try:
        cli()
    except KeyboardInterrupt:
        console.print("\nCancelled by user", style="yellow")
        sys.exit(130)
    except Exception as e:
        console.print(f"Unexpected error: {e}", style="red")
        sys.exit(1)


if __name__ == "__main__":
    main()