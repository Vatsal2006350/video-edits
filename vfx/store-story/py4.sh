#!/bin/zsh
# py4.sh <script.py> args.. : python with torch + the ViTMatte matting model + pymatting
exec uv run -q --with torch --with torchvision --with "transformers>=4.45" --with pymatting --with opencv-python-headless --with numpy --with pillow python "$@"
