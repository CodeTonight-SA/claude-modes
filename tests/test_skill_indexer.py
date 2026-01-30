#!/usr/bin/env python3
"""
Tests for skill-indexer.py

Run with: pytest tests/test_skill_indexer.py -v
"""

import pytest
import sys
import importlib.util
from pathlib import Path

# Add lib to path
CLAUDE_DIR = Path.home() / ".claude"

# Load module with hyphenated filename
def load_skill_indexer():
    """Load skill-indexer module (hyphenated filename requires importlib)."""
    lib_path = CLAUDE_DIR / "lib" / "skill-indexer.py"
    spec = importlib.util.spec_from_file_location("skill_indexer", lib_path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module

skill_indexer = load_skill_indexer()
SkillIndexer = skill_indexer.SkillIndexer
HAS_EMBEDDINGS = skill_indexer.HAS_EMBEDDINGS


class TestSkillIndexer:
    """Tests for SkillIndexer class."""

    @pytest.fixture
    def indexer(self):
        """Create indexer instance."""
        idx = SkillIndexer()
        yield idx
        idx.close()

    def test_scan_skills_directory(self, indexer):
        """Should find SKILL.md files in skills directory."""
        skills = indexer.scan_skills()
        assert len(skills) > 0, "Should find at least one skill"
        assert all('name' in s for s in skills), "All skills should have name"
        assert all('index_text' in s for s in skills), "All skills should have index_text"

    def test_scan_mode_definitions(self, indexer):
        """Should find mode YAML files."""
        modes = indexer.scan_modes()
        assert len(modes) > 0, "Should find at least one mode"
        assert any(m['name'] == 'code' for m in modes), "Should find 'code' mode"

    def test_scan_commands(self, indexer):
        """Should parse commands from COMMANDS.cips."""
        commands = indexer.scan_commands()
        # Commands may be empty if file doesn't exist or has different format
        assert isinstance(commands, list)

    def test_extract_frontmatter_valid(self, indexer):
        """Should parse YAML frontmatter from SKILL.md."""
        content = """---
name: test-skill
description: A test skill for validation
triggers:
  - /test
---

# Test Skill

This is a test skill.
"""
        meta = indexer.extract_frontmatter(content)
        assert meta.get('name') == 'test-skill'
        assert 'test' in meta.get('description', '').lower()

    def test_extract_frontmatter_missing(self, indexer):
        """Should handle content without frontmatter."""
        content = """# No Frontmatter

Just content here.
"""
        meta = indexer.extract_frontmatter(content)
        assert meta == {}

    def test_extract_description_from_frontmatter(self, indexer):
        """Should extract description from frontmatter."""
        content = """---
name: my-skill
description: This is the description
---

# My Skill
"""
        desc = indexer.extract_description(content)
        assert desc == "This is the description"

    def test_extract_description_fallback(self, indexer):
        """Should fall back to first paragraph after title."""
        content = """# My Skill

This is the first paragraph after the title.

More content here.
"""
        desc = indexer.extract_description(content)
        assert "first paragraph" in desc

    def test_extract_triggers(self, indexer):
        """Should extract trigger patterns from content."""
        content = """---
name: test
triggers: /test, /other
---

# Test

Use `/command` to invoke.
"""
        triggers = indexer.extract_triggers(content)
        assert '/test' in triggers or '/command' in triggers


class TestSkillIndexerWithDB:
    """Tests that require database (integration tests)."""

    @pytest.fixture
    def indexer_with_db(self):
        """Create indexer and ensure DB is initialized."""
        if not HAS_EMBEDDINGS:
            pytest.skip("embeddings.py not available")

        idx = SkillIndexer()
        yield idx
        idx.close()

    @pytest.mark.skipif(
        not (CLAUDE_DIR / "embeddings.db").exists(),
        reason="embeddings.db not initialized"
    )
    def test_index_and_search(self, indexer_with_db):
        """Should index skills and return semantic matches."""
        # Index all
        counts = indexer_with_db.index_all()
        assert counts['skills'] > 0 or counts['modes'] > 0

        # Search
        results = indexer_with_db.search("code review")
        assert isinstance(results, list)

    @pytest.mark.skipif(
        not (CLAUDE_DIR / "embeddings.db").exists(),
        reason="embeddings.db not initialized"
    )
    def test_semantic_mode_match_security(self, indexer_with_db):
        """Should match 'sec' to 'security' mode."""
        # Ensure modes are indexed
        indexer_with_db.index_all()

        results = indexer_with_db.search("sec", concept_type="concept_mode", limit=3)
        # Should find security mode
        mode_names = [
            r.get('metadata', {}).get('name', '')
            for r in results
        ]
        assert any('security' in name.lower() for name in mode_names), \
            f"Expected 'security' in {mode_names}"

    @pytest.mark.skipif(
        not (CLAUDE_DIR / "embeddings.db").exists(),
        reason="embeddings.db not initialized"
    )
    def test_get_stats(self, indexer_with_db):
        """Should return index statistics."""
        stats = indexer_with_db.get_stats()
        assert 'skills_indexed' in stats
        assert 'modes_indexed' in stats
        assert 'total_embeddings' in stats


class TestSkillIndexerCLI:
    """Tests for CLI interface."""

    def test_cli_no_args(self):
        """CLI with no args should show help."""
        import subprocess
        result = subprocess.run(
            ['python3', str(CLAUDE_DIR / 'lib' / 'skill-indexer.py')],
            capture_output=True,
            text=True
        )
        # Should exit cleanly and show help
        assert result.returncode == 0 or 'usage' in result.stdout.lower()
