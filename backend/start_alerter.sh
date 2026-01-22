#!/bin/bash
# Get the directory where this script is located
DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# Activate venv and run
source "$DIR/.venv/bin/activate"
python3 "$DIR/alerter.py"