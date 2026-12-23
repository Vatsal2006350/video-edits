#!/bin/zsh
# run_m4.sh <plate> .. : one plate per process, so memory is handed back after each one
for n in "$@"; do ./py4.sh matte4.py $n 2>&1 | grep -v "Loading weights"; done; echo ALLDONE
