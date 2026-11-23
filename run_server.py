#!/usr/bin/env python
"""Zero-install launcher: python run_server.py

Puts ./src on sys.path and starts the stdio MCP server, so the package can be
used straight from a zip without pip install.
"""

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "src"))

from ocs_kit_mcp.server import main  # noqa: E402

if __name__ == "__main__":
    main()
