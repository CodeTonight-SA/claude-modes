# Mode Foundation

PARAMOUNT skills and protocols that load with EVERY mode.

## Inheritance Model

Foundation skills are PARAMOUNT and **cannot be overridden** by any mode:

```
[Mode Skills]        ← Stacks on top (supplements)
       ↓
[Foundation Skills]  ← ALWAYS ACTIVE (never overridden)
```

Mode-specific skills ADD functionality; they never replace foundation gates.

## Always Active Skills

| Skill | Purpose | Gate |
|-------|---------|------|
| **asking-users** | AskUserQuestion protocol | confidence < 99%, destructive actions |
| **context-gate** | Context window monitoring | 80% threshold |

## Efficiency Rules (Always Enforced)

1. **File Read Optimization**: Cache check → batch read → trust mental model
2. **Concise Communication**: Action-first, no preamble, no postamble
3. **Dependency Guardian**: NEVER read node_modules, .next, dist, build, venv

## Token Budget

Foundation load: ~1000 tokens
Mode adds: ~2000-6000 tokens depending on mode

## Integration

Foundation loads automatically when ANY mode activates.
Mode-specific skills stack on top of foundation.

```
mode.activate → foundation.load → mode.skills.load
mode.deactivate → mode.skills.unload → foundation.persist
```
