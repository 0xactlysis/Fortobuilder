#!/usr/bin/env bash
set -euo pipefail

BIN_DIR="$HOME/.Fortobuilder/bin"
SHIM_PATH="$BIN_DIR/forge"

COMMENT_LINE='# Fortobuilder PATH shim'
PATH_LINE='export PATH="$HOME/.Fortobuilder/bin:$PATH"'

detect_rc_file() {
    local shell_name=""
    if [ -n "${SHELL:-}" ]; then
        shell_name="$(basename "$SHELL")"
    fi

    if [ "$shell_name" = "zsh" ]; then
        echo "$HOME/.zshrc"
    elif [ "$shell_name" = "bash" ]; then
        echo "$HOME/.bashrc"
    elif [ -f "$HOME/.zshrc" ]; then
        echo "$HOME/.zshrc"
    else
        echo "$HOME/.bashrc"
    fi
}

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

clean_rc_files() {
    local rc_file
    for rc_file in "$HOME/.bashrc" "$HOME/.zshrc"; do
        if [ -f "$rc_file" ]; then
            if grep -Fq "$PATH_LINE" "$rc_file" || grep -Fq "$COMMENT_LINE" "$rc_file"; then
                remove_line_from_file "$COMMENT_LINE" "$rc_file"
                remove_line_from_file "$PATH_LINE" "$rc_file"
                echo "[Fortobuilder] Cleaned $rc_file"
            fi
        fi
    done
}

main() {
    local rc_file
    rc_file="$(detect_rc_file)"

    remove_shim
    clean_rc_files

    echo ""
    echo "[Fortobuilder] Uninstalled shim. Your cached libraries in ~/.Fortobuilder/libs were kept."
    echo "To delete all cached libraries as well, run: rm -rf ~/.Fortobuilder"
    echo "Restart your terminal or run: source $rc_file"
}

main