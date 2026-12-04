#!/usr/bin/env bash
set -euo pipefail

BIN_DIR="$HOME/.Fortobuilder/bin"
SHIM_PATH="$BIN_DIR/forge"

BASHRC_FILE="$HOME/.bashrc"
COMMENT_LINE='# Fortobuilder PATH shim'
PATH_LINE='export PATH="$HOME/.Fortobuilder/bin:$PATH"'

remove_line_from_file() {
    local target_line="$1"
    local target_file="$2"

    if [ ! -f "$target_file" ]; then
        return
    fi

    if grep -Fq "$target_line" "$target_file"; then
        local temp_file
        temp_file="$(mktemp)"
        awk -v line="$target_line" '$0 != line' "$target_file" > "$temp_file"
        mv "$temp_file" "$target_file"
    fi
}

remove_shim() {
    if [ -f "$SHIM_PATH" ]; then
        rm -f "$SHIM_PATH"
        echo "[Fortobuilder] Removed $SHIM_PATH"
    fi

    if [ -d "$BIN_DIR" ]; then
        if [ -z "$(ls -A "$BIN_DIR")" ]; then
            rmdir "$BIN_DIR"
        fi
    fi
}

clean_bashrc() {
    if [ -f "$BASHRC_FILE" ]; then
        remove_line_from_file "$COMMENT_LINE" "$BASHRC_FILE"
        remove_line_from_file "$PATH_LINE" "$BASHRC_FILE"
        echo "[Fortobuilder] Cleaned $BASHRC_FILE"
    fi
}

main() {
    remove_shim
    clean_bashrc

    echo ""
    echo "[Fortobuilder] Uninstalled shim. Your cached libraries in ~/.Fortobuilder/libs were kept."
    echo "To delete all cached libraries as well, run: rm -rf ~/.Fortobuilder"
    echo "Restart your terminal or run: source ~/.bashrc"
}

main