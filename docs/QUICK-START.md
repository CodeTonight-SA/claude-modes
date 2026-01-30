# Quick Start

Get claude-modes running in 5 minutes.

## Installation

```bash
curl -sL https://raw.githubusercontent.com/CodeTonight-SA/claude-modes/main/install.sh | bash
```

Or manually:

```bash
git clone https://github.com/CodeTonight-SA/claude-modes.git
cd claude-modes
./install.sh
```

## Add to PATH

Add to your shell profile (`~/.zshrc` or `~/.bashrc`):

```bash
export PATH="$PATH:$HOME/.claude/cli"
```

Reload:

```bash
source ~/.zshrc  # or ~/.bashrc
```

## Basic Usage

### List available modes

```bash
modes list
```

Output:
```
Available Modes:
────────────────
  code         Software development with design principles and testing
  security     Security auditing, vulnerability detection, threat modeling
  research     Deep research, evidence synthesis, systematic analysis
```

### Activate a mode

```bash
modes activate code
```

Output:
```
[MODE ACTIVATED: code]

Always-loaded skills: design-principles, feature-complete
Optional skills: code-review, testing-patterns, pr-automation
Token budget: ~6000

Foundation skills remain active.
```

### Check current mode

```bash
modes status
```

### Deactivate mode

```bash
modes deactivate
```

## What Happens When You Activate a Mode?

1. **Foundation loads**: Core skills (asking-users) are always active
2. **Mode skills load**: Domain-specific skills for your task
3. **Prompt injection**: Mode-specific instructions guide behavior

## Next Steps

- [Create your own mode](CREATING-MODES.md)
- [Analyze your skills](../README.md#skill-analyzer)
- [Enable semantic analysis](EMBEDDINGS.md)
