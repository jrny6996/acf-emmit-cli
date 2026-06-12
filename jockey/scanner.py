"""Recursively scan for WordPress ACF block blade templates."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

BLOCK_HEADER = re.compile(r"\{\{--", re.MULTILINE)
GROUP_DIRECTIVE = re.compile(r"""@group\(\s*['"]([^'"]+)['"]\s*\)""")
GET_FIELD = re.compile(r"""get_field\(\s*['"]([^'"]+)['"]\s*\)""")
DATA_BLOCK = re.compile(r"""data-block=\{!!\s*['"]([^'"]+)['"]\s*!!\}""")

SKIP_DIR_NAMES = {".venv", "node_modules", "vendor", "jockey"}
BLOCK_DIR_CANDIDATES = (
    "blocks",
    "resources/views/blocks",
    "app/Blocks/views",
    "views/blocks",
)


@dataclass
class BlockFile:
    path: Path
    block_slug: str
    group_slugs: frozenset[str]

    def uses_group(self, group_slug: str) -> bool:
        return group_slug in self.group_slugs


def _slug_from_path(path: Path) -> str:
    return path.stem.replace(".blade", "")


def _parse_block_file(path: Path) -> BlockFile | None:
    try:
        content = path.read_text()
    except OSError:
        return None

    if not BLOCK_HEADER.search(content):
        return None

    groups = {g for g in GROUP_DIRECTIVE.findall(content) if not g.startswith("{{")}
    groups.update(g for g in GET_FIELD.findall(content) if not g.startswith("{{"))

    slug = _slug_from_path(path)
    data_slugs = [s.strip() for s in DATA_BLOCK.findall(content) if s.strip()]
    if data_slugs:
        slug = data_slugs[0]

    return BlockFile(path=path, block_slug=slug, group_slugs=frozenset(groups))


def find_blocks_dirs(project_root: Path) -> list[Path]:
    found: list[Path] = []
    for name in BLOCK_DIR_CANDIDATES:
        candidate = project_root / name
        if candidate.is_dir():
            found.append(candidate)
    return found


def scan_blocks(
    project_root: Path,
    *,
    extra_dirs: list[Path] | None = None,
) -> list[BlockFile]:
    """Recursively find ACF block blade templates under the project."""
    roots = list(extra_dirs or [])
    roots.extend(find_blocks_dirs(project_root))

    seen_paths: set[Path] = set()
    blocks: list[BlockFile] = []

    for root in roots:
        if not root.is_dir():
            continue
        for path in root.rglob("*.blade.php"):
            if any(part in SKIP_DIR_NAMES for part in path.parts):
                continue
            resolved = path.resolve()
            if resolved in seen_paths:
                continue
            seen_paths.add(resolved)
            block = _parse_block_file(path)
            if block and block.group_slugs:
                blocks.append(block)

    return blocks


def find_matching_block(
    project_root: Path,
    block_slug: str,
    group_slug: str,
    *,
    extra_dirs: list[Path] | None = None,
) -> BlockFile | None:
    """Return a block blade that matches block slug and field group name."""
    block_slug = block_slug.strip().lower()
    group_slug = group_slug.strip().lower()

    for block in scan_blocks(project_root, extra_dirs=extra_dirs):
        slug_match = block.block_slug.lower() == block_slug
        group_match = block.uses_group(group_slug)
        if slug_match and group_match:
            return block
    return None
