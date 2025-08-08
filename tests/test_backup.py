"""Tests for backup operations."""

import pytest
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import Mock, patch, MagicMock
from mcp_scaffold.backup import BackupManager, BackupInfo
from mcp_scaffold.utils import BackupError


@pytest.fixture
def backup_manager(tmp_path):
    """Create BackupManager with temporary directory."""
    return BackupManager(backup_dir=tmp_path / "backups")


def test_create_backup(backup_manager, tmp_path):
    """Test creating a backup."""
    # Create a test config file
    config_file = tmp_path / "test.json"
    config_file.write_text('{"test": "data"}')
    
    # Create backup
    backup_path = backup_manager.create_backup(config_file, "user")
    
    # Verify backup was created
    assert backup_path.exists()
    assert backup_path.parent.name == "user"
    assert "test.json" in backup_path.name
    assert backup_path.read_text() == '{"test": "data"}'


def test_create_backup_nonexistent_file(backup_manager, tmp_path):
    """Test creating backup of non-existent file."""
    config_file = tmp_path / "nonexistent.json"
    
    with pytest.raises(BackupError):
        backup_manager.create_backup(config_file)


def test_restore_backup(backup_manager, tmp_path):
    """Test restoring from backup."""
    # Create original file and backup
    config_file = tmp_path / "test.json"
    config_file.write_text('{"original": "data"}')
    
    backup_path = backup_manager.create_backup(config_file, "user")
    
    # Modify original file
    config_file.write_text('{"modified": "data"}')
    
    # Restore from backup
    with patch.object(backup_manager, "create_backup"):  # Skip creating backup of current
        backup_manager.restore_backup(backup_path, config_file)
    
    # Verify file was restored
    assert config_file.read_text() == '{"original": "data"}'


def test_list_backups(backup_manager, tmp_path):
    """Test listing backups."""
    # Create test config files
    for i in range(3):
        config_file = tmp_path / f"test{i}.json"
        config_file.write_text(f'{{"test": {i}}}')
        backup_manager.create_backup(config_file, "user")
    
    # List backups
    backups = backup_manager.list_backups("user")
    
    # Verify
    assert len(backups) == 3
    assert all(isinstance(b, BackupInfo) for b in backups)
    assert all(b.scope == "user" for b in backups)


def test_cleanup_old_backups(backup_manager, tmp_path):
    """Test cleaning up old backups."""
    # Create multiple backups
    for i in range(5):
        config_file = tmp_path / f"test{i}.json"
        config_file.write_text(f'{{"test": {i}}}')
        backup_manager.create_backup(config_file, "user")
    
    # Clean old backups, keeping only 2
    removed = backup_manager.cleanup_old_backups(keep_count=2)
    
    # Verify
    assert removed == 3
    remaining = backup_manager.list_backups("user")
    assert len(remaining) == 2


def test_get_latest_backup(backup_manager, tmp_path):
    """Test getting the latest backup."""
    # Create multiple backups with slight delays
    config_file = tmp_path / "test.json"
    
    for i in range(3):
        config_file.write_text(f'{{"version": {i}}}')
        backup_manager.create_backup(config_file, "user")
    
    # Get latest backup
    latest = backup_manager.get_latest_backup("user")
    
    # Verify it's the most recent one
    assert latest is not None
    assert latest.scope == "user"
    
    # Should be the last one created
    all_backups = backup_manager.list_backups("user")
    assert latest.path == all_backups[0].path


def test_create_full_backup(backup_manager, tmp_path):
    """Test creating full backup of all scopes."""
    with patch("mcp_scaffold.backup.ConfigManager") as MockConfigManager:
        config_manager = MockConfigManager.return_value
        
        # Setup mock paths
        user_path = tmp_path / "user" / "settings.json"
        project_path = tmp_path / "project" / ".mcp.json"
        local_path = tmp_path / "local" / ".claude.json"
        
        # Create test files
        for path in [user_path, project_path, local_path]:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text('{"test": "data"}')
        
        config_manager.get_config_path.side_effect = [user_path, project_path, local_path]
        
        # Create full backup
        backup_paths = backup_manager.create_full_backup()
        
        # Verify
        assert len(backup_paths) == 3
        assert all(p.exists() for p in backup_paths)