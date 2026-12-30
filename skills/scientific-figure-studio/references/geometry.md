# Checking the drawing and the model

Run three different checks. A clear joint in the model can disappear behind another part in the camera. A readable render can acquire a bad label when placed in PowerPoint.

## 1. Model and camera

Run Blender from a terminal as a fresh background process. Example commands expect `blender` on PATH and start from the skill directory. Use absolute paths for work outside it. Use an empty output folder for each render and a new report filename. Only open trusted scene files.

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/spring_scene.py -- --out rig --views reference compressed --blend --proof-views --width 1440 --samples 64
blender --background --factory-startup --disable-autoexec rig/reference.blend --python-exit-code 1 --python scripts/mesh_check.py -- --plan assets/checks/gauge.json --out initial.json
blender --background --factory-startup --disable-autoexec rig/compressed.blend --python-exit-code 1 --python scripts/mesh_check.py -- --plan assets/checks/gauge.json --out loaded.json
```

```sh
blender --background --factory-startup --disable-autoexec --python-exit-code 1 --python scripts/flow_cell.py -- --out cell --views exploded stage1 stage2 stage3 stage4 --blend --width 1440 --samples 64
blender --background --factory-startup --disable-autoexec cell/exploded.blend --python-exit-code 1 --python scripts/mesh_check.py -- --plan assets/checks/layers.json --out layers.json
```

The two scene scripts were tested with Blender 5.3. CPU rendering is the default. Lower sample counts are useful for proofs. Use `--blend` to save editable models. Omitting `--views` renders all available views, including components. Each main PNG has a JSON sidecar. When landmarks exist, their normalized coordinates map to `at` in the project file. Check visibility. A center projected from a model can lie behind another object. Use the visible upper rim for the indicator callout. The spring model exports `indicator` for that landmark and `dial_pivot` for the pointer axis. Keep the pointer clear.

### Check which part is visible at a callout

A dot may touch the drawing yet name the wrong part. Use named targets for precise callouts in a trusted Blender scene. The sample plans below refer to the two fixture views and the exploded cell. Run them after generating the three source scenes above.

```sh
blender --background --factory-startup --disable-autoexec rig/reference.blend --python-exit-code 1 --python scripts/mesh_check.py -- --plan assets/checks/targets-reference.json --out reference-labels.json
blender --background --factory-startup --disable-autoexec rig/compressed.blend --python-exit-code 1 --python scripts/mesh_check.py -- --plan assets/checks/targets-compressed.json --out compressed-labels.json
blender --background --factory-startup --disable-autoexec cell/exploded.blend --python-exit-code 1 --python scripts/mesh_check.py -- --plan assets/checks/targets-exploded.json --out cell-labels.json
```

A plan can contain `targets`, `pairs` or both. Give each target a descriptive name, its location in the full source image measured from the top left, and the exact Blender object names that can legitimately receive that callout.

```json
{
  "targets": [
    {"name": "Coil", "at": [0.392788, 0.645565], "objects": ["Spring"]},
    {"name": "Platen", "at": [0.504, 0.518], "objects": ["Moving platen"]}
  ]
}
```

For every sampled frame a camera ray reports the first evaluated surface. A miss or a different object fails the check. Recalculate the target after changing the camera, pose, crop or render aspect ratio. Copy coordinates from the final project and verify object names against the actual scene. The supplied scene scripts also check their own projected landmarks and save the hits under `target_checks` in each labelled view's JSON sidecar.

Use a full-frame orthographic or perspective camera with no render border. This is a geometric check on evaluated meshes and converted curves, text and surfaces. A transparent cover still counts as a surface. Instances, material transparency, collection exclusions, render-specific modifiers and compositing can change the apparent front surface. Check the actual rendering, especially at thin edges, transparent interfaces, holes and coincident faces.

### Define physical relationships

List the pairs that must remain apart, those that must touch and those that must not obscure one another. Select the relevant object names in the user's own scene. Copy one of the [plans](../assets/checks/gauge.json) into the project. Include the two end states, closest approach and intermediate frames when motion matters.

```json
{
  "frames": [1, 12, 24],
  "pairs": [
    {"a": "Crosshead", "b": "Dial", "rule": "gap", "axis": "x", "min": 0.2,
     "projection": {"axis": "x", "min": 0.01}},
    {"a": "Contact land", "b": "Probe ball", "rule": "touch", "axis": "z", "tolerance": 0.0001},
    {"a": "Guide rod", "b": "Dial", "rule": "clear"}
  ]
}
```

- `gap` uses world-axis coordinates in Blender scene units. The gap is the minimum coordinate of B minus the maximum of A. Put the lower object first. A negative value means the intervals overlap or were supplied in reverse order. Choose the threshold from the intended geometry.
- `touch` uses the same ordering and requires the opposing limits to coincide within the specified tolerance. A closest vertex-to-face witness must also lie within tolerance. This catches a ball beside its seat at the right height. Curved or edge-only interfaces may require a refined mesh or a separate section check.
- `clear` uses world bounding boxes and, when they overlap, a triangle intersection test. An object inside another closed solid may never cross a surface. Nested or interleaved boxes without detected surface contact are flagged for inspection.
- `projection` compares the x or y intervals of projected vertices in the active camera. Here 0.01 means 1% of the image dimension. This is a conservative test for parts that must read separately. It does not measure visible surface area. For overlapping silhouettes that are intentional, inspect the actual render and a second angle.
- Omit `frames` for a static view. Checks operate on evaluated meshes of the named objects at the sampled frames. Inspect joints not listed in the plan separately. These checks cannot certify continuous motion, spring stress, dimensional accuracy, manufacturing tolerance or mechanical safety.

The example top beam stays clear of the dial. A real bracket connects the housing to the stationary structure behind it. The moving probe ball remains on the contact land. The dial indicates displacement, while force is sensed at the base. Inspect the head of the screw, the probe stroke, the top and bottom spring contacts and the load path from the side. Changing camera angle alone cannot correct a physical intersection.

## 2. Native PowerPoint geometry

```sh
python scripts/studio.py check figures/collection.pptx --strict --require-notes --out geometry.json
python scripts/studio.py check figures/collection.pptx --project work/project.json --strict --require-notes --silhouettes --out artwork.json
```

The `--project` argument adds checks against the [protected regions](project.md) in the corresponding project. Keep the number of protected zones in the report with the proof. Omit this argument for an unrelated deck. The second command requires Pillow in the current Python environment. The optional check reads PNG opacity directly and makes no changes to the image. It uses the native object names `Picture 1`, `Anchor 1-1` and `Motion 1` and their numbered equivalents in the pair and assembly layouts. If these names have been changed, verify the counts and trace the marks manually. Other layouts may have no eligible marks.

| Finding | Appropriate response |
| --- | --- |
| `text-picture`, `text-text`, `text-object` | Move the whole label out of the reserved rectangle. Transparent picture margins also count |
| `picture-picture` | Verify registration and depth. Separate pictures that should be read independently |
| `protected-feature` | A label, leader or marker obscures a named region. Move the callout to the casing or route it past the protected area |
| `line-text`, `edge-text` | Move the line or the label. Include the stroke width and the label's reading direction |
| `crossed-leaders` | Preserve the vertical order of targets. Swap sides or change the view if two paths still collide |
| `motion-on-object` | Leave a visible gap between the arrow and the silhouette. Confirm its direction at the point of application |
| `anchor-center-clear` | The edge of the marker touches the artwork while its center falls in transparent space. Move the center onto the actual wire, rim or channel wall |
| `anchor-off-object` | Recheck the target coordinates, framing and crop. For a deliberately open feature, check that the marker touches a visible boundary |
| `text-width`, `rotated-text-overflow` | Shorten the phrase or enlarge the reserved space. Check the font on the target computer |
| `off-canvas` | Inspect the outermost group and any nested scaling or rotation |
| `incomplete-metrics` | Rerender from the exact file and check unsupported or renamed objects |
| `broken-link`, `missing-notes`, `blank-notes` | Repair the presentation source, replace the missing record or rebuild the notes |

The static check reserves one third of an em beyond the end of a right-aligned text box when its font size is available. It works in slide pixels at 96 per inch before group scaling. The callout builder also accounts for half the stroke, the requested reading gap and rounding. The built-in minimum is 14 slide pixels. Real PowerPoint text measurements replace the estimate for their matching labels.

The default checker transforms rectangles through nested groups, rotation and flips. It tests line segments, approximates curves and compares reserved text, image and graphic-frame extents. Transparent whitespace makes some checks conservative. Preset edges and complex shapes are approximations. Filled interiors, invisible overlaps in raster images, arrowhead outlines, text embedded in photos, masters and every Office effect are outside full coverage. Check the `review` list, visible output and the counts. A successful structural check does not verify a citation or the identity of the part a leader touches.

### Check a revised single figure

```sh
python scripts/studio.py check draft/figure.pptx --project draft/figure.json --strict --require-notes
```

Both `check` and `proof` accept a `paper.py` single-figure plan, or a `studio.py` project. Supply the matching source and associated image files. Without a plan the checker can still follow visible Studio sets named `Leader label 1-1`, `Leader 1-1`, `Anchor 1-1` and `Picture 1`. It cannot infer a missing set if all three parts were deleted, or confirm the scientific meaning of unlabeled pixels.

| Finding | What to inspect |
| --- | --- |
| `incomplete-callout`, `invalid-callout` | A named part was hidden, removed, renamed or duplicated. Restore the complete set. |
| `disconnected-anchor`, `broken-leader`, `disconnected-label` | Check the leader endpoints against the dot center and the matching text row. |
| `overlapping-anchors`, `leader-through-anchor` | Separate adjacent targets without moving them away from their correct surfaces. |
| `anchor-drift`, `landmark-cropped` | Recheck the target in the uncropped image. A drift above 0.75 slide pixels is reported. |
| `callout-text-mismatch`, `paper-text-mismatch` | Reconcile the edited wording with the source plan. |
| `paper-size-mismatch`, `stretched-picture`, `paper-crop-changed` | Inspect the print width, aspect ratio and scale bars. |
| `wrong-sector`, `picture-crosses-sector`, `missing-sector` | Recheck the center halves, the curved divider and the associated inset. Keep each illustration in its intended region. |
| `paper-picture-count`, `paper-picture-mismatch` | Check for missing art, a replacement or Office recompression. With Pillow, small PNGs with identical RGBA pixels may pass even if the PNG encoding differs. |

The `path_checks` count covers named image-local trajectories, including lines without arrowheads. A moved start or end is reported as `direction-drift`. A missing arrow produces `incomplete-path`. Inspect `disconnected-arrowhead` and `path-cropped` at print size. The plan defines the intended direction. The checker cannot validate the underlying scientific premise.

For axial contact in Blender, a vertex against the opposite surface is one possible witness. If two flat strips cross without a vertex on the opposing face, the checker also compares their projected support edges and interpolated heights. Very complex meshes can exceed the edge comparison budget. Investigate any unresolved contact in the actual model.

Counts in `callouts` describe inspected trios and planned landmark matches. Review all findings. The named checks do not certify an arbitrary presentation or establish physical contact in a flat photograph.

## 3. Real font and export proof

On Windows with desktop PowerPoint, save a closed local copy with a unique name. The shortest path to a measured proof is this command.

```powershell
python scripts/studio.py proof figures/collection.pptx --project work/project.json --out proof --width 2200 --require-notes --silhouettes
```

Check `proof/report.json` for complete text metrics, the expected object counts and an accepted result. The command prefers an installed PowerShell 7, falls back to Windows PowerShell and respects the host execution policy. If Office is unavailable or the policy prevents execution, inspect a manual export and disclose the missing measurements. A regular `check` or `build` never starts Office.

For separate export and inspection, use the two commands below and choose a fresh folder. The exporter opens it read-only and rejects embedded active objects or externally linked media. Use it with trusted schematic files. It exports a PNG per page and a PDF unless `-SkipPdf` is supplied. Output is written to a new folder.

```powershell
.\scripts\office_proof.ps1 -InputFile .\figures\collection.pptx -OutputFolder .\proof -Width 2200
python scripts/studio.py check figures/collection.pptx --metrics proof/metrics.json --project work/project.json --strict --require-notes --silhouettes --out measured.json
```

The file hash must match. The metrics include slide number, shape ID, measured extent and rotation without the label text. PowerPoint points are converted to logical pixels at 96 per inch. Unrotated measured bounds can enlarge the reserved box. For rotated text, the oriented shape is preserved and excess beyond its outer bounds is reported separately. The output PNG width is independent of these units.

Reopen the file and inspect each proof at intended print or projection size. Compare repeated states, labels and notes. Check that arrows point to the correct feature, the transparent background is intact, and the PDF crop leaves all strokes and letters visible. Confirm the target editor before claiming cross-editor compatibility.
