#!/usr/bin/env python3
"""
Skill Analyzer - Analyze and categorize skills into modes

This analyzer uses keyword matching to categorize skills.
For semantic analysis, see docs/EMBEDDINGS.md for the optional upgrade.
"""

import os
import re
import sys
import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class SkillAnalysis:
    """Analysis result for a single skill."""
    name: str
    path: Path
    suggested_mode: str
    confidence: float
    keywords_matched: List[str]
    description: str


# Domain keywords for each mode
MODE_KEYWORDS = {
    "code": [
        "implement", "refactor", "function", "class", "method", "variable",
        "debug", "fix", "feature", "component", "module", "api", "endpoint",
        "solid", "grasp", "dry", "kiss", "yagni", "design pattern", "architecture",
        "typescript", "javascript", "python", "rust", "go", "java", "react",
        "testing", "unit test", "integration", "lint", "format", "build"
    ],
    "security": [
        "security", "vulnerability", "threat", "attack", "owasp", "stride",
        "authentication", "authorization", "encryption", "hash", "password",
        "injection", "xss", "csrf", "sql injection", "sanitize", "escape",
        "audit", "pentest", "penetration", "exploit", "cve", "patch",
        "firewall", "network", "ssl", "tls", "certificate", "token", "jwt"
    ],
    "research": [
        "research", "analysis", "investigate", "evaluate", "compare",
        "evidence", "source", "citation", "literature", "review", "study",
        "hypothesis", "experiment", "data", "finding", "conclusion",
        "pico", "craap", "systematic", "methodology", "framework"
    ],
    "devops": [
        "deploy", "infrastructure", "kubernetes", "docker", "container",
        "ci/cd", "pipeline", "jenkins", "github actions", "terraform",
        "ansible", "aws", "azure", "gcp", "cloud", "monitoring", "logging",
        "prometheus", "grafana", "helm", "argocd", "gitops"
    ],
    "data": [
        "data", "database", "sql", "nosql", "pandas", "dataframe",
        "visualization", "chart", "graph", "matplotlib", "plotly",
        "analysis", "statistics", "machine learning", "ml", "model",
        "etl", "pipeline", "warehouse", "query", "aggregation"
    ],
    "design": [
        "design", "ui", "ux", "user interface", "user experience",
        "figma", "sketch", "component", "layout", "responsive",
        "accessibility", "wcag", "color", "typography", "spacing",
        "animation", "prototype", "wireframe", "mockup"
    ]
}


def extract_frontmatter(content: str) -> Dict[str, str]:
    """Extract YAML frontmatter from skill file."""
    match = re.match(r'^---\s*\n(.*?)\n---\s*\n', content, re.DOTALL)
    if not match:
        return {}

    frontmatter = {}
    for line in match.group(1).split('\n'):
        if ':' in line:
            key, value = line.split(':', 1)
            frontmatter[key.strip()] = value.strip().strip('"\'')
    return frontmatter


def extract_description(content: str) -> str:
    """Extract first meaningful paragraph as description."""
    # Remove frontmatter
    content = re.sub(r'^---\s*\n.*?\n---\s*\n', '', content, flags=re.DOTALL)

    # Remove title
    content = re.sub(r'^#.*\n', '', content)

    # Get first paragraph
    paragraphs = content.strip().split('\n\n')
    for para in paragraphs:
        para = para.strip()
        if para and not para.startswith('#') and not para.startswith('|'):
            return para[:200]

    return "No description available"


def calculate_mode_score(content: str, keywords: List[str]) -> Tuple[float, List[str]]:
    """Calculate how well content matches a mode's keywords."""
    content_lower = content.lower()
    matched = []

    for keyword in keywords:
        if keyword.lower() in content_lower:
            matched.append(keyword)

    # Score: matched / total keywords, capped at 1.0
    score = min(len(matched) / max(len(keywords) * 0.3, 1), 1.0)
    return score, matched


