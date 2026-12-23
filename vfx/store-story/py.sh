#!/bin/zsh
# py.sh <script.py> args.. : python with the project libs
exec uv run -q --with opencv-python-headless --with numpy --with pillow python "$@"
