# A project that can be rebuilt

Use Python 3.10 or newer. The standard library suffices to assemble and check native geometry. Pillow is optional for image silhouette checks. Blender is optional for creating or checking 3D scenes. A desktop editor is needed for a visual proof. The CLI works on local files without network calls.

In the examples, run commands from the skill folder or replace `scripts/studio.py` with its absolute path. Put work and output folders in the user's project. Choose names that do not exist.

## Try the seven examples

```sh
python scripts/studio.py demo --out demo-files --collection
python scripts/studio.py check demo-files/collection.pptx --strict --require-notes
```

Each schematic has a one-slide PPTX at its composition's aspect ratio. With `--collection` the same objects are centered on a common canvas without rescaling. Whitespace can grow around a wide figure. Use the one-slide export when a tight crop matters. The manifest includes SHA-256 fingerprints, image slots, source IDs, figure IDs and geometry reports. It is a local audit file.

## Adapt the plan

```sh
python scripts/studio.py init --layout assembly --layout pair --out work
python scripts/studio.py build work/project.json --out figures --collection
```

Between these commands, edit `work/project.json` and put approved PNGs under `work/art`. The starter has `"example": true`. This allows `"path": "@template"` for a quick preview. For an actual paper remove the example flag, supply every picture, update all words, arrows and landmarks, and replace the demonstration sources. The original figures stay in `assets/templates`. `build` reads the installed templates and the supplied project, so hand edits to a previous output are separate.

Both `init` and `build` accept repeated `--layout` options and keep project order. Add `--silhouettes` for named callouts on transparent pictures. Use `--padding N` for the text clearance in slide pixels. The default is 3. The callout offset adapts to the requested padding, stroke and font size. With more padding, a narrow slot may require a different side or a new label level. A failed build leaves the requested destination unpublished. Change the project and rebuild.

## Minimal project

The following plan needs one cleared file, `art/view.png`. The coordinates illustrate the convention. Place the targets on the actual parts before rendering. Use an empty `labels` list when no callouts are needed.

```json
{
  "version": 1,
  "sources": {
    "cad": {
      "kind": "model",
      "credit": "Original assembly drawing by the project team",
      "locator": "Flow cell, exploded view, revision A"
    }
  },
  "figures": [
    {
      "id": "cell",
      "layout": "assembly",
      "title": "Flow cell",
      "caption": "The cover and gasket register with four holes in the base.",
      "image": {
        "path": "art/view.png",
        "source": "cad",
        "alt": "Cover, gasket and base separated along their assembly axis."
      },
      "labels": [
        {"text": "Cover", "at": [0.77, 0.46], "side": "right", "level": 0.38},
        {"text": "Gasket", "at": [0.77, 0.67], "side": "right", "level": 0.67}
      ]
    }
  ]
}
```

## Shared fields

| Name | Meaning |
| --- | --- |
| `version` | Integer 1 |
| `sources` | Nonempty object keyed by short source IDs. See [provenance.md](provenance.md) |
| `figures` | Ordered list of schematics. Repeat a layout with distinct IDs as needed |
| `id` | Lowercase letters, digits, hyphens and underscores, beginning with a letter or digit. Up to 63 characters. The ID becomes a filename |
| `layout` | One of the seven names below |
| `title` | Short English name in the page metadata and notes. Also visible in the center of wheel, atlas and taxonomy |
| `caption` | Complete explanation for the speaker notes |
| `note` | Optional further explanation, such as model assumptions |
| `credit` | Optional one-line visible attribution or scale caveat |
| `refs` | Optional object mapping a role, e.g. `"Panel b context"`, to a source ID. Required for a taxonomy with no pictures |

Every image is a separate record with `path`, `source` and `alt`. Use a project-relative path with forward slashes. Keep the full PNG cleared for distribution. Original pixels can be recovered from an Office file. Image imports remove common text and EXIF chunks. Review visible content and color profiles separately.

In the `pair` and `assembly` layouts, images may also define named protected regions with `keep_clear`. Replace the example regions when changing pictures. Use transparent, tightly framed static PNGs. The importer preserves the aspect ratio, centers the complete image and fits it to its slot. It accepts up to 24 MiB, 25,000 pixels per side and 80 million pixels per image. The optional silhouette check uses up to 32 million pixels per picture. Keep a whole expanded Office package under 384 MiB. Avoid sparse art with large transparent borders.

## Fields specific to each layout

