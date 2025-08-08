"""Configuration management for MCP Scaffold."""

import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from pydantic import BaseModel, Field
from rich.console import Console

from .utils import MCPScaffoldError, ConfigurationError, ServerNotFoundError

console = Console()


class MCPServerConfig(BaseModel):
    """MCP Server configuration."""
    command: str = ""  # Make optional for HTTP servers
    args: List[str] = Field(default_factory=list)
    env: Dict[str, str] = Field(default_factory=dict)
    type: Optional[str] = None  # stdio, http, etc.
    url: Optional[str] = None  # For HTTP type servers
    
    class Config:
        extra = "allow"  # Allow additional fields we don't know about


class MCPConfig(BaseModel):
    """MCP configuration for a scope."""
    mcpServers: Dict[str, MCPServerConfig] = Field(default_factory=dict)


class ConfigManager:
    """Handles loading/saving configurations for all scopes."""
    
    def __init__(self):
        # Claude Code uses ~/.claude.json for user-level MCP servers
        self.user_config_path = Path.home() / ".claude.json"
        self.project_config_path = Path.cwd() / ".mcp.json"
        self.local_config_path = Path.cwd() / ".claude.json"
        
    def get_config_path(self, scope: str) -> Path:
        """Get configuration file path for the specified scope."""
        if scope == "user":
            return self.user_config_path
        elif scope == "project":
            return self.project_config_path
        elif scope == "local":
            return self.local_config_path
        else:
            raise ConfigurationError(f"Invalid scope: {scope}")
    
    def load_config(self, scope: str) -> MCPConfig:
        """Load configuration for specified scope."""
        config_path = self.get_config_path(scope)
        
        if not config_path.exists():
            return MCPConfig(mcpServers={})
        
        try:
            with open(config_path, 'r') as f:
                data = json.load(f)
            
            # Extract just the mcpServers section
            if "mcpServers" in data:
                return MCPConfig(mcpServers=data["mcpServers"])
            else:
                # If no mcpServers key, treat the whole file as the config
                # (for backwards compatibility with simple configs)
                return MCPConfig(**data)
        except (json.JSONDecodeError, Exception) as e:
            raise ConfigurationError(f"Invalid configuration in {config_path}: {e}")
    
    def save_config(self, scope: str, config: MCPConfig) -> None:
        """Save configuration for specified scope."""
        config_path = self.get_config_path(scope)
        
        # Ensure parent directory exists
        config_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Load existing config to preserve other settings
        existing_data = {}
        if config_path.exists():
            try:
                with open(config_path, 'r') as f:
                    existing_data = json.load(f)
            except:
                pass
        
        # Update mcpServers while preserving other settings
        if scope == "user" and existing_data:
            # For user scope (~/.claude.json), preserve all other settings
            existing_data["mcpServers"] = config.dict()["mcpServers"]
            data = existing_data
        elif "mcpServers" in existing_data:
            # If file already has mcpServers key, update it
            existing_data["mcpServers"] = config.dict()["mcpServers"]
            data = existing_data
        else:
            # For new files or simple configs, just save the MCP config
            data = config.dict()
        
        # Save with proper formatting
        with open(config_path, 'w') as f:
            json.dump(data, f, indent=2)
    
    def list_servers_by_scope(self) -> Dict[str, Dict[str, MCPServerConfig]]:
        """List all servers organized by scope."""
        result = {}
        
        for scope in ["user", "project", "local"]:
            try:
                config = self.load_config(scope)
                result[scope] = config.mcpServers
            except ConfigurationError:
                result[scope] = {}
        
        return result
    
    def get_server(self, name: str, scope: Optional[str] = None) -> Tuple[str, MCPServerConfig]:
        """Get server configuration, optionally from specific scope."""
        if scope:
            config = self.load_config(scope)
            if name in config.mcpServers:
                return scope, config.mcpServers[name]
            raise ServerNotFoundError(f"Server '{name}' not found in {scope} scope")
        
        # Check all scopes in precedence order
        for check_scope in ["local", "project", "user"]:
            try:
                config = self.load_config(check_scope)
                if name in config.mcpServers:
                    return check_scope, config.mcpServers[name]
            except ConfigurationError:
                continue
        
        raise ServerNotFoundError(f"Server '{name}' not found in any scope")
    
    def server_exists(self, name: str, scope: str) -> bool:
        """Check if server exists in specified scope."""
        try:
            config = self.load_config(scope)
            return name in config.mcpServers
        except ConfigurationError:
            return False
    
    def get_all_server_names(self) -> set:
        """Get all unique server names across all scopes."""
        all_names = set()
        servers_by_scope = self.list_servers_by_scope()
        
        for scope_servers in servers_by_scope.values():
            all_names.update(scope_servers.keys())
        
        return all_names
    
    def get_active_scope_for_server(self, name: str) -> Optional[str]:
        """Get the scope that takes precedence for a server."""
        for scope in ["local", "project", "user"]:
            if self.server_exists(name, scope):
                return scope
        return None