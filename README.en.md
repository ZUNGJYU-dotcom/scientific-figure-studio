# Scientific Figure Studio

**[Download the reusable Skill ZIP](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/raw/refs/heads/main/delivery/scientific-figure-studio.zip)** · [Latest stable release](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/releases/latest) · [Update behavior and release notes for maintainers](docs/RELEASING.md)

Give the ZIP and a drawing request to an agent that can read files and run Python. Try “Use the attached Skill to draw sample preparation, calibration, loading and error analysis as an editable PowerPoint workflow.”

The delivery entry checks the official stable release on authorized use. It may download and run updated code. It keeps verified releases in a separate user cache. Install this entry once to continue using it in a project. Existing v1.2 and v1.3 users need the entry once. An offline session can use the local version and previously cached images. Opening an archive by itself does not start a job.

[中文](README.md) · [30 research figures](docs/studies.md) · [Editable PowerPoint gallery](skills/scientific-figure-studio/assets/studies/research-figures.pptx) · [v1.4.0 repository snapshot](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/archive/refs/tags/v1.4.0.zip)

**Create and revise English scientific schematics with your own agent.** Start from a method, a sketch, a photograph you can reuse or one of the included teaching figures. Labels, callout lines and arrows are native PowerPoint objects. The supplied 3D illustrations are replaceable bitmaps. Rebuild their geometry using the Blender sources.

| [Paired center](skills/scientific-figure-studio/assets/optics/taiji.pptx) | [Six-axis arm](docs/fields/25-arm-structure.png) |
|:---:|:---:|
| [![Reference and indented states in a split center](docs/student/taiji.png)](skills/scientific-figure-studio/assets/optics/taiji.pptx) | [![Joints of a manipulator and parallel gripper](docs/fields/25-arm-structure.png)](docs/fields/25-arm-structure.png) |

The [gallery](docs/studies.md) covers biology, chemistry, environmental science, materials, medicine and engineering. Each of 15 subjects has an annotated structure and a comparison or process. Try `python scripts/gallery.py build --subjects arm --collection --out robot` in the skill directory to extract the two robot figures with captions, editable artwork and project files.