def analyze_skill(skill_path: Path) -> Optional[SkillAnalysis]:
    """Analyze a single skill file."""
    try:
        content = skill_path.read_text()
    except Exception:
        return None

    # Extract metadata
    frontmatter = extract_frontmatter(content)
    name = frontmatter.get('name', skill_path.parent.name)
    description = frontmatter.get('description', extract_description(content))

    # Score against each mode
    best_mode = "uncategorized"
    best_score = 0.0
    best_keywords: List[str] = []

    for mode, keywords in MODE_KEYWORDS.items():
        score, matched = calculate_mode_score(content, keywords)
        if score > best_score:
            best_score = score
            best_mode = mode
            best_keywords = matched

    # Threshold for categorization
    if best_score < 0.15:
        best_mode = "uncategorized"

    return SkillAnalysis(
        name=name,
        path=skill_path,
        suggested_mode=best_mode,
        confidence=round(best_score, 2),
        keywords_matched=best_keywords[:5],  # Top 5 keywords
        description=description[:100]
    )


def find_skills(skills_dir: Path) -> List[Path]:
    """Find all SKILL.md files."""
    skill_files = []

    for skill_path in skills_dir.rglob("SKILL.md"):
        skill_files.append(skill_path)

    return sorted(skill_files)


def analyze_all_skills(skills_dir: Path) -> List[SkillAnalysis]:
    """Analyze all skills in directory."""
    results = []

    for skill_path in find_skills(skills_dir):
        analysis = analyze_skill(skill_path)
        if analysis:
            results.append(analysis)

    return results


def print_report(analyses: List[SkillAnalysis], output_format: str = "text"):
    """Print analysis report."""
    if output_format == "json":
        output = []
        for a in analyses:
            output.append({
                "name": a.name,
                "path": str(a.path),
                "suggested_mode": a.suggested_mode,
                "confidence": a.confidence,
                "keywords": a.keywords_matched,
                "description": a.description
            })
        print(json.dumps(output, indent=2))
        return

    # Group by mode
    by_mode: Dict[str, List[SkillAnalysis]] = {}
    for a in analyses:
        if a.suggested_mode not in by_mode:
            by_mode[a.suggested_mode] = []
        by_mode[a.suggested_mode].append(a)

    print("=" * 60)
    print("SKILL ANALYSIS REPORT")
    print("=" * 60)
    print()

    # Print categorized skills
    for mode in sorted(by_mode.keys()):
        if mode == "uncategorized":
            continue

        skills = by_mode[mode]
        print(f"Mode: {mode}")
        print("-" * 40)

        for skill in sorted(skills, key=lambda x: -x.confidence):
            conf_bar = "█" * int(skill.confidence * 10) + "░" * (10 - int(skill.confidence * 10))
            print(f"  {skill.name}")
            print(f"    Confidence: [{conf_bar}] {skill.confidence:.0%}")
            print(f"    Keywords: {', '.join(skill.keywords_matched[:3])}")
            print()

    # Print uncategorized
    if "uncategorized" in by_mode:
        print()
        print("UNCATEGORIZED (consider creating new modes)")
        print("-" * 40)
        for skill in by_mode["uncategorized"]:
            print(f"  - {skill.name}")
        print()
        print("Tip: Create modes for frequently used skill combinations")

    # Summary
    print()
    print("=" * 60)
    print("SUMMARY")
    print("-" * 40)
    for mode in sorted(by_mode.keys()):
        count = len(by_mode[mode])
        print(f"  {mode}: {count} skill{'s' if count != 1 else ''}")
    print(f"  Total: {len(analyses)} skills")


def main():
    """Main entry point."""
    import argparse

    parser = argparse.ArgumentParser(description="Analyze skills and suggest modes")
    parser.add_argument(
        "--skills-dir",
        type=Path,
        default=Path.home() / ".claude" / "skills",
        help="Directory containing skills"
    )
    parser.add_argument(
        "--format",
        choices=["text", "json"],
        default="text",
        help="Output format"
    )
    parser.add_argument(
        "--semantic",
        action="store_true",
        help="Use semantic embeddings (requires sqlite-lembed)"
    )

    args = parser.parse_args()

    if not args.skills_dir.exists():
        print(f"Skills directory not found: {args.skills_dir}")
        sys.exit(1)

    if args.semantic:
        print("Semantic mode requires additional setup. See docs/EMBEDDINGS.md")
        print("Falling back to keyword analysis...")
        print()

    analyses = analyze_all_skills(args.skills_dir)

    if not analyses:
        print("No skills found")
        sys.exit(0)

    print_report(analyses, args.format)


if __name__ == "__main__":
    main()
