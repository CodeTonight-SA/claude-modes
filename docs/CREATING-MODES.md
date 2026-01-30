# Creating Modes

This guide explains how to create custom modes for your workflow.

## Quick Start

```bash
modes create my-mode
```

This creates `~/.claude/modes/definitions/my-mode.yaml` from the template.

## Mode Structure

```yaml
name: my-mode
description: One-line description. Use when context.
version: 1.0.0

triggers:
  commands:
    - /mode my-mode
  patterns:
    - "keyword1"
    - "keyword2"

skills:
  always:
    - skill-a
    - skill-b
  optional:
    - skill-c

token_budget: ~3500
foundation: true

prompt_injection: |
  [MODE: MY-MODE]

  Context-specific instructions...

context:
  - Use case 1
  - Use case 2
```

## Field Reference

### name

Mode identifier. Lowercase with hyphens.

```yaml
name: devops  # Good
name: DevOps  # Bad - use lowercase
```

### description

Format: `{What it does}. Use when {context}.`

```yaml
# Good
description: DevOps and infrastructure operations. Use when deploying or managing infrastructure.

# Bad
description: A mode for DevOps stuff.
```

### triggers

When this mode should be suggested:

```yaml
triggers:
  commands:
    - /mode devops       # Explicit activation
  patterns:
    - "deploy"           # Keyword triggers
    - "kubernetes"
    - "infrastructure"
```

### skills

Skills to load with this mode:

```yaml
skills:
  always:           # Always loaded when mode active
    - deployment-automation
    - infrastructure-as-code
  optional:         # Can be loaded on demand
    - kubernetes-patterns
    - monitoring-setup
```

**Rule of thumb**: Keep `always` to 2-4 skills max.

### token_budget

Estimated tokens for `always` skills:

```yaml
token_budget: ~4000
```

Guidelines:
- Small skill (~200 lines): ~800 tokens
- Medium skill (~400 lines): ~1600 tokens
- Large skill (~600+ lines): ~2500 tokens

Keep total under ~6000 to leave room for conversation.

### foundation

Whether foundation skills remain active:

```yaml
foundation: true  # Recommended - always true
```

### prompt_injection

Instructions injected when mode activates:

```yaml
prompt_injection: |
  [MODE: DEVOPS]

  Infrastructure and deployment protocols active.

  Key principles:
  - Infrastructure as Code first
  - Immutable deployments

  MANDATORY AskUserQuestion when:
  - Deploying to production
  - Changing security configurations
```

Include:
- Mode-specific protocols
- Key principles
- When to ask for confirmation
- Relevant frameworks

### context

Use cases for this mode:

```yaml
context:
  - Infrastructure provisioning
  - CI/CD pipeline configuration
  - Deployment automation
```

## Example: DevOps Mode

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
    - "terraform"

skills:
  always:
    - infrastructure-as-code
    - deployment-automation
  optional:
    - kubernetes-patterns
    - monitoring-setup
    - security-scanning

token_budget: ~4000
foundation: true

prompt_injection: |
  [MODE: DEVOPS]

  Infrastructure and deployment protocols active.

  Key principles:
  - Infrastructure as Code: All infrastructure defined in version control
  - Immutable deployments: Replace, don't update
  - Observability: Logging, metrics, tracing built-in
  - Security: Principle of least privilege

  Pre-flight checks:
  1. Verify target environment
  2. Check rollback plan
  3. Confirm monitoring in place

  MANDATORY AskUserQuestion when:
  - Deploying to production
  - Modifying infrastructure state
  - Changing security configurations
  - Rolling back deployments
  - Deleting resources

  Common patterns:
  - Blue/green deployments
  - Canary releases
  - Feature flags

context:
  - Infrastructure provisioning
  - CI/CD pipeline configuration
  - Container orchestration
  - Deployment automation
  - Monitoring and alerting
  - Cloud resource management
```

## Testing Your Mode

```bash
# Activate
modes activate devops

# Verify
modes status

# Use in Claude Code session
# Observe skill loading and behavior

# Deactivate
modes deactivate
```

## Best Practices

### 1. Focused Purpose

Each mode should have a clear, single purpose. If you're cramming too many skills, consider splitting into multiple modes.

### 2. Minimal Always-Load

Keep `always` skills to essentials (2-4). Use `optional` for nice-to-have skills.

### 3. Clear Prompt Injection

Include:
- What's active
- Key principles
- When to ask for confirmation
- Relevant frameworks/patterns

### 4. Meaningful Triggers

Choose keywords that are specific to your domain. Avoid overly generic terms.

### 5. Test Thoroughly

Activate your mode and verify:
- Skills load correctly
- Prompt injection appears
- Behavior matches expectations

## Contributing Your Mode

See [CONTRIBUTING.md](../CONTRIBUTING.md) for how to submit your mode to the community.
