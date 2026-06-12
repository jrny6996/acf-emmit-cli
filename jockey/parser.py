"""Emmet-style ACF field shorthand parser."""

from __future__ import annotations

from dataclasses import dataclass, field

from jockey.boilerplate import (
    CONTAINER_TYPES,
    NameAllocator,
    humanize,
    resolve_field_name,
    resolve_tag,
)


@dataclass
class FieldNode:
    tag: str
    field_type: str
    name: str
    label: str
    children: list[FieldNode] = field(default_factory=list)

    @property
    def is_container(self) -> bool:
        return self.field_type in CONTAINER_TYPES


def tokenize(shorthand: str) -> list[tuple[str, str]]:
    """Split shorthand into ('field', token) and ('op', char) tuples."""
    tokens: list[tuple[str, str]] = []
    current = ""
    for char in shorthand:
        if char in "+><^":
            if current.strip():
                tokens.append(("field", current.strip()))
                current = ""
            tokens.append(("op", char))
        else:
            current += char
    if current.strip():
        tokens.append(("field", current.strip()))
    return tokens


def parse_field_token(token: str, allocator: NameAllocator) -> FieldNode:
    tag, explicit = resolve_tag(token)
    field_type, name = resolve_field_name(tag, explicit, allocator)
    return FieldNode(
        tag=tag,
        field_type=field_type,
        name=name,
        label=humanize(name),
    )


def parse_fields(shorthand: str) -> list[FieldNode]:
    """Parse field shorthand like 'text+text+repeater:items>img+text<btn'."""
    tokens = tokenize(shorthand)
    root: list[FieldNode] = []
    stack: list[list[FieldNode]] = [root]
    allocators: list[NameAllocator] = [NameAllocator()]

    for kind, value in tokens:
        if kind == "field":
            node = parse_field_token(value, allocators[-1])
            stack[-1].append(node)
        elif value == ">":
            if not stack[-1]:
                raise ValueError("'>' must follow a repeater or group field")
            parent = stack[-1][-1]
            if not parent.is_container:
                raise ValueError(
                    f"'>' can only nest inside repeater/group, not '{parent.field_type}'"
                )
            stack.append(parent.children)
            allocators.append(NameAllocator())
        elif value in ("<", "^"):
            if len(stack) == 1:
                raise ValueError("Unexpected '<' at root level")
            stack.pop()
            allocators.pop()
        elif value == "+":
            continue

    return root


def split_group_and_fields(abbrev: str) -> tuple[str, str]:
    """Split 'groupname>text+img' into group slug and field shorthand."""
    if ">" not in abbrev:
        raise ValueError("Abbreviation must include '>' after the group name")
    group, _, fields = abbrev.partition(">")
    group = group.strip()
    if not group:
        raise ValueError("Group name is required before '>'")
    if not fields.strip():
        raise ValueError("Field shorthand is required after '>'")
    return group, fields


def parse_abbrev(abbrev: str) -> tuple[str, list[FieldNode]]:
    group, fields_shorthand = split_group_and_fields(abbrev)
    return group, parse_fields(fields_shorthand)


def format_tree(nodes: list[FieldNode], indent: int = 0) -> str:
    lines: list[str] = []
    prefix = "  " * indent
    for node in nodes:
        line = f"{prefix}{node.tag} ({node.field_type}) → {node.name}"
        lines.append(line)
        if node.children:
            lines.append(format_tree(node.children, indent + 1))
    return "\n".join(lines)
