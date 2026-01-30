# Contributing to Claude-Modes

**We want YOUR modes.**

Claude-Modes ships with 3 starter modes. The magic happens when the community builds more.

## Why Contribute?

- Your mode helps thousands of Claude Code users
- Attribution in the modes directory
- Shape the future of purposeful AI tooling
- Learn from and improve upon community patterns

## Quick Start

1. Fork the repository
2. Create your mode: `modes create your-mode-name`
3. Test locally: `modes activate your-mode-name`
4. Submit a PR

## Creating a Mode

### 1. Start from Template

```bash
modes create devops
```

This creates `~/.claude/modes/definitions/devops-mode.yaml`.

### 2. Define Your Mode

```yaml
name: devops
description: DevOps and infrastructure operations. Use when deploying, automating, or managing infrastructure.
version: 1.0.0

triggers:
  commands:
    - /mode devops
  patterns:
    - "deploy"
    - "infrastructure"
    - "kubernetes"
    - "CI/CD"
    - "docker"

skills:
  always:
    - infrastructure-as-code
    - deployment-automation
  optional:
    - kubernetes-patterns
    - monitoring-setup

token_budget: ~4000
foundation: true

prompt_injection: |
  [MODE: DEVOPS]

  Infrastructure and deployment protocols active.

  Key principles:
  - Infrastructure as Code first
  - Immutable deployments
  - Observability built-in
  - Security by default

  MANDATORY AskUserQuestion when:
  - Deploying to production
  - Modifying infrastructure state
  - Changing security configurations
  - Rolling back deployments

context:
  - Infrastructure provisioning
  - CI/CD pipeline configuration
  - Container orchestration
  - Deployment automation
  - Monitoring and alerting
```

### 3. Test Your Mode

```bash
# Activate
modes activate devops

# Verify
modes status

# Use in a Claude Code session
# Observe skill loading and prompt injection
```

### 4. Submit PR

Include:
- Your mode YAML file
- Any required skill files (if new skills are needed)
- Brief description of use cases

## Mode Guidelines

### Naming

- Use lowercase with hyphens: `devops-mode.yaml`
- Mode name inside file should match: `name: devops`
- Be specific: `kubernetes` not `k8s-stuff`

### Description

Format: `{What it does}. Use when {context}.`

Good:
- "DevOps and infrastructure operations. Use when deploying or managing infrastructure."
- "Data analysis and visualization. Use when working with datasets or creating charts."

Bad:
- "A mode for DevOps" (missing context)
- "Use this for data stuff" (vague)

### Skills

- `always`: Skills that ALWAYS load with this mode (keep minimal)
- `optional`: Skills that CAN be loaded on demand

Rule of thumb: `always` should have 2-4 skills max.

### Token Budget

Estimate total tokens for `always` skills:
- Small skill (~200 lines): ~800 tokens
- Medium skill (~400 lines): ~1600 tokens
- Large skill (~600+ lines): ~2500 tokens

Keep mode token budget under ~6000 to leave room for conversation.

### Prompt Injection

This is injected at mode activation. Include:
- Mode-specific protocols
- Key principles
- AskUserQuestion triggers
- Relevant frameworks

### Triggers

Define patterns that suggest this mode should be active:
- Commands: `/mode your-mode`
- Keywords: Domain-specific terms

## Mode Ideas We'd Love

| Mode | Domain | Key Skills |
|------|--------|------------|
| `devops` | CI/CD, infrastructure | deployment-automation, infrastructure-as-code |
| `data` | Data analysis | pandas-patterns, sql-optimization, visualization |
| `design` | UI/UX | figma-integration, design-systems, accessibility |
| `legal` | Contracts, compliance | contract-analysis, compliance-checking |
| `finance` | Financial modeling | financial-modeling, reporting, forecasting |
| `mobile` | Mobile development | react-native, flutter, mobile-testing |
| `ml` | Machine learning | model-training, feature-engineering, mlops |
| `docs` | Documentation | technical-writing, api-docs, tutorials |

**Your creativity, our infrastructure. Let's build this together.**

## Code Style

### YAML

- 2-space indentation
- Quote strings with special characters
- Use `|` for multi-line strings

### Bash

- Use `shellcheck`
- Quote all variables
- Use `set -euo pipefail`

### Python

- Follow PEP 8
- Type hints where practical
- Docstrings for public functions

## Testing

Before submitting:

```bash
# Validate YAML syntax
python3 -c "import yaml; yaml.safe_load(open('modes/definitions/your-mode.yaml'))"

# Test mode activation
modes activate your-mode
modes status
modes deactivate

# Run skill analyzer on your skills
modes analyze
```

## Pull Request Process

1. **Fork** the repository
2. **Create branch**: `git checkout -b add-devops-mode`
3. **Add your mode** (and any new skills)
4. **Test locally**
5. **Submit PR** with:
   - Description of the mode
   - Use cases
   - Skills included
6. **Review**: Maintainers will review within 48 hours
7. **Merge**: Once approved, your mode joins the collection

## Questions?

Open an issue with the `question` label, or start a discussion.

---

**The future of Claude Code is purposeful skill loading. Help us build it.**
