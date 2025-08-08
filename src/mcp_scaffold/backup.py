"""Backup and restore operations for MCP configurations."""

import json
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from typing import List, Optional, NamedTuple
from rich.console import Console

from .utils import (
    BackupError,
    get_timestamp,
    ensure_directory,
    get_backup_dir,
    pluralize
)

console = Console()


class BackupInfo(NamedTuple):
    """Information about a backup file."""
    path: Path
    scope: str
    timestamp: datetime
    size: int


class BackupManager:
    """Manages configuration backups."""
    
    def __init__(self, backup_dir: Optional[Path] = None):
        self.backup_dir = backup_dir or get_backup_dir()
        ensure_directory(self.backup_dir)
    
    def create_backup(self, config_path: Path, scope: Optional[str] = None) -> Path:
        """Create timestamped backup of configuration file."""
        if not config_path.exists():
            raise BackupError(f"Configuration file does not exist: {config_path}")
        
        # Determine scope from path if not provided
        if scope is None:
            if "settings.json" in config_path.name:
                scope = "user"
            elif ".mcp.json" in config_path.name:
                scope = "project"
            elif ".claude.json" in config_path.name:
                scope = "local"
            else:
                scope = "unknown"
        
        # Create scope-specific backup directory
        scope_backup_dir = self.backup_dir / scope
        ensure_directory(scope_backup_dir)
        
        # Generate backup filename
        timestamp = get_timestamp()
        backup_name = f"{config_path.name}.{timestamp}.bak"
        backup_path = scope_backup_dir / backup_name
        
        try:
            shutil.copy2(config_path, backup_path)
            console.print(f"✓ Created backup: {backup_path}", style="green")
            return backup_path
        except Exception as e:
            raise BackupError(f"Failed to create backup: {e}")
    
    def restore_backup(self, backup_path: Path, target_path: Optional[Path] = None) -> None:
        """Restore configuration from backup."""
        if not backup_path.exists():
            raise BackupError(f"Backup file does not exist: {backup_path}")
        
        # Determine target path from backup filename if not provided
        if target_path is None:
            # Extract original filename from backup name
            parts = backup_path.name.split('.')
            if len(parts) >= 3:  # filename.ext.timestamp.bak
                original_name = '.'.join(parts[:-2])
                
                # Determine target based on scope directory
                scope = backup_path.parent.name
                if scope == "user":
                    target_path = Path.home() / ".claude" / "settings.json"
                elif scope == "project":
                    target_path = Path.cwd() / ".mcp.json"
                elif scope == "local":
                    target_path = Path.cwd() / ".claude.json"
                else:
                    raise BackupError(f"Cannot determine target path for backup: {backup_path}")
            else:
                raise BackupError(f"Invalid backup filename format: {backup_path.name}")
        
        # Create backup of current file before restoring
        if target_path.exists():
            self.create_backup(target_path)
        
        try:
            shutil.copy2(backup_path, target_path)
            console.print(f"✓ Restored from backup: {backup_path}", style="green")
        except Exception as e:
            raise BackupError(f"Failed to restore backup: {e}")
    
    def list_backups(self, scope: Optional[str] = None) -> List[BackupInfo]:
        """List available backups, optionally filtered by scope."""
        backups = []
        
        # Determine which scopes to check
        scopes = [scope] if scope else ["user", "project", "local"]
        
        for check_scope in scopes:
            scope_dir = self.backup_dir / check_scope
            if not scope_dir.exists():
                continue
            
            for backup_file in scope_dir.glob("*.bak"):
                # Parse timestamp from filename
                parts = backup_file.name.split('.')
                if len(parts) >= 3:
                    timestamp_str = parts[-2]
                    try:
                        timestamp = datetime.strptime(timestamp_str, "%Y-%m-%d_%H-%M-%S")
                    except ValueError:
                        continue
                    
                    backups.append(BackupInfo(
                        path=backup_file,
                        scope=check_scope,
                        timestamp=timestamp,
                        size=backup_file.stat().st_size
                    ))
        
        # Sort by timestamp, newest first
        backups.sort(key=lambda b: b.timestamp, reverse=True)
        return backups
    
    def cleanup_old_backups(self, keep_count: int = 10, keep_days: Optional[int] = None) -> int:
        """Clean up old backups, keeping specified number or age."""
        if keep_count < 1:
            raise BackupError("Must keep at least 1 backup")
        
        removed_count = 0
        cutoff_date = None
        
        if keep_days is not None:
            cutoff_date = datetime.now() - timedelta(days=keep_days)
        
        for scope in ["user", "project", "local"]:
            backups = self.list_backups(scope)
            
            # Skip if not enough backups
            if len(backups) <= keep_count:
                continue
            
            # Remove old backups
            for i, backup in enumerate(backups):
                # Keep the specified number of most recent backups
                if i < keep_count:
                    continue
                
                # Check age if specified
                if cutoff_date and backup.timestamp > cutoff_date:
                    continue
                
                try:
                    backup.path.unlink()
                    removed_count += 1
                except Exception as e:
                    console.print(f"⚠ Failed to remove {backup.path}: {e}", style="yellow")
        
        if removed_count > 0:
            console.print(f"✓ Removed {pluralize(removed_count, 'old backup')}", style="green")
        
        return removed_count
    
    def create_full_backup(self) -> List[Path]:
        """Create backups of all configuration files."""
        from .config import ConfigManager
        
        config_manager = ConfigManager()
        backup_paths = []
        
        for scope in ["user", "project", "local"]:
            config_path = config_manager.get_config_path(scope)
            if config_path.exists():
                try:
                    backup_path = self.create_backup(config_path, scope)
                    backup_paths.append(backup_path)
                except BackupError as e:
                    console.print(f"⚠ Failed to backup {scope}: {e}", style="yellow")
        
        return backup_paths
    
    def get_latest_backup(self, scope: Optional[str] = None) -> Optional[BackupInfo]:
        """Get the most recent backup, optionally for specific scope."""
        backups = self.list_backups(scope)
        return backups[0] if backups else None