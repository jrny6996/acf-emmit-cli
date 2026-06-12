"""Generate block blade templates and PHP typed field-group classes."""

from __future__ import annotations

from pathlib import Path

from jockey.generator import block_title, slugify
from jockey.parser import FieldNode

TEMPLATE_PATH = Path(__file__).parent / "templates" / "boilerplate.blade.php"

PHP_SCALAR_DEFAULTS: dict[str, str] = {
    "text": "''",
    "textarea": "''",
    "wysiwyg": "''",
    "email": "''",
    "url": "''",
    "number": "0",
    "true_false": "false",
    "select": "''",
}

PHP_SCALAR_CASTS: dict[str, str] = {
    "text": "(string)",
    "textarea": "(string)",
    "wysiwyg": "(string)",
    "email": "(string)",
    "url": "(string)",
    "number": "(float)",
    "true_false": "(bool)",
    "select": "(string)",
}

PHP_SCALAR_TYPES: dict[str, str] = {
    "text": "string",
    "textarea": "string",
    "wysiwyg": "string",
    "email": "string",
    "url": "string",
    "number": "float",
    "true_false": "bool",
    "select": "string",
}


def _pascal(*parts: str) -> str:
    return "".join(
        word.capitalize()
        for part in parts
        for word in slugify(part).split("_")
        if word
    )


def block_class_name(block_slug: str) -> str:
    """Main typed section class named after the block."""
    return _pascal(block_slug)


def row_class_name(block_slug: str, field_name: str) -> str:
    return f"{block_class_name(block_slug)}{_pascal(field_name)}"


def _scalar_assign(field: FieldNode) -> str:
    cast = PHP_SCALAR_CASTS[field.field_type]
    default = PHP_SCALAR_DEFAULTS[field.field_type]
    return f"$this->{field.name} = {cast} ($data['{field.name}'] ?? {default});"


def _array_assign(field: FieldNode) -> str:
    return (
        f"$this->{field.name} = is_array($data['{field.name}'] ?? null) "
        f"? $data['{field.name}'] : [];"
    )


def _repeater_assign(block_slug: str, field: FieldNode) -> str:
    row_class = row_class_name(block_slug, field.name)
    return f"""$rows = $data['{field.name}'] ?? [];
        $this->{field.name} = array_values(array_map(
            static fn ($row) => new {row_class}(is_array($row) ? $row : null),
            is_array($rows) ? $rows : []
        ));"""


def _group_assign(block_slug: str, field: FieldNode) -> str:
    row_class = row_class_name(block_slug, field.name)
    return (
        f"$nested = $data['{field.name}'] ?? null;\n"
        f"        $this->{field.name} = new {row_class}(is_array($nested) ? $nested : null);"
    )


def _constructor_body(block_slug: str, fields: list[FieldNode]) -> str:
    lines = ["$data ??= [];"]
    for field in fields:
        if field.field_type == "repeater":
            lines.append(_repeater_assign(block_slug, field))
        elif field.field_type == "group":
            lines.append(_group_assign(block_slug, field))
        elif field.field_type in ("image", "link"):
            lines.append(_array_assign(field))
        else:
            lines.append(_scalar_assign(field))
    return "\n        ".join(lines)


def _php_property(block_slug: str, field: FieldNode) -> str:
    if field.field_type == "repeater":
        row_class = row_class_name(block_slug, field.name)
        return (
            f"    /** @var list<{row_class}> */\n"
            f"    public array ${field.name};"
        )
    if field.field_type == "group":
        row_class = row_class_name(block_slug, field.name)
        return f"    public {row_class} ${field.name};"
    if field.field_type == "image":
        return f"    /** @var ImageField */\n    public array ${field.name};"
    if field.field_type == "link":
        return f"    /** @var LinkField */\n    public array ${field.name};"
    php_type = PHP_SCALAR_TYPES.get(field.field_type, "mixed")
    return f"    public {php_type} ${field.name};"


def _collect_class_defs(
    block_slug: str,
    class_name: str,
    fields: list[FieldNode],
    *,
    doc: str,
    out: list[tuple[str, str, list[FieldNode]]],
) -> None:
    out.append((class_name, doc, fields))
    for field in fields:
        if field.field_type in ("repeater", "group") and field.children:
            child_name = row_class_name(block_slug, field.name)
            child_doc = f"Nested field: {field.name}"
            _collect_class_defs(
                block_slug,
                child_name,
                field.children,
                doc=child_doc,
                out=out,
            )


def _render_php_class(
    block_slug: str,
    class_name: str,
    fields: list[FieldNode],
    *,
    doc: str,
) -> str:
    props = "\n\n".join(_php_property(block_slug, f) for f in fields)
    body = _constructor_body(block_slug, fields)
    return f"""/**
 * {doc}
 */
final class {class_name}
{{
{props}

    public function __construct(?array $data = null)
    {{
        {body}
    }}
}}"""


