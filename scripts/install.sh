#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd -P)"
SOURCE_FILE="$SCRIPT_DIR/Fortobuilder.py"

INSTALL_DIR="$HOME/.Fortobuilder"
BIN_DIR="$INSTALL_DIR/bin"
SHIM_PATH="$BIN_DIR/forge"

BASHRC_FILE="$HOME/.bashrc"
COMMENT_LINE='# Fortobuilder PATH shim'
PATH_LINE='export PATH="$HOME/.Fortobuilder/bin:$PATH"'

check_requirements() {
    if [ ! -f "$SOURCE_FILE" ]; then
        echo "[Fortobuilder] Error: Fortobuilder.py not found in $SCRIPT_DIR"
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

add_to_bashrc() {
    if [ ! -f "$BASHRC_FILE" ]; then
        touch "$BASHRC_FILE"
    fi

    if grep -Fq "$PATH_LINE" "$BASHRC_FILE"; then
        echo "[Fortobuilder] PATH entry already exists in $BASHRC_FILE"
    else
        printf '\n%s\n%s\n' "$COMMENT_LINE" "$PATH_LINE" >> "$BASHRC_FILE"
        echo "[Fortobuilder] Added PATH entry to $BASHRC_FILE"
    fi
}

main() {
    check_requirements
    install_shim
    add_to_bashrc

    echo ""
    echo "[Fortobuilder] Installation complete."
    echo "Restart your terminal or run: source ~/.bashrc"
}

main