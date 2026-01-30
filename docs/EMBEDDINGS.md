# Semantic Embeddings (Optional)

The default skill analyzer uses keyword matching. For more accurate categorization, enable semantic embeddings.

## Why Semantic Analysis?

| Feature | Keyword Matching | Semantic Embeddings |
|---------|-----------------|---------------------|
| Speed | Fast | Slower (first run) |
| Accuracy | Good | Better |
| Dependencies | None | Python + model |
| Setup | None | Required |

Semantic analysis understands meaning, not just keywords. It can categorize skills even when exact keywords aren't present.

## Requirements

```bash
# Python 3.8+
python3 --version

# Install dependencies
pip install sqlite-lembed sentence-transformers
```

## Setup

### 1. Initialize Database

```bash
python3 ~/.claude/lib/embeddings-init.py
```

This creates `~/.claude/embeddings.db` with the vector database.

### 2. Index Your Skills

```bash
python3 ~/.claude/lib/skill-indexer.py
```

This generates embeddings for all your skills.

### 3. Analyze with Semantic Mode

```bash
modes analyze --semantic
```

## How It Works

1. **Embedding Model**: Uses `all-MiniLM-L6-v2` (384 dimensions)
2. **Storage**: SQLite with `sqlite-lembed` extension
3. **Similarity**: Cosine similarity between skill content and mode descriptions

## Performance

| Operation | Time |
|-----------|------|
| First-time indexing | ~30s for 50 skills |
| Subsequent analysis | ~2s |
| Per-skill embedding | ~100ms |

Embeddings are cached. Re-indexing only processes new or modified skills.

## Database Schema

```sql
CREATE VIRTUAL TABLE skill_embeddings USING vec0(
    skill_path TEXT PRIMARY KEY,
    embedding FLOAT[384]
);

CREATE TABLE skill_metadata (
    path TEXT PRIMARY KEY,
    name TEXT,
    description TEXT,
    last_modified INTEGER
);
```

## Manual Embedding Query

```python
from sqlite_lembed import lembed

# Initialize
db = lembed.connect("~/.claude/embeddings.db")

# Query
results = db.similarity_search(
    "security vulnerability detection",
    table="skill_embeddings",
    k=5
)

for path, score in results:
    print(f"{path}: {score:.3f}")
```

## Troubleshooting

### "sqlite-lembed not found"

```bash
pip install sqlite-lembed
```

### "sentence-transformers not found"

```bash
pip install sentence-transformers
```

### "CUDA not available" (warning)

This is fine. The model runs on CPU. GPU is optional and faster.

### Re-indexing

To force re-index all skills:

```bash
rm ~/.claude/embeddings.db
python3 ~/.claude/lib/embeddings-init.py
python3 ~/.claude/lib/skill-indexer.py
```

## Advanced: Custom Model

To use a different embedding model:

```python
# In skill-indexer.py
MODEL_NAME = "all-mpnet-base-v2"  # 768 dimensions, more accurate
```

Note: Changing models requires re-creating the database.

## Token Impact

Semantic analysis adds no runtime token cost. It's a local preprocessing step that improves mode suggestions.
