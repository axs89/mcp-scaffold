"""Tests for configuration management."""

import json
import pytest
from pathlib import Path
from unittest.mock import Mock, patch, mock_open
from mcp_scaffold.config import ConfigManager, MCPConfig, MCPServerConfig
from mcp_scaffold.utils import ConfigurationError, ServerNotFoundError


def test_get_config_path():
    """Test getting configuration paths for different scopes."""
    config_manager = ConfigManager()
    
    assert config_manager.get_config_path("user") == Path.home() / ".claude" / "settings.json"
    assert config_manager.get_config_path("project") == Path.cwd() / ".mcp.json"
    assert config_manager.get_config_path("local") == Path.cwd() / ".claude.json"
    
    with pytest.raises(ConfigurationError):
        config_manager.get_config_path("invalid")


def test_load_config_empty():
    """Test loading configuration when file doesn't exist."""
    config_manager = ConfigManager()
    
    with patch("pathlib.Path.exists", return_value=False):
        config = config_manager.load_config("user")
        assert config.mcpServers == {}


def test_load_config_valid():
    """Test loading valid configuration."""
    config_manager = ConfigManager()
    test_data = {
        "mcpServers": {
            "test-server": {
                "command": "node",
                "args": ["server.js"],
                "env": {"API_KEY": "test"}
            }
        }
    }
    
    with patch("pathlib.Path.exists", return_value=True):
        with patch("builtins.open", mock_open(read_data=json.dumps(test_data))):
            config = config_manager.load_config("project")
            
            assert "test-server" in config.mcpServers
            assert config.mcpServers["test-server"].command == "node"
            assert config.mcpServers["test-server"].args == ["server.js"]


def test_save_config():
    """Test saving configuration."""
    config_manager = ConfigManager()
    config = MCPConfig(
        mcpServers={
            "test-server": MCPServerConfig(
                command="python",
                args=["server.py"]
            )
        }
    )
    
    with patch("pathlib.Path.mkdir"):
        with patch("pathlib.Path.exists", return_value=False):
            with patch("builtins.open", mock_open()) as mock_file:
                config_manager.save_config("project", config)
                
                # Check that json.dump was called with correct data
                written_data = "".join(
                    call.args[0] for call in mock_file().write.call_args_list
                )
                parsed = json.loads(written_data)
                assert "mcpServers" in parsed
                assert "test-server" in parsed["mcpServers"]


def test_server_exists():
    """Test checking if server exists in scope."""
    config_manager = ConfigManager()
    test_data = {
        "mcpServers": {
            "existing-server": {
                "command": "node",
                "args": []
            }
        }
    }
    
    with patch("pathlib.Path.exists", return_value=True):
        with patch("builtins.open", mock_open(read_data=json.dumps(test_data))):
            assert config_manager.server_exists("existing-server", "user")
            assert not config_manager.server_exists("non-existing", "user")


def test_get_server():
    """Test getting server configuration."""
    config_manager = ConfigManager()
    test_data = {
        "mcpServers": {
            "test-server": {
                "command": "node",
                "args": ["server.js"]
            }
        }
    }
    
    with patch("pathlib.Path.exists", return_value=True):
        with patch("builtins.open", mock_open(read_data=json.dumps(test_data))):
            scope, server_config = config_manager.get_server("test-server", "user")
            
            assert scope == "user"
            assert server_config.command == "node"
            assert server_config.args == ["server.js"]
            
            with pytest.raises(ServerNotFoundError):
                config_manager.get_server("non-existing", "user")