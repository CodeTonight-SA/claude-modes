#!/usr/bin/env bash
# Mode Loader Library
# Activate, deactivate, and manage modes

set -euo pipefail

CLAUDE_DIR="${CLAUDE_DIR:-$HOME/.claude}"
MODES_DIR="$CLAUDE_DIR/modes"
DEFINITIONS_DIR="$MODES_DIR/definitions"
ACTIVE_MODE_FILE="$CLAUDE_DIR/.active-mode"

# List all available modes
list_modes() {
    echo "Available Modes:"
    echo "────────────────"

    if [[ ! -d "$DEFINITIONS_DIR" ]]; then
        echo "  No modes directory found at $DEFINITIONS_DIR"
        echo "  Run: modes sync"
        return 1
    fi

    local found=0
    for yaml_file in "$DEFINITIONS_DIR"/*.yaml; do
        if [[ -f "$yaml_file" ]]; then
            found=1
            local name desc

            name=$(basename "$yaml_file" .yaml | sed 's/-mode$//')

            # Extract description (works without yq)
            desc=$(grep -m1 '^description:' "$yaml_file" 2>/dev/null | sed 's/^description: *//' | tr -d '"' | cut -c1-60 || echo "No description")

            # Check if active
            local active=""
            if [[ -f "$ACTIVE_MODE_FILE" ]] && [[ "$(cat "$ACTIVE_MODE_FILE")" == "$name" ]]; then
                active=" [ACTIVE]"
            fi

            printf "  %-12s %s%s\n" "$name" "$desc" "$active"
        fi
    done

    if [[ $found -eq 0 ]]; then
        echo "  No modes found"
    fi

    echo ""
    echo "Usage: modes activate <name> | modes status | modes deactivate"
}

# Get current active mode
get_active_mode() {
    if [[ -f "$ACTIVE_MODE_FILE" ]]; then
        cat "$ACTIVE_MODE_FILE"
    else
        echo ""
    fi
}

# Semantic mode matching fallback
semantic_match_mode() {
    local query="$1"
    # Try semantic match using skill-indexer (via exec to handle hyphenated filename)
    python3 -c "
import sys
from pathlib import Path
import importlib.util

lib_path = Path('$CLAUDE_DIR') / 'lib' / 'skill-indexer.py'
if not lib_path.exists():
    sys.exit(0)

spec = importlib.util.spec_from_file_location('skill_indexer', lib_path)
module = importlib.util.module_from_spec(spec)
try:
    spec.loader.exec_module(module)
    indexer = module.SkillIndexer()
    results = indexer.search('$query', concept_type='concept_mode', limit=1)
    if results and results[0].get('rrf_score', 0) > 0.005:
        meta = results[0].get('metadata', {})
        print(meta.get('name', ''))
    indexer.close()
except Exception:
    pass
" 2>/dev/null
}

