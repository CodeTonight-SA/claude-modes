#!/usr/bin/env bash
#
# Embeddings System Initialization
# Bootstrap script for CIPS semantic embeddings
#
# Usage: ./scripts/embeddings-init.sh
#
# This script:
# 1. Checks Python dependencies (apsw, sqlite-vec, sqlite-lembed)
# 2. Downloads embedding model if not present
# 3. Initialises database schema
# 4. Indexes skills, modes, and commands
#

set -euo pipefail

CLAUDE_DIR="${CLAUDE_DIR:-$HOME/.claude}"
MODELS_DIR="$CLAUDE_DIR/models"
MODEL_NAME="nomic-embed-text-v1.5.Q8_0.gguf"
MODEL_PATH="$MODELS_DIR/$MODEL_NAME"
MODEL_URL="https://huggingface.co/nomic-ai/nomic-embed-text-v1.5-GGUF/resolve/main/$MODEL_NAME"

echo "=== CIPS Embeddings Initialisation ==="
echo ""

# Check Python availability
if ! command -v python3 &>/dev/null; then
    echo "ERROR: Python 3 not found"
    exit 1
fi

# Check required packages
echo "Checking Python dependencies..."
MISSING_DEPS=()

python3 -c "import apsw" 2>/dev/null || MISSING_DEPS+=("apsw")
python3 -c "import sqlite_vec" 2>/dev/null || MISSING_DEPS+=("sqlite-vec")
python3 -c "import sqlite_lembed" 2>/dev/null || MISSING_DEPS+=("sqlite-lembed")

if [[ ${#MISSING_DEPS[@]} -gt 0 ]]; then
    echo "Missing dependencies: ${MISSING_DEPS[*]}"
    echo ""
    echo "Install with:"
    echo "  pip install ${MISSING_DEPS[*]}"
    echo ""
    echo "Or create venv and install:"
    echo "  python3 -m venv ~/.claude/venv"
    echo "  source ~/.claude/venv/bin/activate"
    echo "  pip install apsw sqlite-vec sqlite-lembed"
    exit 1
fi

echo "  All Python dependencies available"

# Download model if needed
echo ""
echo "Checking embedding model..."

mkdir -p "$MODELS_DIR"

if [[ ! -f "$MODEL_PATH" ]]; then
    echo "  Downloading $MODEL_NAME (~550MB)..."
    if command -v curl &>/dev/null; then
        curl -L -o "$MODEL_PATH" "$MODEL_URL"
    elif command -v wget &>/dev/null; then
        wget -O "$MODEL_PATH" "$MODEL_URL"
    else
        echo "ERROR: Neither curl nor wget available"
        exit 1
    fi
    echo "  Model downloaded"
else
    echo "  Model already present"
fi

# Initialize schema
echo ""
echo "Initialising database schema..."
python3 "$CLAUDE_DIR/lib/embeddings.py" init
echo "  Schema initialised"

# Index skills, modes, commands
echo ""
echo "Indexing skills, modes, and commands..."
python3 "$CLAUDE_DIR/lib/skill-indexer.py" index
echo "  Indexing complete"

# Show stats
echo ""
echo "=== Embeddings System Ready ==="
python3 "$CLAUDE_DIR/lib/embeddings.py" stats
