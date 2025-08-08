"""Tests for server operations."""

import pytest
from unittest.mock import Mock, patch, MagicMock
from mcp_scaffold.operations import ServerOperations
from mcp_scaffold.config import MCPConfig, MCPServerConfig
from mcp_scaffold.utils import ServerNotFoundError, ConflictError


@pytest.fixture
def server_ops():
    """Create ServerOperations instance with mocked dependencies."""
    with patch("mcp_scaffold.operations.ConfigManager"):
        with patch("mcp_scaffold.operations.BackupManager"):
            return ServerOperations()


def test_copy_server_success(server_ops):
    """Test successful server copy operation."""
    # Setup mocks
    source_config = MCPConfig(
        mcpServers={
            "test-server": MCPServerConfig(command="node", args=["server.js"])
        }
    )
    target_config = MCPConfig(mcpServers={})
    
    server_ops.config_manager.load_config.side_effect = [source_config, target_config]
    server_ops.config_manager.get_config_path.return_value.exists.return_value = True
    
    # Execute
    server_ops.copy_server("test-server", "user", "project", overwrite=False)
    
    # Verify
    server_ops.backup_manager.create_backup.assert_called_once()
    server_ops.config_manager.save_config.assert_called_once()
    
    # Check that server was copied
    saved_config = server_ops.config_manager.save_config.call_args[0][1]
    assert "test-server" in saved_config.mcpServers
    assert saved_config.mcpServers["test-server"].command == "node"


def test_copy_server_not_found(server_ops):
    """Test copying non-existent server."""
    source_config = MCPConfig(mcpServers={})
    
    server_ops.config_manager.load_config.return_value = source_config
    
    with pytest.raises(ServerNotFoundError):
        server_ops.copy_server("non-existent", "user", "project")


def test_copy_server_conflict(server_ops):
    """Test copying server when it already exists in target."""
    source_config = MCPConfig(
        mcpServers={
            "test-server": MCPServerConfig(command="node", args=["server.js"])
        }
    )
    target_config = MCPConfig(
        mcpServers={
            "test-server": MCPServerConfig(command="python", args=["server.py"])
        }
    )
    
    server_ops.config_manager.load_config.side_effect = [source_config, target_config]
    server_ops.config_manager.get_config_path.return_value.exists.return_value = True
    
    with patch("mcp_scaffold.operations.Confirm.ask", return_value=False):
        with pytest.raises(ConflictError):
            server_ops.copy_server("test-server", "user", "project", overwrite=False)


def test_move_server(server_ops):
    """Test moving server between scopes."""
    # Setup for successful copy
    source_config = MCPConfig(
        mcpServers={
            "test-server": MCPServerConfig(command="node", args=["server.js"])
        }
    )
    target_config = MCPConfig(mcpServers={})
    
    server_ops.config_manager.load_config.side_effect = [
        source_config,  # For copy
        target_config,  # For copy
        source_config   # For remove
    ]
    server_ops.config_manager.get_config_path.return_value.exists.return_value = True
    
    # Execute
    server_ops.move_server("test-server", "user", "project")
    
    # Verify copy and remove were called
    assert server_ops.config_manager.save_config.call_count == 2  # Once for copy, once for remove


def test_copy_all_servers(server_ops):
    """Test copying all servers from one scope to another."""
    source_config = MCPConfig(
        mcpServers={
            "server1": MCPServerConfig(command="node", args=["s1.js"]),
            "server2": MCPServerConfig(command="python", args=["s2.py"])
        }
    )
    target_config = MCPConfig(mcpServers={})
    
    server_ops.config_manager.load_config.side_effect = [source_config, target_config]
    server_ops.config_manager.get_config_path.return_value.exists.return_value = True
    
    # Execute
    count = server_ops.copy_all_servers("user", "project")
    
    # Verify
    assert count == 2
    server_ops.backup_manager.create_backup.assert_called_once()
    
    # Check that all servers were copied
    saved_config = server_ops.config_manager.save_config.call_args[0][1]
    assert "server1" in saved_config.mcpServers
    assert "server2" in saved_config.mcpServers


def test_remove_server(server_ops):
    """Test removing server from scope."""
    config = MCPConfig(
        mcpServers={
            "test-server": MCPServerConfig(command="node", args=["server.js"])
        }
    )
    
    server_ops.config_manager.load_config.return_value = config
    server_ops.config_manager.get_config_path.return_value.exists.return_value = True
    
    # Execute
    server_ops.remove_server("test-server", "user")
    
    # Verify
    server_ops.backup_manager.create_backup.assert_called_once()
    
    # Check that server was removed
    saved_config = server_ops.config_manager.save_config.call_args[0][1]
    assert "test-server" not in saved_config.mcpServers