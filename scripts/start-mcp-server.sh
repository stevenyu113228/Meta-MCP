#!/bin/bash
# Meta-MCP Server startup script for Claude Code
# This script starts the Meta-MCP server in stdio mode

set -e

# Get the absolute path of the project directory
PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Change to project directory
cd "$PROJECT_DIR"

# Check if uv is available
if command -v uv &> /dev/null; then
    # Use uv to run with proper dependencies
    exec uv run python -m src.mcp_server.server
else
    # Fallback to python3 with PYTHONPATH
    export PYTHONPATH="$PROJECT_DIR:$PYTHONPATH"
    exec python3 -m src.mcp_server.server
fi