Refer to [the full example](../assets/example/project.json) for all nested records. The template dimensions below are logical slide pixels at 96 pixels per inch, independent of export resolution.

| Layout | Required fields and order |
| --- | --- |
| `pair` | `panels` has two entries, each with `title`, `image` and `labels`. Optional `motion` object per panel with `start` and `end` points. Image slots are 412 × 542 |
| `assembly` | `image` in an 854 × 1071 slot, `labels` and optional `guides`. Each of up to 24 guide segments contains two points, e.g. `[[0.25,0.24],[0.25,0.39]]` |
| `route` | Four `steps`, each with `title`, `detail` and `image`. The 283 × 283 views run left to right |
| `wheel` | `center` image and six `sectors` with `term`, `label`, `detail` and `image`. Start at upper right and go clockwise. Terms go on the inner bands |
| `atlas` | `center` image, three `processes`, six `domains` and twelve `items` with `label` and `image`. Begin in the upper left and proceed clockwise. Assign two consecutive items to each domain |
| `catalog` | Four `families` in row order. Each has a `title` and four `items` with `name`, `image` and `role`. Each new image fits a 233 × 155 slot |
| `taxonomy` | Two `classes`, six `topics` with `title` and six `terms` each, one `key_heading` and four `key` entries with `title` and `detail`. Follow letters a–f, with four upper sectors and two lower ones. No image files required |

### Callouts

An `at` point is `[u,v]` in the uncropped input, measured from its top-left corner. For a point at pixel `(x,y)` in a `W × H` PNG, use `[x/W,y/H]`. Blender sidecars use the same convention. The label's vertical position `level` is a fraction of the outside label rail, from 0 at the top to 1 at the bottom. Changing `level` keeps the anchor fixed.

1. Choose the nearest readable side of the artwork for each mark. Use `"left"` or `"right"`.
2. Preserve the order of anchor heights on each side and space labels evenly. A `pair` allows four marks in each state. An `assembly` allows eight total.
3. Set motion points in the same normalized system. Use room for the arrowhead and a shaft longer than 21 slide pixels. Omit a motion arrow when there is no direction to communicate.
4. Shorten long words or reframe a part when the CLI stops. If a label still needs a custom route, edit a copy of the PPTX and check the resulting file again.

### Protecting a readout or another small feature

In a `pair` or `assembly` image record, set `keep_clear` to a list of rectangles. Choose regions on the source image that must remain legible. The numbers are left, top, right and bottom fractions in the uncropped PNG. Here the center and the needle of an indicator must be readable, while a dot can touch its rim.

```json
{
  "path": "art/reference.png",
  "source": "cad",
  "alt": "Dial indicator on a bracket above the moving carriage.",
  "keep_clear": [
    {"name": "Dial face", "box": [0.763, 0.24, 0.844, 0.321]}
  ]
}
```

`build` checks protected features before publishing a figure. When checking an edited PPTX supply `--project work/project.json`. Retain Studio's picture names, slide names and order. Use the whole project for the full collection or the matching filename for a single figure. After a partial build make a plan with exactly the exported figures. Recheck regions whenever new artwork is substituted. The zone coordinates stay in the project file.

## Measured proofs

For a trusted file on Windows with desktop PowerPoint, use a new folder for each proof. Use a matched project when checking protected features.

```sh
python scripts/studio.py proof figures/collection.pptx --project work/project.json --require-notes --silhouettes --out proof
```

The command runs PowerPoint, exports one PNG per page and a PDF, measures text and runs a strict check. Add `--width 1440` to set PNG width or `--skip-pdf` to omit the PDF. The `metrics.json` file belongs to the exact source hash. The `report.json` file contains the checks and `accepted` decision. A finding leaves the proof and report available for inspection. The checked source stays unchanged.

## Outputs and return codes

`check` returns 0 for no detected issues, 1 for issues or strict-mode review items, and 2 for an invalid input or invocation. A nonempty `review` still needs attention in normal mode. `proof` uses the same exit codes and always uses strict mode. `text_metrics` is `geometry-only` until the report has actual PowerPoint measurements. A measured check reports `complete` or `incomplete` based on whether the complete set of shape IDs matches. Missing geometry remains in the review list. `build` and `demo` stop before publication on any detected geometry issue or unsupported feature. Use `--out report.json` with `check` for a new report file. See [geometry.md](geometry.md) for interpretation and desktop proof commands.
