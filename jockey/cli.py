"""Jockey CLI entry point."""

from __future__ import annotations

import argparse
import sys

from jockey import __version__
from jockey.block_gen import write_block_files
from jockey.config import get_project_settings, init_project
from jockey.generator import write_group
from jockey.parser import format_tree, parse_abbrev
from jockey.prompts import confirm
from jockey.scanner import find_matching_block, scan_blocks


def cmd_init(_args: argparse.Namespace) -> int:
    try:
        acf_dir = init_project()
        settings = get_project_settings()
    except FileNotFoundError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    print(f"acf-json:   {settings['acf_json_dir']}")
    print(f"blocks-dir: {settings['blocks_dir']}")
    print(f"types-dir:  {settings['types_dir']}")
    print(f"config:     {acf_dir.parent / '.jockey.json'}")
    return 0


def _maybe_create_block(
    args: argparse.Namespace,
    block_slug: str,
    group_slug: str,
    fields: list,
) -> int:
    if getattr(args, "no_block", False) or args.dry_run:
        return 0

    settings = get_project_settings()
    project_root = settings["project_root"]
    existing = find_matching_block(project_root, block_slug, group_slug)

    if existing:
        print(f"block found: {existing.path} (@group('{group_slug}'))")
        return 0

    scanned = scan_blocks(project_root)
    if scanned:
        print(f"scanned {len(scanned)} block template(s); no match for acf/{block_slug} + @{group_slug}")

    if getattr(args, "yes", False):
        create = True
    else:
        create = confirm(
            f"Create block + typed class for acf/{block_slug} (@group('{group_slug}'))?"
        )

    if not create:
        return 0

    blade_path, types_path = write_block_files(
        settings["blocks_dir"],
        settings["types_dir"],
        block_slug,
        group_slug,
        fields,
        namespace=settings["php_namespace"],
    )
    print(f"wrote {blade_path}")
    print(f"wrote {types_path}")
    return 0


def cmd_show(args: argparse.Namespace) -> int:
    if args.abbrev:
        block, abbrev = args.block_or_abbrev, args.abbrev
    else:
        block, abbrev = None, args.block_or_abbrev

    try:
        group, fields = parse_abbrev(abbrev)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    print(f"group: {group}")
    print(f"block: {block or '(not set)'}")
    print()
    print(format_tree(fields))
    return 0


def cmd_make(args: argparse.Namespace) -> int:
    try:
        settings = get_project_settings()
        group, fields = parse_abbrev(args.abbrev)
        out = write_group(
            settings["acf_json_dir"],
            args.block,
            group,
            fields,
            dry_run=args.dry_run,
        )
    except (FileNotFoundError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1

    if args.dry_run:
        return 0

    print(f"wrote {out}")
    print(f"location: block == acf/{args.block}")
    return _maybe_create_block(args, args.block, group, fields)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="jockey",
        description="Emmet-style shorthand for ACF block field groups.",
    )
    parser.add_argument("--version", action="version", version=f"jockey {__version__}")

    sub = parser.add_subparsers(dest="command")

    sub.add_parser("init", help="Find acf-json/ and write .jockey.json")

    show_p = sub.add_parser("show", help="Preview parsed field tree")
    show_p.add_argument("block_or_abbrev", help="groupname>fields… or block slug")
    show_p.add_argument("abbrev", nargs="?", help="groupname>field+field… when block given")

    make_p = sub.add_parser("make", help="Generate ACF field group JSON")
    make_p.add_argument("block", help="ACF block slug (acf/<block>)")
    make_p.add_argument("abbrev", help="groupname>field+field…")
    make_p.add_argument(
        "-n",
        "--dry-run",
        action="store_true",
        help="Print JSON instead of writing a file",
    )
    make_p.add_argument(
        "-y",
        "--yes",
        action="store_true",
        help="Create block + typed class without prompting",
    )
    make_p.add_argument(
        "--no-block",
        action="store_true",
        help="Skip block scan and creation prompt",
    )

    return parser


def _make_namespace(
    block: str,
    abbrev: str,
    *,
    dry_run: bool = False,
    yes: bool = False,
    no_block: bool = False,
) -> argparse.Namespace:
    return argparse.Namespace(
        block=block,
        abbrev=abbrev,
        dry_run=dry_run,
        yes=yes,
        no_block=no_block,
    )


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()

    # jockey <block> <abbrev> shorthand (most common usage)
    if argv and argv[0] not in ("init", "show", "make", "-h", "--help", "--version"):
        dry_run = "-n" in argv or "--dry-run" in argv
        yes = "-y" in argv or "--yes" in argv
        no_block = "--no-block" in argv
        argv = [
            a
            for a in argv
            if a not in ("-n", "--dry-run", "-y", "--yes", "--no-block")
        ]
        if len(argv) >= 2:
            return cmd_make(
                _make_namespace(
                    argv[0],
                    argv[1],
                    dry_run=dry_run,
                    yes=yes,
                    no_block=no_block,
                )
            )

    args = parser.parse_args(argv)

    if args.command == "init":
        return cmd_init(args)
    if args.command == "show":
        return cmd_show(args)
    if args.command == "make":
        return cmd_make(args)

    parser.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
