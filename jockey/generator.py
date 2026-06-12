"""Build ACF field-group JSON from parsed field trees."""

from __future__ import annotations

import json
import re
import time
from pathlib import Path

from jockey.parser import FieldNode

WRAPPER = {"width": "", "class": "", "id": ""}


def _group_prefix(group_slug: str, block_slug: str) -> str:
    combined = slugify(f"{block_slug}_{group_slug}")
    return combined[:6] if len(combined) >= 3 else combined or "fld"


def slugify(value: str) -> str:
    value = value.strip().lower()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    return value.strip("_")


def block_title(block_slug: str) -> str:
    return " ".join(word.capitalize() for word in slugify(block_slug).split("_"))


class FieldKeyFactory:
    def __init__(self, prefix: str) -> None:
        self.prefix = prefix
        self._seen: set[str] = set()
        self._counter = 0

    def make(self, name: str) -> str:
        base = f"field_{self.prefix}_{slugify(name)}"
        if base not in self._seen:
            self._seen.add(base)
            return base
        while True:
            self._counter += 1
            key = f"{base}_{self._counter}"
            if key not in self._seen:
                self._seen.add(key)
                return key


def _base_field(key: str, label: str, name: str, field_type: str) -> dict:
    return {
        "key": key,
        "label": label,
        "name": name,
        "type": field_type,
        "instructions": "",
        "required": 0,
        "conditional_logic": 0,
        "wrapper": dict(WRAPPER),
    }


def _type_extras(field_type: str) -> dict:
    if field_type == "text":
        return {
            "default_value": "",
            "placeholder": "",
            "prepend": "",
            "append": "",
            "maxlength": "",
        }
    if field_type == "textarea":
        return {"default_value": "", "rows": 4, "placeholder": "", "new_lines": ""}
    if field_type == "image":
        return {
            "return_format": "array",
            "library": "all",
            "preview_size": "medium",
            "mime_types": "",
        }
    if field_type == "wysiwyg":
        return {
            "default_value": "",
            "tabs": "all",
            "toolbar": "basic",
            "media_upload": 0,
            "delay": 0,
        }
    if field_type == "link":
        return {"return_format": "array"}
    if field_type == "repeater":
        return {
            "layout": "block",
            "pagination": 0,
            "min": 0,
            "max": 0,
            "collapsed": "",
            "button_label": "Add Row",
            "rows_per_page": 20,
            "sub_fields": [],
        }
    if field_type == "group":
        return {"layout": "block", "sub_fields": []}
    if field_type == "true_false":
        return {
            "default_value": 0,
            "message": "",
            "ui": 0,
            "ui_on_text": "",
            "ui_off_text": "",
        }
    if field_type == "select":
        return {
            "choices": {},
            "default_value": False,
            "return_format": "value",
            "multiple": 0,
            "allow_null": 0,
            "ui": 0,
        }
    return {}


def build_field(
    node: FieldNode,
    factory: FieldKeyFactory,
    parent_repeater_key: str | None = None,
) -> dict:
    key = factory.make(node.name)
    field = _base_field(key, node.label, node.name, node.field_type)
    field.update(_type_extras(node.field_type))

    if parent_repeater_key:
        field["parent_repeater"] = parent_repeater_key

    if node.field_type == "repeater":
        sub_fields = [
            build_field(child, factory, parent_repeater_key=key)
            for child in node.children
        ]
        field["sub_fields"] = sub_fields
        if sub_fields:
            field["collapsed"] = sub_fields[0]["key"]
        field["button_label"] = f"Add {node.label.rstrip('s') or 'Row'}"
    elif node.field_type == "group":
        field["sub_fields"] = [build_field(child, factory) for child in node.children]

    return field


def build_group(
    block_slug: str,
    group_slug: str,
    fields: list[FieldNode],
) -> dict:
    block_slug = slugify(block_slug)
    group_slug = slugify(group_slug)
    prefix = _group_prefix(group_slug, block_slug)
    factory = FieldKeyFactory(prefix)

    inner_fields = [build_field(node, factory) for node in fields]
    group_key_field = factory.make(group_slug)
    wrapper = _base_field(
        group_key_field,
        block_title(group_slug),
        group_slug,
        "group",
    )
    wrapper.update(_type_extras("group"))
    wrapper["sub_fields"] = inner_fields
    acf_fields = [wrapper]
    group_key = f"group_{block_slug}_{group_slug}"

    return {
        "key": group_key,
        "title": f"BLOCK - {block_title(block_slug)}",
        "fields": acf_fields,
        "location": [
            [
                {
                    "param": "block",
                    "operator": "==",
                    "value": f"acf/{block_slug}",
                }
            ]
        ],
        "menu_order": 0,
        "position": "normal",
        "style": "default",
        "label_placement": "top",
        "instruction_placement": "label",
        "hide_on_screen": "",
        "active": True,
        "description": "",
        "show_in_rest": 0,
        "modified": int(time.time()),
    }


def write_group(
    acf_json_dir: Path,
    block_slug: str,
    group_slug: str,
    fields: list[FieldNode],
    *,
    dry_run: bool = False,
) -> Path:
    group_slug = slugify(group_slug)
    block_slug = slugify(block_slug)
    payload = build_group(block_slug, group_slug, fields)
    filename = f"group_{block_slug}_{group_slug}.json"
    out_path = acf_json_dir / filename

    if dry_run:
        print(json.dumps(payload, indent=4))
        return out_path

    out_path.write_text(json.dumps(payload, indent=4) + "\n")
    return out_path
