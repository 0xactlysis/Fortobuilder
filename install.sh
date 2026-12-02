#!/usr/bin/env bash
#DOnt remove any of my comment

FORTO_DIR="$HOME/.Fortobuilder"
LIBS_DIR="$FORTO_DIR/libs"
REGISTRY_FILE="$FORTO_DIR/registry.json"
MISSING_FILE="$FORTO_DIR/missing.json"
MIDDLEWARE_FILE="$FORTO_DIR/middleware.sh"
PYTHON_FILE="$FORTO_DIR/Fortobuilder.py"
BASHRC_FILE="$HOME/.bashrc"
SOURCE_LINE="source \"$HOME/.Fortobuilder/middleware.sh\""

# 1. Create ~/.Fortobuilder and ~/.Fortobuilder/libs if they do not exist
mkdir -p "$FORTO_DIR" "$LIBS_DIR"

# 2. Create registry.json with empty JSON object if it does not already exist
if [ ! -f "$REGISTRY_FILE" ]; then
    echo "{}" > "$REGISTRY_FILE"
    echo "Created $REGISTRY_FILE"
else
    echo "Registry file already exists at $REGISTRY_FILE"
fi

if [ ! -f "$MISSING_FILE" ]; then
    echo "{}" > "$MISSING_FILE"
    echo "Created $MISSING_FILE"
else
    echo "Missing file already exists at $MISSING_FILE"
fi

# 3. Check that middleware.sh is in the current folder, then copy it
if [ ! -f "./middleware.sh" ]; then
    echo "Error: middleware.sh not found in the current directory."
    exit 1
fi

cp "./middleware.sh" "$MIDDLEWARE_FILE"
echo "Copied middleware.sh to $MIDDLEWARE_FILE"

if [ ! -f "./Fortobuilder.py" ]; then
    echo "Error: Fortobuilder.py not found in the current directory."
    exit 1
fi

cp "./Fortobuilder.py" "$PYTHON_FILE"
echo "Copied Fortobuilder.py to $PYTHON_FILE"

# 4. Add the source line to ~/.bashrc if it is not already there
if ! grep -F -x "$SOURCE_LINE" "$BASHRC_FILE" >/dev/null 2>&1; then
    echo "" >> "$BASHRC_FILE"
    echo "# Load Fortobuilder middleware" >> "$BASHRC_FILE"
    echo "$SOURCE_LINE" >> "$BASHRC_FILE"
    echo "Added source line to $BASHRC_FILE"
else
    echo "Source line already present in $BASHRC_FILE"
fi