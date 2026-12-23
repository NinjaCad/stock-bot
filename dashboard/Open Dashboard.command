#!/bin/bash
# Double-click to start the dashboard. Close this window to stop it.
cd "$(dirname "$0")" && exec python3 serve.py --open
