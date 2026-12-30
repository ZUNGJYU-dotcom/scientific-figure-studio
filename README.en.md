# Scientific Figure Studio

[中文](README.md) · [Installable skill](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/releases/download/v1.1.0/scientific-figure-studio-v1.1.0.zip) · [Editable PowerPoint collection](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/releases/download/v1.1.0/scientific-schematics.pptx) · [PDF proof](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/releases/download/v1.1.0/scientific-schematics.pdf)

A Codex skill and local toolkit for English scientific schematics in papers, posters and thesis defenses. Draw a physical mechanism, map a field, show an assembly or explain a technical route. Keep labels editable and the evidence for each panel close to the artwork.

## Three tactile sensing examples

| From contact to a sensing task | Cues and reference measurements | Sixteen transduction principles |
|:---:|:---:|:---:|
| [![Overview of tactile mechanics, transduction and tasks](docs/gallery/tactile-overview.png)](docs/gallery/tactile-overview.png) | [![Six groups of contact variables and object properties](docs/gallery/tactile-cues.png)](docs/gallery/tactile-cues.png) | [![Four rows of original tactile sensing illustrations](docs/gallery/transducers.png)](docs/gallery/transducers.png) |
| [Overview credits](docs/CREDITS.md#1-tactile-sensing) | [Layout and studies](docs/CREDITS.md#2-tactile-cues) | [Sources by mechanism](docs/CREDITS.md#3-transduction-principles) |

These examples are shared as static illustrations. Several panels in the first figure are licensed excerpts from papers. Keep the [source and license register](docs/CREDITS.md) with the figures. The installable skill includes a separate set of editable examples featuring original models of a compression fixture and a gasketed flow cell.

## Use in Codex

Ask Codex to install the versioned skill.

```text
$skill-installer Install https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/tree/v1.1.0/skills/scientific-figure-studio
```

Alternatively, extract the release ZIP into `$CODEX_HOME/skills`, normally `~/.codex/skills`. Look for `scientific-figure-studio/SKILL.md`. On the next turn, attach your drawing or editable model and describe what the reader should understand.

> $scientific-figure-studio Draw my fixture at rest and under compression. Use matched cameras and show where displacement and force are measured. Keep leaders away from the gauge face and cables. Deliver an editable PPTX, a proof and the collision report.

> $scientific-figure-studio Study the reading order of the supplied schematic. Build a new technical route with my components, keep the artwork in English and record sources and changes in the notes.

## Editable examples

[![Two views of a compression fixture. The gauge is clear of the beam and both labels point to its casing.](docs/templates/pair.png)](skills/scientific-figure-studio/assets/templates/pair.pptx)

| PowerPoint source | What the layout communicates | Preview |
| --- | --- | --- |
| [Paired states](skills/scientific-figure-studio/assets/templates/pair.pptx) | What moves, what stays fixed and what each instrument reads | [pair](docs/templates/pair.png) |
| [Exploded view](skills/scientific-figure-studio/assets/templates/assembly.pptx) | Contact, alignment and assembly order | [assembly](docs/templates/assembly.png) |
| [Technical route](skills/scientific-figure-studio/assets/templates/route.pptx) | Four stages of a process, with the same framing | [route](docs/templates/route.png) |
| [Function wheel](skills/scientific-figure-studio/assets/templates/wheel.pptx) | Six functions around one device | [wheel](docs/templates/wheel.png) |
| [Radial overview](skills/scientific-figure-studio/assets/templates/atlas.pptx) | Three processes, six domains and twelve examples | [atlas](docs/templates/atlas.png) |
| [Illustrated comparison](skills/scientific-figure-studio/assets/templates/catalog.pptx) | Four families of four annotated examples | [catalog](docs/templates/catalog.png) |
| [Six-sector taxonomy](skills/scientific-figure-studio/assets/templates/taxonomy.pptx) | Two classes, six topics and a key | [taxonomy](docs/templates/taxonomy.png) |

[![The base, gasket, clear cover and fittings in assembly order](docs/templates/route.png)](docs/templates/assembly.png)

Labels, callouts, groups, sectors and arrows are native PowerPoint elements. Hardware is represented by replaceable PNG renderings. Use the Blender scripts to regenerate and edit the 3D geometry.

## Run locally

Use Python 3.10 or newer. From the repository root, run the following commands with new output names. The base workflow uses the standard library and runs offline.

```sh
cd skills/scientific-figure-studio
python scripts/studio.py demo --collection --out demo-files
python scripts/studio.py check demo-files/collection.pptx --project assets/example/project.json --strict --require-notes
```

To make a new project, run `init`. Add cleared PNGs to `work/art`. Edit `work/project.json` and replace every label, source, landmark and protected region that differs from the example. Remove `example` and replace all `@template` paths before running `build`.

```sh
python scripts/studio.py init --layout pair --layout assembly --out work
python scripts/studio.py build work/project.json --out figures --collection
```

Each build produces standalone figures and a local manifest. The optional collection keeps each page editable. Speaker notes carry captions and credits. Carry those credits to the manuscript or adjacent source list when sharing a standalone image.

## Check a measured proof

With desktop PowerPoint on Windows, use a trusted closed copy. Install Pillow for the optional PNG silhouette check.

```sh
python scripts/studio.py proof demo-files/collection.pptx --project assets/example/project.json --out proof --require-notes --silhouettes
```

Read `proof/report.json` and examine each rendered page. The `text_metrics` field distinguishes a geometry-only estimate from a complete or incomplete set of measured bounds. The `accepted` field gives the decision for the checks that ran.

## Quality checks

- **PowerPoint geometry** includes transformed groups, text, pictures, boundary crossings and leaders. Define named `keep_clear` regions for a gauge face, lens or aperture.
- **Transparent artwork** can be checked with Pillow and `--silhouettes`. It tests the center of each named callout marker and samples the path of motion arrows in the pair and assembly layouts.
- **Three-dimensional checks** use Blender evaluated meshes. Specify the relevant parts, intended contacts, minimum clearance, camera separation and sampled frames. A target plan also checks the first visible geometric surface under each named callout.
- **Desktop proofing** uses Windows PowerPoint to export individual PNGs, a PDF and text measurements matched to the source file hash.

Verify the actual components, callout targets, sources and final-size legibility yourself. The toolkit cannot infer full three-dimensional clearance from an image. It does not use generative image models, plot experimental data or create results dashboards.

[Composition](skills/scientific-figure-studio/references/composition.md) · [Project format](skills/scientific-figure-studio/references/project.md) · [Geometry and proofing](skills/scientific-figure-studio/references/geometry.md) · [Zotero and credits](skills/scientific-figure-studio/references/provenance.md) · [Verification](docs/VERIFICATION.md)

## License

The [MIT license](LICENSE) applies to original code, documentation and original assets. Retain the copyright and license text. Two template layouts credit published compositions in their notes. Third-party elements retain the licenses in the [attribution register](docs/CREDITS.md).
