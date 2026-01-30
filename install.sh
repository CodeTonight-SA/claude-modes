#!/usr/bin/env bash
# Claude-Modes Installer
# https://github.com/CodeTonight-SA/claude-modes

set -euo pipefail

REPO_URL="https://github.com/CodeTonight-SA/claude-modes"
CLAUDE_DIR="${HOME}/.claude"
TEMP_DIR=$(mktemp -d)

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

log_info() { echo -e "${BLUE}[INFO]${NC} $1"; }
log_success() { echo -e "${GREEN}[OK]${NC} $1"; }
log_warn() { echo -e "${YELLOW}[WARN]${NC} $1"; }
log_error() { echo -e "${RED}[ERROR]${NC} $1"; }

cleanup() {
    rm -rf "$TEMP_DIR"
}
trap cleanup EXIT

echo ""
echo "╔══════════════════════════════════════════════════════════════╗"
echo "║              Claude-Modes Installer                          ║"
echo "║    Purposeful skill loading for Claude Code                  ║"
echo "╚══════════════════════════════════════════════════════════════╝"
echo ""

# Check for required tools
check_requirements() {
    local missing=()

    if ! command -v git &> /dev/null; then
        missing+=("git")
    fi

    if ! command -v curl &> /dev/null && ! command -v wget &> /dev/null; then
        missing+=("curl or wget")
    fi

    if [[ ${#missing[@]} -gt 0 ]]; then
        log_error "Missing required tools: ${missing[*]}"
        exit 1
    fi
}

# Detect existing ~/.claude
detect_existing() {
    if [[ -d "$CLAUDE_DIR" ]]; then
        if [[ -f "$CLAUDE_DIR/CLAUDE.md" ]]; then
            log_info "Existing Claude Code configuration detected"
            return 0
        fi
    fi
    return 1
}

# Clone repository
clone_repo() {
    log_info "Downloading claude-modes..."
    git clone --depth 1 "$REPO_URL" "$TEMP_DIR/claude-modes" 2>/dev/null
    log_success "Downloaded"
}

# Fresh install
install_fresh() {
    log_info "Installing to $CLAUDE_DIR..."

    mkdir -p "$CLAUDE_DIR"

    # Copy core directories
    cp -r "$TEMP_DIR/claude-modes/modes" "$CLAUDE_DIR/"
    cp -r "$TEMP_DIR/claude-modes/skills" "$CLAUDE_DIR/"
    cp -r "$TEMP_DIR/claude-modes/lib" "$CLAUDE_DIR/"
    cp -r "$TEMP_DIR/claude-modes/templates" "$CLAUDE_DIR/"

    # Copy root CLAUDE.md
    cp "$TEMP_DIR/claude-modes/.claude/CLAUDE.md" "$CLAUDE_DIR/"

    # Install CLI
    install_cli

    log_success "Fresh install complete"
}

# Merge install (existing config)
install_merge() {
    log_info "Merging with existing configuration..."

    # Create modes directory if needed
    mkdir -p "$CLAUDE_DIR/modes/definitions"

    # Copy mode definitions (don't overwrite existing)
    for yaml_file in "$TEMP_DIR/claude-modes/modes/definitions"/*.yaml; do
        local filename
        filename=$(basename "$yaml_file")
        if [[ ! -f "$CLAUDE_DIR/modes/definitions/$filename" ]]; then
            cp "$yaml_file" "$CLAUDE_DIR/modes/definitions/"
            log_info "Added mode: $filename"
        else
            log_warn "Skipped existing: $filename"
        fi
    done

    # Copy foundation.md if not exists
    if [[ ! -f "$CLAUDE_DIR/modes/foundation.md" ]]; then
        cp "$TEMP_DIR/claude-modes/modes/foundation.md" "$CLAUDE_DIR/modes/"
        log_info "Added foundation.md"
    fi

    # Copy lib files (don't overwrite)
    mkdir -p "$CLAUDE_DIR/lib"
    for lib_file in "$TEMP_DIR/claude-modes/lib"/*; do
        local filename
        filename=$(basename "$lib_file")
        if [[ ! -f "$CLAUDE_DIR/lib/$filename" ]]; then
            cp "$lib_file" "$CLAUDE_DIR/lib/"
            log_info "Added lib: $filename"
        fi
    done

    # Copy templates (don't overwrite)
    mkdir -p "$CLAUDE_DIR/templates"
    for template_file in "$TEMP_DIR/claude-modes/templates"/*; do
        local filename
        filename=$(basename "$template_file")
        if [[ ! -f "$CLAUDE_DIR/templates/$filename" ]]; then
            cp "$template_file" "$CLAUDE_DIR/templates/"
            log_info "Added template: $filename"
        fi
    done

    # Copy foundation skills
    mkdir -p "$CLAUDE_DIR/skills/foundation/asking-users"
    if [[ ! -f "$CLAUDE_DIR/skills/foundation/asking-users/SKILL.md" ]]; then
        cp -r "$TEMP_DIR/claude-modes/skills/foundation/asking-users" "$CLAUDE_DIR/skills/foundation/"
        log_info "Added foundation skill: asking-users"
    fi

    # Install CLI
    install_cli

    log_success "Merge complete"
}

# Install CLI
install_cli() {
    local cli_dir="$CLAUDE_DIR/cli"
    mkdir -p "$cli_dir"

    cp "$TEMP_DIR/claude-modes/cli/modes" "$cli_dir/"
    chmod +x "$cli_dir/modes"

    # Add to PATH hint
    if [[ ":$PATH:" != *":$cli_dir:"* ]]; then
        log_warn "Add to your shell profile: export PATH=\"\$PATH:$cli_dir\""
    fi
}

# Add CLAUDE.md files to directories
add_claude_md_files() {
    # Root .claude
    if [[ ! -f "$CLAUDE_DIR/.claude/CLAUDE.md" ]]; then
        mkdir -p "$CLAUDE_DIR/.claude"
        cp "$TEMP_DIR/claude-modes/.claude/CLAUDE.md" "$CLAUDE_DIR/.claude/" 2>/dev/null || true
    fi

    # Copy all CLAUDE.md files from source
    for claude_file in $(find "$TEMP_DIR/claude-modes" -name "CLAUDE.md" -type f); do
        local rel_path="${claude_file#$TEMP_DIR/claude-modes/}"
        local target_dir="$CLAUDE_DIR/$(dirname "$rel_path")"
        mkdir -p "$target_dir"
        if [[ ! -f "$CLAUDE_DIR/$rel_path" ]]; then
            cp "$claude_file" "$target_dir/"
        fi
    done
}

# Main
main() {
    check_requirements
    clone_repo

    if detect_existing; then
        echo ""
        echo "Existing Claude Code configuration found."
        echo ""
        echo "Options:"
        echo "  1) Merge - Add modes to existing config (safe, preserves your files)"
        echo "  2) Fresh - Replace with clean install (backs up existing)"
        echo "  3) Cancel"
        echo ""
        read -p "Choose [1/2/3]: " choice

        case "$choice" in
            1)
                install_merge
                ;;
            2)
                # Backup existing
                local backup_dir="${CLAUDE_DIR}.backup.$(date +%Y%m%d%H%M%S)"
                log_info "Backing up to $backup_dir"
                mv "$CLAUDE_DIR" "$backup_dir"
                install_fresh
                ;;
            3)
                log_info "Cancelled"
                exit 0
                ;;
            *)
                log_error "Invalid choice"
                exit 1
                ;;
        esac
    else
        install_fresh
    fi

    add_claude_md_files

    echo ""
    echo "════════════════════════════════════════════════════════════════"
    echo ""
    log_success "Claude-Modes installed successfully!"
    echo ""
    echo "  Next steps:"
    echo "    1. Add to PATH: export PATH=\"\$PATH:$CLAUDE_DIR/cli\""
    echo "    2. List modes:  modes list"
    echo "    3. Activate:    modes activate code"
    echo ""
    echo "  Documentation: https://github.com/CodeTonight-SA/claude-modes"
    echo ""
    echo "════════════════════════════════════════════════════════════════"
}

main "$@"
