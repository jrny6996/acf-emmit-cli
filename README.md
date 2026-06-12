# Jockey

Emmet-style shorthand for generating ACF field groups scoped to Gutenberg blocks.

## Install

Adds `jockey` to `~/.local/bin` (already on PATH):

```bash
./install.sh
```

## Quick start

```bash
# 1. Point jockey at your acf-json folder
jockey init

# 2. Preview a block field group
jockey show hero 'content>text+text+repeater:special-name>img+text+textarea^btn'

# 3. Write acf-json/group_hero_content.json
jockey hero 'content>text+text+repeater:special-name>img+text+textarea^btn'

# 4. If no matching block blade exists, jockey prompts:
#    Create block + typed class for acf/hero (@group('content'))? [y/N]
```

After generating a field group, jockey **recursively scans** `blocks/` for an existing WordPress block blade that matches both the block slug and `@group('groupname')`. If none is found, it prompts to create:

- `blocks/{block}.blade.php` — `$section = new BlockName(get_field('group'))` with typed property access
- `types/{BlockName}.php` — PHP class that safely hydrates ACF data into typed members

## Example

Command (from your original shorthand):

```bash
jockey blockname 'groupname>text+text+repeater:special-name>img+text+textarea^btn'
```

That parses as:

```
group: groupname
block: blockname

text (text) → heading
text (text) → subheading
repeater (repeater) → special_name
  img (image) → image
  text (text) → heading
  textarea (textarea) → subheading
btn (link) → button
```

Writes `acf-json/group_blockname_groupname.json` assigned to `acf/blockname`:

```json
{
    "key": "group_blockname_groupname",
    "title": "BLOCK - Blockname",
    "fields": [
        { "name": "heading", "type": "text", "label": "Heading" },
        { "name": "subheading", "type": "text", "label": "Subheading" },
        {
            "name": "special_name",
            "type": "repeater",
            "label": "Special Name",
            "sub_fields": [
                { "name": "image", "type": "image", "label": "Image" },
                { "name": "heading", "type": "text", "label": "Heading" },
                { "name": "subheading", "type": "textarea", "label": "Subheading" }
            ]
        },
        { "name": "button", "type": "link", "label": "Button" }
    ],
    "location": [[{ "param": "block", "operator": "==", "value": "acf/blockname" }]]
}
```

Use `^` instead of `<` to pop back up a level — `<` is treated as shell redirection.

## Syntax

```
jockey <block> '<group>><fields>'
```

| Symbol | Meaning |
|--------|---------|
| `>` | Nest following fields inside the previous repeater/group |
| `+` | Sibling fields at the same level |
| `<` or `^` | Pop back to the parent level |
| `tag:name` | Use an explicit field name instead of boilerplate |

### Field tags

| Tag | ACF type |
|-----|----------|
| `text` | text |
| `textarea` | textarea |
| `img` | image |
| `wys` / `editor` | wysiwyg |
| `repeater` / `rep` | repeater |
| `group` | group |
| `btn` / `link` | link |
| `bool` / `tf` | true_false |

Without `:name`, fields get implicit names from boilerplate (`heading`, `subheading`, `image`, `button`, …).

## Commands

```bash
jockey init                                          # find acf-json/, blocks/, types/
jockey show hero 'content>text+img'                  # preview tree
jockey hero 'content>text+text+repeater:items>img'   # generate JSON + block prompt
jockey -y hero 'content>text+img'                    # auto-create block + types
jockey --no-block hero 'content>text+img'            # skip block scan/prompt
jockey -n hero 'content>text+img'                    # dry run (print JSON)
jockey make hero 'content>text+img'                  # same as above
```

### Block scan

Matches a block when a `*.blade.php` under `blocks/` (searched recursively) has:

- filename slug matching the block (e.g. `hero.blade.php`)
- `@group('content')` or `get_field('content')` matching the group name from shorthand

Existing example in this repo: `blocks/boilerplate.blade.php` uses `@group('boilerplate')`.

### Config (`.jockey.json`)

```json
{
  "acf_json_dir": "/path/to/acf-json",
  "blocks_dir": "/path/to/blocks",
  "types_dir": "/path/to/types",
  "php_namespace": "App\\Blocks\\Types"
}
```
