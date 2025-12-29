#!/usr/bin/env python
"""Simple server runner that keeps the server alive."""
import sys
import uvicorn

if __name__ == "__main__":
    try:
        uvicorn.run(
            "backend.main:app",
            host="127.0.0.1",
            port=8000,
            log_level="info",
            reload=False,
        )
    except KeyboardInterrupt:
        print("\nShutting down...")
        sys.exit(0)