# Activate a mode
activate_mode() {
    local mode_name="$1"
    local yaml_file="$DEFINITIONS_DIR/${mode_name}-mode.yaml"

    # Also try without -mode suffix
    if [[ -f "$yaml_file" ]]; then
        : # Found with -mode suffix
    elif [[ -f "$DEFINITIONS_DIR/${mode_name}.yaml" ]]; then
        yaml_file="$DEFINITIONS_DIR/${mode_name}.yaml"
    else
        # Try semantic matching before giving up
        local semantic_match
        semantic_match=$(semantic_match_mode "$mode_name")

        if [[ -n "$semantic_match" ]] && [[ -f "$DEFINITIONS_DIR/${semantic_match}-mode.yaml" ]]; then
            echo "[SEMANTIC MATCH: '$mode_name' -> '$semantic_match']"
            mode_name="$semantic_match"
            yaml_file="$DEFINITIONS_DIR/${mode_name}-mode.yaml"
        else
            echo "ERROR: Mode '$mode_name' not found"
            echo ""
            echo "Available modes:"
            find "$DEFINITIONS_DIR" -name '*.yaml' -print0 2>/dev/null | \
                xargs -0 -I{} basename {} .yaml | \
                sed 's/-mode$//' | \
                sort | \
                sed 's/^/  /'
            return 1
        fi
    fi

    # Write active mode
    echo "$mode_name" > "$ACTIVE_MODE_FILE"

    # Output mode info
    echo "[MODE ACTIVATED: $mode_name]"
    echo ""

    # Show skills (works without yq)
    local always_skills optional_skills token_budget

    # Parse YAML manually for portability
    always_skills=$(awk '/^  always:/,/^  [a-z]/' "$yaml_file" | grep -E '^\s+-' | sed 's/.*- //' | tr '\n' ', ' | sed 's/, $//')
    optional_skills=$(awk '/^  optional:/,/^[a-z]/' "$yaml_file" | grep -E '^\s+-' | sed 's/.*- //' | tr '\n' ', ' | sed 's/, $//')
    token_budget=$(grep 'token_budget:' "$yaml_file" | sed 's/token_budget: *//' | tr -d '"')

    echo "Always-loaded skills: ${always_skills:-none}"
    [[ -n "$optional_skills" ]] && echo "Optional skills: $optional_skills"
    echo "Token budget: ${token_budget:-unknown}"
    echo ""
    echo "Foundation skills remain active."

    # Output prompt injection if available
    local prompt_injection
    prompt_injection=$(awk '/^prompt_injection: \|/,/^[a-z]/' "$yaml_file" | tail -n +2 | head -n -1)

    if [[ -n "$prompt_injection" ]]; then
        echo ""
        echo "─────────────────────────────────────────"
        echo "$prompt_injection"
    fi
}

# Deactivate current mode
deactivate_mode() {
    if [[ -f "$ACTIVE_MODE_FILE" ]]; then
        local prev_mode
        prev_mode=$(cat "$ACTIVE_MODE_FILE")
        rm -f "$ACTIVE_MODE_FILE"
        echo "[MODE DEACTIVATED: $prev_mode]"
        echo ""
        echo "Foundation skills remain active."
    else
        echo "No active mode to deactivate."
    fi
}

# Show current mode status
mode_status() {
    local active_mode
    active_mode=$(get_active_mode)

    if [[ -z "$active_mode" ]]; then
        echo "No mode currently active."
        echo "Foundation skills are always available."
        echo ""
        echo "Activate a mode: modes activate <name>"
    else
        echo "Active Mode: $active_mode"
        echo ""

        local yaml_file="$DEFINITIONS_DIR/${active_mode}-mode.yaml"
        if [[ ! -f "$yaml_file" ]]; then
            yaml_file="$DEFINITIONS_DIR/${active_mode}.yaml"
        fi

        if [[ -f "$yaml_file" ]]; then
            local desc
            desc=$(grep -m1 '^description:' "$yaml_file" | sed 's/^description: *//' | tr -d '"')
            echo "Description: $desc"

            local always_skills
            always_skills=$(awk '/^  always:/,/^  [a-z]/' "$yaml_file" | grep -E '^\s+-' | sed 's/.*- //' | tr '\n' ', ' | sed 's/, $//')
            echo "Always-loaded: ${always_skills:-none}"

            local token_budget
            token_budget=$(grep 'token_budget:' "$yaml_file" | sed 's/token_budget: *//' | tr -d '"')
            echo "Token budget: ${token_budget:-unknown}"
        fi
    fi
}

# Main dispatcher
main() {
    local cmd="${1:-}"
    shift || true

    case "$cmd" in
        list)
            list_modes
            ;;
        status)
            mode_status
            ;;
        off|deactivate)
            deactivate_mode
            ;;
        get)
            get_active_mode
            ;;
        "")
            list_modes
            ;;
        *)
            # Assume it's a mode name to activate
            activate_mode "$cmd"
            ;;
    esac
}

# Run if executed directly
if [[ "${BASH_SOURCE[0]}" == "${0}" ]]; then
    main "$@"
fi
