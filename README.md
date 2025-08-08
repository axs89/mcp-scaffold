# MCP Scaffold

A command-line utility for managing Model Context Protocol (MCP) server configurations across different scopes in Claude Code, with enhanced functionality for copying, moving, and backing up configurations.

## Installation

```bash
# Install from PyPI (future)
pip install mcp-scaffold

# Install from source
git clone <repository>
cd mcp-scaffold
pip install -e .
```

## Overview

MCP Scaffold addresses the limitations of Claude Code's built-in MCP management by providing:

- **Scope Visibility**: Clear view of which scope each MCP server is configured in
- **Safe Operations**: Automatic backup of configuration files before modifications
- **Flexible Management**: Copy or move servers between scopes
- **Team Collaboration**: Easy sharing and synchronization of MCP configurations
- **Project Migration**: Streamlined setup for new projects and team members

## Problem Statement

Claude Code's current MCP management has several limitations:

1. `claude mcp list` doesn't show which scope servers are configured in
2. No built-in way to copy servers between scopes (only move via manual reconfiguration)
3. No backup mechanism when modifying configuration files
4. Difficult to organize and migrate MCP servers across projects
5. Limited visibility into the hierarchical configuration system

## Features

### Core Functionality

- **List servers with scope information** - Enhanced listing that shows exactly which scope each server is in
- **Copy servers between scopes** - Duplicate server configurations across local, project, and user scopes
- **Move servers between scopes** - Transfer servers while removing from source scope
- **Automatic backups** - Create timestamped backups before any configuration changes
- **Scope-aware operations** - Understand and respect Claude Code's scope hierarchy
- **Import/Export configurations** - Share and backup server configurations

### Advanced Features

- **Bulk operations** - Copy/move multiple servers at once
- **Template management** - Save and apply common server configurations
- **Project initialization** - Set up new projects with standard MCP servers
- **Team synchronization** - Sync project-scoped servers across team members
- **Configuration diffing** - Compare configurations across scopes

## Configuration File Locations

MCP Scaffold works with Claude Code's three configuration scopes:

1. **User Scope**: `~/.claude.json` - Available across all projects
2. **Project Scope**: `.mcp.json` - Shared with team via version control
3. **Local Scope**: `.claude.json` (in current directory) - Project-specific user settings

### Scope Precedence

When the same server exists in multiple scopes:
- **Local** overrides Project and User
- **Project** overrides User
- **User** is the fallback

## Command Reference

### Basic Commands

```bash
# List all servers with scope information
mcp-scaffold list

# List servers organized by scope
mcp-scaffold list --by-scope

# List servers in a specific scope
mcp-scaffold list --scope user|project|local
```

### Server Management

```bash
# Copy server to another scope
mcp-scaffold copy <server-name> --from <source-scope> --to <target-scope>

# Move server to another scope
mcp-scaffold move <server-name> --from <source-scope> --to <target-scope>

# Copy all servers from one scope to another
mcp-scaffold copy-all --from <source-scope> --to <target-scope>

# Remove server from specific scope
mcp-scaffold remove <server-name> --scope <scope>
```

### Backup Operations

```bash
# Create manual backup of all configurations
mcp-scaffold backup create

# Restore from backup
mcp-scaffold backup restore --backup <backup-timestamp>

# List available backups
mcp-scaffold backup list

# Clean old backups (keep last N)
mcp-scaffold backup clean --keep 10
```

### Import/Export

```bash
# Export servers from a scope
mcp-scaffold export --scope <scope> --output <file.json>

# Import servers to a scope
mcp-scaffold import --scope <scope> --input <file.json> [--merge]

# Export all configurations
mcp-scaffold export-all --output <directory>
```

## Backup Strategy

All configuration modifications automatically create timestamped backups:

```
~/.mcp-scaffold/backups/
├── user/
│   └── .claude.json.2025-08-07_14-30-15.bak
├── project/
│   └── .mcp.json.2025-08-07_14-25-10.bak
└── local/
    └── .claude.json.2025-08-07_14-30-15.bak
```

**Automatic backups are created for:**
- `copy` - Before modifying target scope
- `move` - Before modifying target scope
- `copy-all` - Before modifying target scope
- `remove` - Before removing from scope
- `import` - Before importing to scope

## Example Usage Scenarios

### Scenario 1: Setting up a new project

```bash
# Copy essential servers from user scope to project scope
mcp-scaffold copy postgres --from user --to project
mcp-scaffold copy github --from user --to project

# Or copy all at once
mcp-scaffold copy-all --from user --to project
```

### Scenario 2: Team collaboration

```bash
# Export project servers for team sharing
mcp-scaffold export --scope project --output team-servers.json

# Team member imports the servers
mcp-scaffold import --scope project --input team-servers.json --merge
```

### Scenario 3: Personal tool organization

```bash
# Move personal development tools to user scope
mcp-scaffold move sequential-thinking --from local --to user
mcp-scaffold move puppeteer --from local --to user

# List to verify organization
mcp-scaffold list --by-scope
```

### Scenario 4: Safe experimentation

```bash
# Backup before making changes
mcp-scaffold backup create

# Copy production server for testing
mcp-scaffold copy postgres-prod --from project --to local
# Modify local copy for testing...

# Restore if needed
mcp-scaffold backup restore --backup 2025-08-07_14-30-15
```

## Error Handling

- **Backup failures** - Operations abort if backup creation fails
- **Configuration validation** - Validates JSON structure before saving
- **Scope conflicts** - Clear error messages for server name conflicts
- **File permissions** - Handles read-only or permission-denied scenarios gracefully
- **Partial operations** - Rollback support via backup restoration

## Success Criteria

1. **Ease of use** - Common operations take 1-2 commands
2. **Safety** - No data loss due to automatic backups
3. **Clarity** - Always clear which scope each server is in
4. **Team workflow** - Seamless collaboration on shared projects
5. **Reliability** - Robust error handling and recovery

## Contributing

See [docs/architecture.md](docs/architecture.md) for technical implementation details.

## License

MIT License - see LICENSE file for details.