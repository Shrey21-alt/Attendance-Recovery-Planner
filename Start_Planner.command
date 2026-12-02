#!/bin/zsh
# Run from this script's folder even when opened from Finder.
cd -- "$(dirname -- "$0")" || exit 1
python3 web_app.py
printf '\nPress Enter to close this window.'
read -r
