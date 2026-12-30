# Verification for v1.0.0

The example collection was built from [the included project](../skills/scientific-figure-studio/assets/example/project.json). It uses original renderings of a spring compression fixture and a gasketed flow cell. The three separate tactile sensing pictures in the README have their own [credit register](CREDITS.md).

## Reproduce the checks

Run from a fresh repository checkout. The Python suite uses temporary folders. Pillow enables the additional transparent-picture test. The Blender suite creates disposable in-memory objects in a fresh background process.

```sh
python -B -m unittest discover -s tests -v
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python tests/blender_cases.py
```

From inside the skill, create a fresh collection, render a proof in PowerPoint and compare the measured text with the editable geometry. The following example uses Windows PowerShell, desktop PowerPoint, Python and Pillow.

```powershell
cd skills/scientific-figure-studio
python scripts/studio.py demo --out demo-files --collection --silhouettes
.\scripts\office_proof.ps1 -InputFile .\demo-files\collection.pptx -OutputFolder .\proof -Width 1440
python scripts/studio.py check demo-files/collection.pptx --project assets/example/project.json --metrics proof/metrics.json --silhouettes --strict --require-notes --out measured.json
```

For the independent model checks, follow [the Blender commands](../skills/scientific-figure-studio/references/geometry.md) and run the gauge plan on the additional `rig` view for the intermediate position.

## Release checks

| Check | Result |
| --- | --- |
| Python 3.12 and 3.13 with Pillow | All 24 tests passed on each interpreter |
| Base Python without site packages | 23 passed. The optional silhouette test was skipped |
| Blender 5.3.1 | Six geometry tests passed, including interference, a missed seat, projection overlap, containment and sampled motion |
| Scene examples | 8 named pair checks in each of 3 fixture states, plus 4 checks on the exploded assembly. All 28 passed |
| Desktop PowerPoint | Opened, saved a separate copy of each single figure and the combined deck, and reopened each copy |
| Collection | 7 pages, 7 notes, 355 drawing objects, 176 text objects matched to PowerPoint measurements, 16 anchors, 1 motion arrow, 3 protected features |
| Collection check | No flagged geometry issues or unsupported elements in the tested collection |
| PDF proof | 7 individually framed pages with bookmarks. Pages 5 and 7 also carry composition credits. All pages rendered and inspected |

A separate trial started from three source renderings and their landmarks. The trial exposed two important cases. A leader can reach the center of a visible gauge and still obscure its pointer. An inlet label can point to the correct fitting while crossing a rear screw. Named protected zones flag both cases. A separate test moved an arrow across the surface of the knob. The silhouette test detected the overlap.

The geometric checks are conservative. They do not recognize the scientific meaning of the pictures. Inspect every output at the target size and verify physical assumptions, artwork permissions and credit lines. The models illustrate the mechanisms. Their dimensions, scale positions and material responses are not experimental measurements.
