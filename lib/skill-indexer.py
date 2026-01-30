#!/usr/bin/env python3
"""
Skill Indexer - Populates embeddings.db with skill/mode/command concepts

Indexes skills, modes, and commands for semantic matching.
Uses EmbeddingEngine from embeddings.py.

Usage:
    python3 lib/skill-indexer.py index     # Index all skills/modes/commands
    python3 lib/skill-indexer.py stats     # Show index stats
    python3 lib/skill-indexer.py search "query"  # Semantic search
    python3 lib/skill-indexer.py search "query" --type concept_mode  # Filter by type
"""

import json
import re
import sys
from pathlib import Path
from typing import Dict, List, Optional, Any

# Add lib to path for embeddings import
CLAUDE_DIR = Path.home() / ".claude"
sys.path.insert(0, str(CLAUDE_DIR / "lib"))

try:
    from embeddings import EmbeddingEngine
    HAS_EMBEDDINGS = True
except ImportError:
    HAS_EMBEDDINGS = False


class SkillIndexer:
    """Index skills, modes, and commands into embeddings database."""

    def __init__(self, claude_dir: Optional[Path] = None):
        self.claude_dir = claude_dir or CLAUDE_DIR
        self.skills_dir = self.claude_dir / "skills"
        self.modes_dir = self.claude_dir / "modes" / "definitions"
        self.commands_dir = self.claude_dir / "commands"
        self.engine: Optional[EmbeddingEngine] = None

    def _get_engine(self) -> EmbeddingEngine:
        """Lazy-load embedding engine."""
        if self.engine is None:
            if not HAS_EMBEDDINGS:
                raise RuntimeError("embeddings.py not available. Run embeddings-init.sh first.")
            self.engine = EmbeddingEngine()
            self.engine.init_schema()
        return self.engine

    def extract_frontmatter(self, content: str) -> Dict[str, Any]:
        """
        Extract YAML frontmatter from SKILL.md content.

        Args:
            content: Markdown content with optional YAML frontmatter

        Returns:
            Dict with parsed frontmatter fields
        """
        frontmatter = {}
        match = re.match(r'^---\s*\n(.*?)\n---', content, re.DOTALL)
        if match:
            yaml_content = match.group(1)
            for line in yaml_content.split('\n'):
                if ':' in line:
                    key, _, value = line.partition(':')
                    key = key.strip()
                    value = value.strip().strip('"').strip("'")
                    frontmatter[key] = value
        return frontmatter

    def extract_description(self, content: str) -> str:
        """
        Extract description from skill content.
        Falls back to first paragraph after title.
        """
        # Try frontmatter description first
        fm = self.extract_frontmatter(content)
        if fm.get('description'):
            return fm['description']

        # Find first meaningful paragraph after title
        lines = content.split('\n')
        in_frontmatter = False
        found_title = False

        for line in lines:
            stripped = line.strip()
            if stripped == '---':
                in_frontmatter = not in_frontmatter
                continue
            if in_frontmatter:
                continue
            if stripped.startswith('#'):
                found_title = True
                continue
            if found_title and stripped and not stripped.startswith('|') and not stripped.startswith('-'):
                # First non-empty, non-table, non-list line after title
                return stripped[:200]

        return ""

    def extract_triggers(self, content: str) -> List[str]:
        """Extract trigger patterns from skill content."""
        triggers = []

        # From frontmatter
        fm = self.extract_frontmatter(content)
        if fm.get('triggers'):
            # Could be comma-separated or newline-separated
            raw = fm['triggers']
            triggers.extend([t.strip() for t in re.split(r'[,\n]', raw) if t.strip()])

        # From content - look for /command patterns
        triggers.extend(re.findall(r'`(/[a-z-]+)`', content))

        return list(set(triggers))

    def scan_skills(self) -> List[Dict[str, Any]]:
        """
        Scan all skills in skills directory.

        Returns:
            List of skill metadata dicts
        """
        skills = []

        if not self.skills_dir.exists():
            return skills

        for skill_dir in self.skills_dir.iterdir():
            if not skill_dir.is_dir():
                continue

            skill_file = skill_dir / "SKILL.md"
            if not skill_file.exists():
                continue

            content = skill_file.read_text()
            name = skill_dir.name
            description = self.extract_description(content)
            triggers = self.extract_triggers(content)

            # Create indexable text
            index_text = f"{name}: {description}"
            if triggers:
                index_text += f" Triggers: {', '.join(triggers)}"

            skills.append({
                "name": name,
                "description": description,
                "triggers": triggers,
                "index_text": index_text,
                "path": str(skill_file)
            })

        return skills

    def scan_modes(self) -> List[Dict[str, Any]]:
        """
        Scan all mode definitions.

        Returns:
            List of mode metadata dicts
        """
        modes = []

        if not self.modes_dir.exists():
            return modes

        for yaml_file in self.modes_dir.glob("*-mode.yaml"):
            content = yaml_file.read_text()
            name = yaml_file.stem.replace('-mode', '')

            # Extract description (simple YAML parsing)
            description = ""
            for line in content.split('\n'):
                if line.startswith('description:'):
                    description = line.split(':', 1)[1].strip().strip('"').strip("'")
                    break

            # Extract skills list
            skills_list = []
            in_skills = False
            for line in content.split('\n'):
                if 'skills:' in line:
                    in_skills = True
                    continue
                if in_skills:
                    if line.strip().startswith('- '):
                        skill = line.strip()[2:].strip()
                        skills_list.append(skill)
                    elif line.strip() and not line.startswith(' '):
                        in_skills = False

            index_text = f"mode {name}: {description}"
            if skills_list:
                index_text += f" Skills: {', '.join(skills_list[:5])}"

            modes.append({
                "name": name,
                "description": description,
                "skills": skills_list,
                "index_text": index_text,
                "path": str(yaml_file)
            })

        return modes

    def scan_commands(self) -> List[Dict[str, Any]]:
        """
        Scan command documentation.

        Returns:
            List of command metadata dicts
        """
        commands = []

        # Check docs/COMMANDS.cips for command list
        commands_file = self.claude_dir / "docs" / "COMMANDS.cips"
        if commands_file.exists():
            content = commands_file.read_text()
            # Parse command definitions
            for match in re.finditer(r'/([a-z-]+)\s*[|:]\s*([^\n|]+)', content):
                name = match.group(1)
                description = match.group(2).strip()
                commands.append({
                    "name": name,
                    "description": description,
                    "index_text": f"/{name}: {description}",
                    "path": str(commands_file)
                })

        return commands

    def index_all(self) -> Dict[str, int]:
        """
        Index all skills, modes, and commands.

        Returns:
            Dict with counts by type
        """
        engine = self._get_engine()
        counts = {"skills": 0, "modes": 0, "commands": 0}

        # Index skills
        for skill in self.scan_skills():
            engine.store_embedding(
                text=skill["index_text"],
                embed_type="concept_skill",
                metadata={
                    "name": skill["name"],
                    "description": skill["description"],
                    "triggers": skill["triggers"],
                    "path": skill["path"]
                }
            )
            counts["skills"] += 1

        # Index modes
        for mode in self.scan_modes():
            engine.store_embedding(
                text=mode["index_text"],
                embed_type="concept_mode",
                metadata={
                    "name": mode["name"],
                    "description": mode["description"],
                    "skills": mode.get("skills", []),
                    "path": mode["path"]
                }
            )
            counts["modes"] += 1

        # Index commands
        for cmd in self.scan_commands():
            engine.store_embedding(
                text=cmd["index_text"],
                embed_type="concept_command",
                metadata={
                    "name": cmd["name"],
                    "description": cmd["description"],
                    "path": cmd.get("path", "")
                }
            )
            counts["commands"] += 1

        return counts

    def search(
        self,
        query: str,
        concept_type: Optional[str] = None,
        limit: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Search indexed concepts.

        Args:
            query: Search query
            concept_type: Filter by type (concept_skill, concept_mode, concept_command)
            limit: Max results

        Returns:
            List of matching concepts with scores
        """
        engine = self._get_engine()
        return engine.search_hybrid(
            query_text=query,
            embed_type=concept_type,
            limit=limit
        )

    def get_stats(self) -> Dict[str, Any]:
        """Get indexing statistics."""
        engine = self._get_engine()
        stats = engine.get_stats()

        # Extract concept counts
        by_type = stats.get("by_type", {})
        return {
            "skills_indexed": by_type.get("concept_skill", 0),
            "modes_indexed": by_type.get("concept_mode", 0),
            "commands_indexed": by_type.get("concept_command", 0),
            "total_embeddings": stats.get("total_embeddings", 0)
        }

    def close(self):
        """Close database connection."""
        if self.engine:
            self.engine.close()


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Skill Indexer")
    subparsers = parser.add_subparsers(dest="command", help="Commands")

    # index command
    subparsers.add_parser("index", help="Index all skills, modes, and commands")

    # stats command
    subparsers.add_parser("stats", help="Show index statistics")

    # search command
    search_parser = subparsers.add_parser("search", help="Search indexed concepts")
    search_parser.add_argument("query", help="Search query")
    search_parser.add_argument("--type", choices=["concept_skill", "concept_mode", "concept_command"],
                               help="Filter by concept type")
    search_parser.add_argument("--limit", type=int, default=5, help="Max results")

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        return

    indexer = SkillIndexer()

    try:
        if args.command == "index":
            print("Indexing skills, modes, and commands...")
            counts = indexer.index_all()
            print(json.dumps({
                "status": "ok",
                "indexed": counts,
                "total": sum(counts.values())
            }, indent=2))

        elif args.command == "stats":
            stats = indexer.get_stats()
            print(json.dumps({"status": "ok", **stats}, indent=2))

        elif args.command == "search":
            results = indexer.search(
                query=args.query,
                concept_type=args.type,
                limit=args.limit
            )
            print(json.dumps({
                "status": "ok",
                "query": args.query,
                "type_filter": args.type,
                "results": results
            }, indent=2))

    except Exception as e:
        print(json.dumps({"status": "error", "message": str(e)}), file=sys.stderr)
        sys.exit(1)
    finally:
        indexer.close()


if __name__ == "__main__":
    main()
