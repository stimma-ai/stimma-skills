# Palettes

Palette libraries this stimpack adds to the palette browser for Scalable Images, and
that `stimma.draw.palette_ideas` draws from.

## `color-combinations.json`

The 348 combinations of two, three and four colors from Sanzo Wada's *A Dictionary of
Color Combinations*, in the book's order (No. 1 to No. 348), with the book's color names.
Taken from the MIT-licensed transcription at
[github.com/mattdesl/dictionary-of-colour-combinations](https://github.com/mattdesl/dictionary-of-colour-combinations).

## Format

Each `*.json` file in this folder is one library:

```json
{
  "name": "Library name",
  "palettes": [
    {"name": "No. 1", "colors": ["#d96629", "#0093a5"], "color_names": ["English Red", "Cerulian Blue"]}
  ]
}
```

- `colors`: lowercase `#rrggbb`, two to four per palette.
- `name` and `color_names` are optional. A palette without a name is shown as
  `No. <position>`; `color_names`, when present, has one name per color.
