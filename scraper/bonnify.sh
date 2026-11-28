#!/bin/bash

echo ">>>>>>>>>>>>JOB>STARTED>>>>>>>>>>>>"

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

_now=$(date +"%Y%m%d-%H%M%S")
_logs_dir="$SCRIPT_DIR/logs"
_logs_file="$_logs_dir/bonnify-$_now.log"
    if ! test -e "$_logs_file"; then
        mkdir -p $_logs_dir && touch $_logs_file
    fi

    DJANGO_DIR="$SCRIPT_DIR/../"
    echo "Working directory: $DJANGO_DIR" >> "$_logs_file" 2>&1

    cd $DJANGO_DIR
    echo "Current directory: $(pwd)" >> "$_logs_file" 2>&1

    source $DJANGO_DIR/.venv/bin/activate
    python -u scraper/bonnify.py "$@" >> "$_logs_file" 2>&1

echo "<<<<<<<<<JOB<FINISHED<<<<<<<<<"