def render_php_types(
    block_slug: str,
    group_slug: str,
    fields: list[FieldNode],
    *,
    namespace: str = "App\\Blocks\\Types",
) -> str:
    block_slug = slugify(block_slug)
    root_class = block_class_name(block_slug)
    class_defs: list[tuple[str, str, list[FieldNode]]] = []
    _collect_class_defs(
        block_slug,
        root_class,
        fields,
        doc=f"Typed section for acf/{block_slug} (@{slugify(group_slug)}).",
        out=class_defs,
    )

    header = f"""<?php

declare(strict_types=1);

namespace {namespace};

/**
 * @phpstan-type ImageField array{{
 *     ID?: int,
 *     id?: int,
 *     url?: string,
 *     title?: string,
 *     alt?: string,
 *     caption?: string,
 *     width?: int,
 *     height?: int
 * }}
 * @phpstan-type LinkField array{{
 *     title?: string,
 *     url?: string,
 *     target?: string
 * }}
 */

"""

    bodies = [
        _render_php_class(block_slug, name, class_fields, doc=doc)
        for name, doc, class_fields in class_defs
    ]
    return header + "\n\n".join(bodies) + "\n"


def _blade_heading_tag(field: FieldNode, index: int) -> str:
    if field.name in ("heading", "title"):
        return "h2"
    if field.name in ("subheading", "sub_heading"):
        return "h3"
    if field.name in ("preheading", "pre_heading", "label"):
        return "h4"
    if index == 0:
        return "h2"
    if index == 1:
        return "h3"
    return "p"


def _blade_scalar(field: FieldNode, *, path: str, tag: str) -> str:
    if field.field_type == "image":
        id_path = f"{path}['id']"
        return f"""@if(!empty({path}))
<div class="mx-auto mb-8">
    {{!! wp_get_attachment_image({id_path} ?? 0, 'full') !!}}
</div>
@endif"""
    if field.field_type == "link":
        return f"""@if(!empty({path}['url']))
<div class="flex justify-center mt-8">
    <a href="{{{{ {path}['url'] }}}}"
        class="transition duration-200 hover:bg-blue-400 hover:text-white hover:border-blue-400 py-4 px-12 text-center rounded-full border border-black">
        {{{{ {path}['title'] ?? '' }}}}
    </a>
</div>
@endif"""
    if field.field_type == "wysiwyg":
        return f"""@if(!empty({path}))
<div class="richtext">
    {{!! {path} !!}}
</div>
@endif"""
    if field.field_type == "textarea":
        return f"""@if(!empty({path}))
<p>{{{{ {path} }}}}</p>
@endif"""
    if field.field_type == "true_false":
        return f"""@if({path})
<div class="field-{field.name}"></div>
@endif"""
    return f"""@if(!empty({path}))
<{tag}>{{{{ {path} }}}}</{tag}>
@endif"""


def _blade_field(
    field: FieldNode,
    *,
    path: str,
    depth: int = 0,
    index: int = 0,
) -> str:
    if field.field_type == "repeater":
        item_var = f"${field.name}Item"
        inner = "\n".join(
            _blade_field(
                child,
                path=f"{item_var}->{child.name}",
                depth=depth + 1,
                index=i,
            )
            for i, child in enumerate(field.children)
        )
        return f"""@if(!empty({path}))
<div class="repeater-{field.name}">
    @foreach({path} as {item_var})
{_indent(inner, depth + 2)}
    @endforeach
</div>
@endif"""

    if field.field_type == "group":
        inner = "\n".join(
            _blade_field(
                child,
                path=f"{path}->{child.name}",
                depth=depth + 1,
                index=i,
            )
            for i, child in enumerate(field.children)
        )
        return f"""@if({path})
{_indent(inner, depth)}
@endif"""

    tag = _blade_heading_tag(field, index)
    return _blade_scalar(field, path=path, tag=tag)


def _indent(text: str, level: int) -> str:
    pad = "    " * level
    return "\n".join(f"{pad}{line}" if line else "" for line in text.splitlines())


def render_blade_markup(fields: list[FieldNode]) -> str:
    lines = [
        _blade_field(field, path=f"$section->{field.name}", index=i)
        for i, field in enumerate(fields)
    ]
    return _indent("\n\n".join(lines), 2)


def render_blade(
    block_slug: str,
    group_slug: str,
    fields: list[FieldNode],
    *,
    namespace: str = "App\\Blocks\\Types",
    template_path: Path | None = None,
) -> str:
    block_slug = slugify(block_slug)
    group_slug = slugify(group_slug)
    class_name = block_class_name(block_slug)
    template = (template_path or TEMPLATE_PATH).read_text()
    return (
        template.replace("{{BLOCK_TITLE}}", block_title(block_slug))
        .replace("{{BLOCK_SLUG}}", block_slug)
        .replace("{{GROUP_SLUG}}", group_slug)
        .replace("{{CLASS_NAME}}", class_name)
        .replace("{{NAMESPACE}}", namespace)
        .replace("{{FIELD_MARKUP}}", render_blade_markup(fields))
    )


def write_block_files(
    blocks_dir: Path,
    types_dir: Path,
    block_slug: str,
    group_slug: str,
    fields: list[FieldNode],
    *,
    namespace: str = "App\\Blocks\\Types",
) -> tuple[Path, Path]:
    blocks_dir.mkdir(parents=True, exist_ok=True)
    types_dir.mkdir(parents=True, exist_ok=True)

    block_slug = slugify(block_slug)
    group_slug = slugify(group_slug)
    class_name = block_class_name(block_slug)

    blade_path = blocks_dir / f"{block_slug}.blade.php"
    types_path = types_dir / f"{class_name}.php"

    blade_path.write_text(
        render_blade(block_slug, group_slug, fields, namespace=namespace) + "\n"
    )
    types_path.write_text(
        render_php_types(block_slug, group_slug, fields, namespace=namespace)
    )
    return blade_path, types_path
