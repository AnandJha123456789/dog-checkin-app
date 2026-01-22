#!/bin/bash
# Dynamically get the directory of the script
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Activate venv and run
source "$DIR/.venv/bin/activate"
python3 "$DIR/scanner.py"