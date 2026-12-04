#!/usr/bin/env bash
set -euo pipefail

# Assumes install.sh lives in scripts/ and Fortobuilder.py lives in the parent folder.
# If install.sh is in the same folder as Fortobuilder.py, remove "/.." below.
PROJECT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
SOURCE_FILE="$PROJECT_DIR/Fortobuilder.py"

INSTALL_DIR="$HOME/.Fortobuilder"
BIN_DIR="$INSTALL_DIR/bin"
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

check_requirements() {
    if [ ! -f "$SOURCE_FILE" ]; then
        echo "[Fortobuilder] Error: Fortobuilder.py not found in $PROJECT_DIR"
        exit 1
    fi

    if ! command -v python3 >/dev/null 2>&1; then
        echo "[Fortobuilder] Error: python3 is required but not installed."
        exit 1
    fi

    if ! command -v git >/dev/null 2>&1; then
        echo "[Fortobuilder] Error: git is required but not installed."
        exit 1
    fi

    if ! command -v forge >/dev/null 2>&1; then
        echo "[Fortobuilder] Warning: forge was not found in PATH. Make sure Foundry is installed."
    fi
}

install_shim() {
    mkdir -p "$BIN_DIR"
    cp "$SOURCE_FILE" "$SHIM_PATH"
    chmod +x "$SHIM_PATH"
    echo "[Fortobuilder] Installed shim to $SHIM_PATH"
}

add_to_rc() {
    local rc_file="$1"

    if [ ! -f "$rc_file" ]; then
        touch "$rc_file"
    fi

    if grep -Fq "$PATH_LINE" "$rc_file"; then
        echo "[Fortobuilder] PATH entry already exists in $rc_file"
    else
        printf '\n%s\n%s\n' "$COMMENT_LINE" "$PATH_LINE" >> "$rc_file"
        echo "[Fortobuilder] Added PATH entry to $rc_file"
    fi
}

main() {
    local rc_file
    rc_file="$(detect_rc_file)"

    check_requirements
    install_shim
    add_to_rc "$rc_file"

    echo ""
    echo "[Fortobuilder] Installation complete."
    echo "Restart your terminal or run: source $rc_file"
}

main