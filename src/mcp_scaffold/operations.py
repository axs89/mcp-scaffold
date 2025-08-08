"""Server copy/move operations for MCP Scaffold."""

from typing import Optional, List, Dict
from rich.console import Console
from rich.prompt import Confirm

from .config import ConfigManager, MCPServerConfig
from .backup import BackupManager
from .utils import (
    ConflictError,
    ServerNotFoundError,
    validate_scope,
    get_scope_symbol
)

console = Console()


class ServerOperations:
    """Handles server copy/move operations."""
    
    def __init__(self):
        self.config_manager = ConfigManager()
        self.backup_manager = BackupManager()
    
    def copy_server(
        self,
        name: str,
        from_scope: str,
        to_scope: str,
        overwrite: bool = False
    ) -> None:
        """Copy server configuration between scopes."""
        # Validate scopes
        if not validate_scope(from_scope):
            raise ValueError(f"Invalid source scope: {from_scope}")
        if not validate_scope(to_scope):
            raise ValueError(f"Invalid target scope: {to_scope}")
        
        # Load source configuration
        source_config = self.config_manager.load_config(from_scope)
        if name not in source_config.mcpServers:
            raise ServerNotFoundError(
                f"Server '{name}' not found in {from_scope} scope"
            )
        
        # Create backup of target configuration
        target_config_path = self.config_manager.get_config_path(to_scope)
        if target_config_path.exists():
            self.backup_manager.create_backup(target_config_path, to_scope)
        
        # Load target configuration
        target_config = self.config_manager.load_config(to_scope)
        
        # Check for conflicts
        if not overwrite and name in target_config.mcpServers:
            if not Confirm.ask(
                f"Server '{name}' already exists in {to_scope} scope. Overwrite?"
            ):
                raise ConflictError(f"Server '{name}' already exists in {to_scope}")
        
        # Perform copy
        target_config.mcpServers[name] = source_config.mcpServers[name]
        
        # Save configuration
        self.config_manager.save_config(to_scope, target_config)
        
        console.print(
            f"✓ Copied '{name}' from {get_scope_symbol(from_scope)} {from_scope} "
            f"to {get_scope_symbol(to_scope)} {to_scope}",
            style="green"
        )
    
    def move_server(
        self,
        name: str,
        from_scope: str,
        to_scope: str,
        overwrite: bool = False
    ) -> None:
        """Move server configuration between scopes."""
        # First copy the server
        self.copy_server(name, from_scope, to_scope, overwrite)
        
        # Then remove from source
        self.remove_server(name, from_scope, skip_backup=True)
        
        console.print(
            f"✓ Moved '{name}' from {get_scope_symbol(from_scope)} {from_scope} "
            f"to {get_scope_symbol(to_scope)} {to_scope}",
            style="green"
        )
    
    def copy_all_servers(
        self,
        from_scope: str,
        to_scope: str,
        overwrite: bool = False
    ) -> int:
        """Copy all servers from one scope to another."""
        # Validate scopes
        if not validate_scope(from_scope):
            raise ValueError(f"Invalid source scope: {from_scope}")
        if not validate_scope(to_scope):
            raise ValueError(f"Invalid target scope: {to_scope}")
        
        # Load source configuration
        source_config = self.config_manager.load_config(from_scope)
        if not source_config.mcpServers:
            console.print(f"No servers found in {from_scope} scope", style="yellow")
            return 0
        
        # Create backup of target configuration
        target_config_path = self.config_manager.get_config_path(to_scope)
        if target_config_path.exists():
            self.backup_manager.create_backup(target_config_path, to_scope)
        
        # Load target configuration
        target_config = self.config_manager.load_config(to_scope)
        
        # Check for conflicts
        conflicts = []
        for server_name in source_config.mcpServers:
            if server_name in target_config.mcpServers:
                conflicts.append(server_name)
        
        if conflicts and not overwrite:
            console.print(
                f"⚠ The following servers already exist in {to_scope}: "
                f"{', '.join(conflicts)}",
                style="yellow"
            )
            if not Confirm.ask("Overwrite existing servers?"):
                raise ConflictError("Operation cancelled due to conflicts")
        
        # Copy all servers
        copied_count = 0
        for server_name, server_config in source_config.mcpServers.items():
            target_config.mcpServers[server_name] = server_config
            copied_count += 1
        
        # Save configuration
        self.config_manager.save_config(to_scope, target_config)
        
        console.print(
            f"✓ Copied {copied_count} server(s) from "
            f"{get_scope_symbol(from_scope)} {from_scope} to "
            f"{get_scope_symbol(to_scope)} {to_scope}",
            style="green"
        )
        
        return copied_count
    
    def remove_server(
        self,
        name: str,
        scope: str,
        skip_backup: bool = False
    ) -> None:
        """Remove server from specific scope."""
        # Validate scope
        if not validate_scope(scope):
            raise ValueError(f"Invalid scope: {scope}")
        
        # Load configuration
        config = self.config_manager.load_config(scope)
        if name not in config.mcpServers:
            raise ServerNotFoundError(f"Server '{name}' not found in {scope} scope")
        
        # Create backup unless skipped
        if not skip_backup:
            config_path = self.config_manager.get_config_path(scope)
            if config_path.exists():
                self.backup_manager.create_backup(config_path, scope)
        
        # Remove server
        del config.mcpServers[name]
        
        # Save configuration
        self.config_manager.save_config(scope, config)
        
        if not skip_backup:  # Only show message if this is a standalone operation
            console.print(
                f"✓ Removed '{name}' from {get_scope_symbol(scope)} {scope}",
                style="green"
            )
    
    def bulk_copy(
        self,
        server_names: List[str],
        from_scope: str,
        to_scope: str,
        overwrite: bool = False
    ) -> int:
        """Copy multiple specific servers between scopes."""
        copied_count = 0
        
        for server_name in server_names:
            try:
                self.copy_server(server_name, from_scope, to_scope, overwrite)
                copied_count += 1
            except (ServerNotFoundError, ConflictError) as e:
                console.print(f"⚠ Failed to copy '{server_name}': {e}", style="yellow")
        
        return copied_count
    
    def bulk_move(
        self,
        server_names: List[str],
        from_scope: str,
        to_scope: str,
        overwrite: bool = False
    ) -> int:
        """Move multiple specific servers between scopes."""
        moved_count = 0
        
        for server_name in server_names:
            try:
                self.move_server(server_name, from_scope, to_scope, overwrite)
                moved_count += 1
            except (ServerNotFoundError, ConflictError) as e:
                console.print(f"⚠ Failed to move '{server_name}': {e}", style="yellow")
        
        return moved_count