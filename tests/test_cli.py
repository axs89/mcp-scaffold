"""Tests for CLI commands."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from click.testing import CliRunner
from mcp_scaffold.cli import cli
from mcp_scaffold.config import MCPConfig, MCPServerConfig


@pytest.fixture
def runner():
    """Create a CLI test runner."""
    return CliRunner()


def test_cli_version(runner):
    """Test version command."""
    result = runner.invoke(cli, ["--version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.output


def test_list_command(runner):
    """Test list command."""
    with patch("mcp_scaffold.cli.ConfigManager") as MockConfigManager:
        config_manager = MockConfigManager.return_value
        config_manager.get_all_server_names.return_value = {"test-server"}
        config_manager.list_servers_by_scope.return_value = {
            "user": {
                "test-server": MCPServerConfig(command="node", args=["server.js"])
            },
            "project": {},
            "local": {}
        }
        config_manager.get_active_scope_for_server.return_value = "user"
        
        result = runner.invoke(cli, ["list"])
        
        assert result.exit_code == 0
        assert "test-server" in result.output


def test_list_by_scope(runner):
    """Test list command with --by-scope option."""
    with patch("mcp_scaffold.cli.ConfigManager") as MockConfigManager:
        config_manager = MockConfigManager.return_value
        config_manager.list_servers_by_scope.return_value = {
            "user": {
                "server1": MCPServerConfig(command="node", args=[])
            },
            "project": {
                "server2": MCPServerConfig(command="python", args=[])
            },
            "local": {}
        }
        
        result = runner.invoke(cli, ["list", "--by-scope"])
        
        assert result.exit_code == 0
        assert "User Scope" in result.output
        assert "Project Scope" in result.output
        assert "server1" in result.output
        assert "server2" in result.output


def test_copy_command(runner):
    """Test copy command."""
    with patch("mcp_scaffold.cli.ServerOperations") as MockOperations:
        operations = MockOperations.return_value
        
        result = runner.invoke(cli, [
            "copy", "test-server",
            "--from", "user",
            "--to", "project"
        ])
        
        assert result.exit_code == 0
        operations.copy_server.assert_called_once_with(
            "test-server", "user", "project", False
        )


def test_move_command(runner):
    """Test move command."""
    with patch("mcp_scaffold.cli.ServerOperations") as MockOperations:
        operations = MockOperations.return_value
        
        result = runner.invoke(cli, [
            "move", "test-server",
            "--from", "user",
            "--to", "project"
        ])
        
        assert result.exit_code == 0
        operations.move_server.assert_called_once_with(
            "test-server", "user", "project", False
        )


def test_backup_create(runner):
    """Test backup create command."""
    with patch("mcp_scaffold.cli.BackupManager") as MockBackupManager:
        backup_manager = MockBackupManager.return_value
        backup_manager.create_full_backup.return_value = [Mock(), Mock()]
        
        result = runner.invoke(cli, ["backup", "create"])
        
        assert result.exit_code == 0
        backup_manager.create_full_backup.assert_called_once()


def test_backup_list(runner):
    """Test backup list command."""
    with patch("mcp_scaffold.cli.BackupManager") as MockBackupManager:
        from datetime import datetime
        from pathlib import Path
        from mcp_scaffold.backup import BackupInfo
        
        backup_manager = MockBackupManager.return_value
        backup_manager.list_backups.return_value = [
            BackupInfo(
                path=Path("/test/backup.bak"),
                scope="user",
                timestamp=datetime.now(),
                size=1024
            )
        ]
        
        result = runner.invoke(cli, ["backup", "list"])
        
        assert result.exit_code == 0
        assert "Available Backups" in result.output




def test_remove_command_with_confirmation(runner):
    """Test remove command with confirmation."""
    with patch("mcp_scaffold.cli.ServerOperations") as MockOperations:
        operations = MockOperations.return_value
        
        result = runner.invoke(cli, [
            "remove", "test-server",
            "--scope", "user",
            "--yes"
        ])
        
        assert result.exit_code == 0
        operations.remove_server.assert_called_once_with("test-server", "user")