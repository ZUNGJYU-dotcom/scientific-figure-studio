# Verification for v1.1.0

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
python scripts/studio.py proof demo-files/collection.pptx --project assets/example/project.json --silhouettes --require-notes --width 1440 --out proof
```

For the independent model checks, follow [the Blender commands](../skills/scientific-figure-studio/references/geometry.md) and run the gauge plan on the additional `rig` view for the intermediate position.

## New regression cases

A right-aligned PowerPoint label at 13.5 pt extended about 4.8 slide pixels beyond its text box. Three callouts passed the earlier rectangle check with an 8-pixel offset. Preflight now accounts for the end of a paragraph and flags all three. The repaired presentation passed the measured check. The test suite uses small fixtures in place of private work.

A marker edge could touch a spring turn or a slot while its center fell on transparent space. The revised PNG check rejects both original positions. The corrected coil marker hits the wire. The channel marker now points at the visible gasket wall. A camera-ray test also detects an opaque part in front of the requested target, including a hand knob in front of a screw.

## Release checks

| Check | Result |
| --- | --- |
| Python 3.12 and 3.13 with Pillow | All 34 tests passed on each interpreter |
| Base Python without site packages | 32 passed. The two optional silhouette tests were skipped |
| Blender 5.3.1 | Nine tests passed. Cases include a missed seat, a visible obstruction and camera rays in orthographic and perspective views |
| Scene examples | 8 named pair checks in each of 3 fixture states, plus 4 checks on the exploded assembly. All 28 passed |
| Callout targets | All 16 template points hit the expected surface. The example generators also checked 9 landmarks in each fixture state and 8 in the exploded cell |
| Desktop PowerPoint | Opened, saved a separate copy of each single figure and the combined deck, and reopened each copy |
| Collection | 7 pages, 7 notes, 355 drawing objects, 176 text objects matched to PowerPoint measurements, 16 anchors, 1 motion arrow, 3 protected features |
| Collection check | No flagged geometry issues or unsupported elements in the tested collection |
| PDF proof | 7 individually framed pages with bookmarks. Pages 5 and 7 also carry composition credits. All pages rendered and inspected |

A separate trial started from three source renderings and their landmarks. The trial exposed two important cases. A leader can reach the center of a visible gauge and still obscure its pointer. An inlet label can point to the correct fitting while crossing a rear screw. Named protected zones flag both cases. A separate test moved an arrow across the surface of the knob. The silhouette test detected the overlap.

The geometric checks are conservative. They do not recognize the scientific meaning of the pictures. Inspect every output at the target size and verify physical assumptions, artwork permissions and credit lines. The models illustrate the mechanisms. Their dimensions, scale positions and material responses are not experimental measurements.
