"""Default field names and labels when :name is omitted."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Iterator

# Tag aliases → canonical ACF field type
TAG_TYPES: dict[str, str] = {
    "text": "text",
    "textarea": "textarea",
    "img": "image",
    "image": "image",
    "wysiwyg": "wysiwyg",
    "wys": "wysiwyg",
    "editor": "wysiwyg",
    "repeater": "repeater",
    "rep": "repeater",
    "group": "group",
    "btn": "link",
    "button": "link",
    "link": "link",
    "bool": "true_false",
    "tf": "true_false",
    "select": "select",
    "email": "email",
    "url": "url",
    "number": "number",
}

# Implicit names cycled per type within a scope (parent field list)
BOILERPLATE_NAMES: dict[str, list[str]] = {
    "text": ["heading", "subheading", "title", "label", "text"],
    "textarea": ["subheading", "description", "excerpt", "text"],
    "image": ["image", "icon", "photo", "background_image"],
    "wysiwyg": ["description", "content", "body", "paragraph"],
    "link": ["button", "button_link", "link", "cta"],
    "repeater": ["items", "rows", "slides", "cards"],
    "group": ["content", "settings", "options"],
    "true_false": ["enabled", "show", "active"],
    "select": ["option", "choice", "type"],
    "email": ["email"],
    "url": ["url", "website"],
    "number": ["number", "count", "amount"],
}

CONTAINER_TYPES = frozenset({"repeater", "group"})


def slugify(name: str) -> str:
    name = name.strip().lower()
    name = re.sub(r"[^a-z0-9]+", "_", name)
    return name.strip("_") or "field"


def humanize(name: str) -> str:
    return " ".join(word.capitalize() for word in slugify(name).split("_"))


@dataclass
class NameAllocator:
    """Track boilerplate name usage per field type within a scope."""

    counters: dict[str, int] = field(default_factory=dict)

    def next_name(self, field_type: str) -> str:
        names = BOILERPLATE_NAMES.get(field_type, [field_type])
        index = self.counters.get(field_type, 0)
        self.counters[field_type] = index + 1
        if index < len(names):
            return names[index]
        return f"{field_type}_{index + 1}"


def resolve_tag(token: str) -> tuple[str, str | None]:
    """Parse 'repeater:special-name' → (tag, optional_name)."""
    if ":" in token:
        tag, raw_name = token.split(":", 1)
        return tag.strip().lower(), raw_name.strip()
    return token.strip().lower(), None


def resolve_field_name(tag: str, explicit: str | None, allocator: NameAllocator) -> tuple[str, str]:
    """Return (acf_type, field_name)."""
    if tag not in TAG_TYPES:
        raise ValueError(f"Unknown field tag '{tag}'. Known: {', '.join(sorted(TAG_TYPES))}")

    field_type = TAG_TYPES[tag]
    if explicit:
        name = slugify(explicit)
    else:
        name = allocator.next_name(field_type)

    return field_type, name
