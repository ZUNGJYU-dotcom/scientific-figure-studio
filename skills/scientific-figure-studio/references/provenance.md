# Trace each illustration to its source

Keep a working record of the paper, author, year, DOI or stable page, figure number, panel, credit line, permissions and changes. For a new model, keep the drawing revision and the assumptions that supplied missing geometry. Avoid personal contact details and local file paths in exported credits.

## Read a local bibliography

Export a selected Zotero collection to CSL JSON or a Zotero JSON object with an `items` list. Keep the original export private. From the skill directory, run the following with paths to the working project.

```sh
python scripts/studio.py sources selected.json --out bibliography.json
```

The importer reads a UTF-8 JSON export of up to 8 MiB. It indexes title, DOI, author surnames, year and journal when present. It omits notes, attachments and library identifiers, skips missing or malformed DOIs, and flags repeated DOIs with conflicting titles. Inspect those titles before citation. A parsed identifier has not been verified with a publisher. A citation alone does not establish permission.

Open the primary paper, compare the figure caption with the actual panel and read any separate credit line. Confirm the license applicable to each image. Identify third-party inserts, quoted schematics and photographs with separate terms. If a particular panel cannot be cleared, draw a new schematic from a verified physical description, cite that source and record what was newly drawn. Avoid tracing restricted artwork.

## Source records in project.json

Use short lowercase IDs. Each record requires `kind`, `credit` and `locator`. Optional fields are `doi`, `url`, `rights` and `changes`. Use plain one-line values. URLs must be public HTTPS links without credentials. Use the DOI of the article and a separate URL for the applicable license or publisher record as appropriate.

| Kind | When it applies | Additional fields |
| --- | --- | --- |
| `original` | Own drawing or authorized original image | Identify author and drawing revision |
| `model` | Original 3D model or exported CAD geometry | Identify scene, view and assumptions |
| `illustration` | Illustrative example or conceptual rendering | Disclose what is idealized. Required for `@template` |
| `reference` | Context or scientific principle only | DOI or URL |
| `layout` | Borrowed organizing principle | DOI or URL plus relevant credit information |
| `reuse` | Existing image reproduced | DOI or URL, and `rights` |
| `adaptation` | Existing image changed, rearranged or cropped | DOI or URL, `rights` and `changes` |

Each picture's `source` points to one of the image-bearing kinds. Use the figure-level `refs` field for extra sources and other roles. A layout or reference entry alone cannot authorize a picture. The program checks that fields are present. The user and author still have to verify them. Keep license text and required notices with the final work.

```json
{
  "sources": {
    "own-model": {
      "kind": "model",
      "credit": "Original drawing by the project team",
      "locator": "Revision A, exploded assembly",
      "changes": "Layer spacing exaggerated to show registration"
    },
    "layout-study": {
      "kind": "layout",
      "credit": "Wang et al., Nano-Micro Letters (2023)",
      "locator": "Figure 1",
      "doi": "10.1007/s40820-023-01013-9",
      "rights": "Copyright the original authors. CC BY 4.0",
      "url": "https://creativecommons.org/licenses/by/4.0/",
      "changes": "New categories, drawings, colors and labels"
    }
  }
}
```

For a project based on a structure drawing and a separate study of the layout, use `"source": "own-model"` on the picture and `"refs": {"Composition": "layout-study"}` on the relevant figure. Both `atlas` and `taxonomy` already attach their original layout credits automatically. Keep those records when adapting the templates. Add separate citations for any new material.

## Handoff

The PPTX notes map the image role or panel to its credit and any link. A standalone PNG omits those notes. Carry required attribution into the manuscript caption, adjacent credit list or slide as appropriate. Check the original license and any separate permission before publishing. The supplied examples refer to the [CC BY 4.0 license](https://creativecommons.org/licenses/by/4.0/) for identified third-party material. Preserve author attribution, the source, the license and the changes when redistributing applicable material. Keep conceptual diagrams distinct from experimental evidence.