[Quick start](skills/scientific-figure-studio/START_HERE.md#quick-start-in-english) · [Host directories](skills/scientific-figure-studio/references/agent-guide.md) · [16 example requests in Chinese](skills/scientific-figure-studio/references/student-prompts.md) · [Verification](docs/VERIFICATION.md)

## Choose a project installation

For release checks, install the entry above. From the extracted Skill directory, use `python -B scripts/agent_setup.py --agent codex --project "path/to/thesis" --activate --self-test` only in the intended project. Choose the relevant host below. The following steps are for a pinned offline installation with the complete gallery.

1. [Get the v1.4.0 snapshot](https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/archive/refs/tags/v1.4.0.zip) or download the current branch from **Code → Download ZIP**. Take only `skills/scientific-figure-studio` from the extracted tree. Check that `SKILL.md` sits directly in that folder. Old standalone ZIPs do not auto-update.
2. Use the [directory table and vendor links](skills/scientific-figure-studio/references/agent-guide.md) to select one project location for Codex, Claude Code, Gemini CLI, Cursor, OpenCode, GitHub Copilot in VS Code, Qwen Code, TRAE, Qoder CLI or OpenClaw. Copy the folder into that location. An agent with local file access can also run `python scripts/agent_setup.py --agent claude --project "path/to/project"` from the skill folder. Change the host and path. Inspect the preview before adding `--apply`.
3. Refresh skills or start a new session as directed by the host. Supply materials you have permission to use.

> Use scientific-figure-studio to show these four steps in a 150 mm workflow. Prepare the specimen, calibrate the force sensor, run the loading test and analyze errors. Return editable PowerPoint labels and arrows, an SVG and a separate caption. Keep the original sequence.

> Reflow this figure for an 85 mm column. Change the second label to Force calibration and keep all text at least 8 pt. Retain the previous version.

File generation requires local read and write access, command execution and Python 3.10+. Core helpers use the standard library and run offline. A chat-only environment can discuss the design. Access to an agent and model is separate. The ten project paths were tested with isolated file copies and script runs. Login, discovery and automatic triggering have not been tested across all clients. The complete skill and examples are free to download.

## Six single-figure workflows

| Task | Input | Preview and editable file |
| --- | --- | --- |
| Paired center | Two states, three bands and six domains with one or two examples each | [85 mm column](docs/student/taiji-85mm.png) · [PowerPoint](skills/scientific-figure-studio/assets/optics/taiji.pptx) |
| Single center | One main view with two to four families | [Preview](docs/student/orbit.png) · [PowerPoint](skills/scientific-figure-studio/assets/optics/orbit.pptx) |
| Annotated apparatus | One image with 1 to 12 identified landmarks | [Image](docs/student/device.png) · [PowerPoint](skills/scientific-figure-studio/assets/teaching/device.pptx) |
| Sequence | 2 to 8 ordered stages, with optional images | [Image](docs/student/route.png) · [PowerPoint](skills/scientific-figure-studio/assets/teaching/route.pptx) |
| State comparison | Two registered views | [Image](docs/student/pair.png) · [PowerPoint](skills/scientific-figure-studio/assets/teaching/pair.pptx) |
| Plate | 2 to 6 related images with sources and original scale bars | [Image](docs/student/plate.png) · [PowerPoint](skills/scientific-figure-studio/assets/teaching/plate.pptx) |

[![Four illustrated assembly stages of a compliant capacitive sensor](docs/student/route.png)](skills/scientific-figure-studio/assets/teaching/route.pptx)

`paper.py` saves the editable slide, SVG, caption, source plan and layout report together. Raster images remain raster in SVG. After measured proofing with desktop PowerPoint on Windows, `word_figure.py` can place the matching PNG and editable caption in a new Word document. The models are instructional illustrations.

<details>
<summary>Use the Codex installer with a fixed version</summary>

```text
$skill-installer Install https://github.com/ZUNGJYU-dotcom/scientific-figure-studio/tree/v1.4.0/skills/scientific-figure-studio
```

Start a new conversation after installation. Back up local edits before updating any existing copy.

</details>

## Three tactile sensing examples

| From contact to a sensing task | Cues and reference measurements | Sixteen transduction principles |
|:---:|:---:|:---:|
| [![Overview of tactile mechanics, transduction and tasks](docs/gallery/tactile-overview.png)](docs/gallery/tactile-overview.png) | [![Six groups of contact variables and object properties](docs/gallery/tactile-cues.png)](docs/gallery/tactile-cues.png) | [![Four rows of original tactile sensing illustrations](docs/gallery/transducers.png)](docs/gallery/transducers.png) |
| [Overview credits](docs/CREDITS.md#1-tactile-sensing) | [Layout and studies](docs/CREDITS.md#2-tactile-cues) | [Sources by mechanism](docs/CREDITS.md#3-transduction-principles) |

These examples are shared as static illustrations. Several panels in the first figure are licensed excerpts from papers. Keep the [source and license register](docs/CREDITS.md) with the figures. The installable skill includes a separate set of editable examples featuring original models of a compression fixture and a gasketed flow cell.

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

The [MIT license](LICENSE) applies to original code, documentation and original assets. Retain the copyright and license text. Adapted compositions and source studies are credited in the speaker notes. Third-party elements retain the licenses in the [attribution register](docs/CREDITS.md).

## Revisions and local updates

Use `paper.py revise` to produce a new folder with synchronized PPTX, SVG and source labels. Reconcile any hand edits before rebuilding. Check the exported file against its matching plan to verify target placement, direction marks, crops and text. Use the host key for your project instead of `claude` in the example below.

```sh
python scripts/paper.py init taiji --portable --out draft-plan
python scripts/paper.py build draft-plan/figure.json --out first
python scripts/paper.py revise first --width-mm 85 --rename Indented Loaded --out revised
python scripts/studio.py check revised/figure.pptx --project revised/figure.json --strict --require-notes
```

From a new download, preview an update with `python scripts/agent_setup.py --agent claude --project "path/to/thesis" --upgrade`. Append `--apply --self-test` to back up a recognized project installation and test the replacement. The tool stops for custom edits or unknown files.
