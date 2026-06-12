"""Project config — locate acf-json and persist settings."""

from __future__ import annotations

import json
from pathlib import Path

from jockey.scanner import BLOCK_DIR_CANDIDATES, find_blocks_dirs

CONFIG_FILENAME = ".jockey.json"
DEFAULT_TYPES_DIR = "types"
DEFAULT_NAMESPACE = "App\\Blocks\\Types"


def find_acf_json_dir(start: Path | None = None) -> Path | None:
    """Walk upward from start (or cwd) looking for an acf-json folder."""
    current = (start or Path.cwd()).resolve()
    for directory in [current, *current.parents]:
        candidate = directory / "acf-json"
        if candidate.is_dir() and any(candidate.glob("group_*.json")):
            return candidate
        # WordPress theme/plugin layout
        for sub in ("acf-json", "inc/acf-json", "includes/acf-json"):
            nested = directory / sub
            if nested.is_dir() and any(nested.glob("group_*.json")):
                return nested
    return None


def project_root_for(acf_dir: Path) -> Path:
    return acf_dir.parent


def config_path_for(acf_dir: Path) -> Path:
    return project_root_for(acf_dir) / CONFIG_FILENAME


def resolve_blocks_dir(
    project_root: Path,
    config: dict | None = None,
    *,
    create: bool = False,
) -> Path:
    if config and config.get("blocks_dir"):
        path = Path(config["blocks_dir"])
    else:
        dirs = find_blocks_dirs(project_root)
        path = dirs[0] if dirs else project_root / BLOCK_DIR_CANDIDATES[0]
    if create:
        path.mkdir(parents=True, exist_ok=True)
    return path


def resolve_types_dir(project_root: Path, config: dict | None = None) -> Path:
    if config and config.get("types_dir"):
        path = Path(config["types_dir"])
        return path if path.is_absolute() else project_root / path
    return project_root / DEFAULT_TYPES_DIR


def get_project_settings(start: Path | None = None) -> dict:
    acf_dir = get_acf_json_dir(start)
    config = load_config(start) or {}
    root = project_root_for(acf_dir)
    return {
        "acf_json_dir": acf_dir,
        "project_root": root,
        "blocks_dir": resolve_blocks_dir(root, config),
        "types_dir": resolve_types_dir(root, config),
        "php_namespace": config.get("php_namespace", DEFAULT_NAMESPACE),
        "config": config,
    }


def load_config(start: Path | None = None) -> dict | None:
    current = (start or Path.cwd()).resolve()
    for directory in [current, *current.parents]:
        path = directory / CONFIG_FILENAME
        if path.is_file():
            return json.loads(path.read_text())
    return None


def get_acf_json_dir(start: Path | None = None) -> Path:
    config = load_config(start)
    if config and config.get("acf_json_dir"):
        path = Path(config["acf_json_dir"])
        if path.is_dir():
            return path

    found = find_acf_json_dir(start)
    if found:
        return found

    raise FileNotFoundError(
        "acf-json folder not found. Run `jockey init` from your theme/plugin root."
    )


def init_project(start: Path | None = None) -> Path:
    acf_dir = find_acf_json_dir(start)
    if not acf_dir:
        raise FileNotFoundError(
            "Could not find acf-json/ with group_*.json files. "
            "Run this from a WordPress project that syncs ACF fields."
        )

    root = project_root_for(acf_dir)
    blocks_dir = resolve_blocks_dir(root, create=True)
    types_dir = resolve_types_dir(root)
    payload = {
        "acf_json_dir": str(acf_dir),
        "project_root": str(root),
        "blocks_dir": str(blocks_dir),
        "types_dir": str(types_dir),
        "php_namespace": DEFAULT_NAMESPACE,
    }
    config_path = config_path_for(acf_dir)
    config_path.write_text(json.dumps(payload, indent=2) + "\n")
    return acf_dir
