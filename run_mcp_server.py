#!/usr/bin/env python
"""
MCP Server launcher script

Run this to start the FastMCP server
"""

import os
import sys
from pathlib import Path

# Add AutomationWorkFlow to path
sys.path.insert(0, str(Path(__file__).parent / "AutomationWorkFlow"))

from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def main():
    """Launch the MCP server"""
    from AutomationWorkFlow import main as mcp_main
    mcp_main()


if __name__ == "__main__":
    main()
