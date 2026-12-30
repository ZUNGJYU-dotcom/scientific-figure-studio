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
| `anchor-off-object` | Recheck the target coordinates, framing and crop. For a deliberately open feature, check that the marker touches a visible boundary |
| `text-width`, `rotated-text-overflow` | Shorten the phrase or enlarge the reserved space. Check the font on the target computer |
| `off-canvas` | Inspect the outermost group and any nested scaling or rotation |
| `incomplete-metrics` | Rerender from the exact file and check unsupported or renamed objects |
| `broken-link`, `missing-notes`, `blank-notes` | Repair the presentation source, replace the missing record or rebuild the notes |

The default checker transforms rectangles through nested groups, rotation and flips. It tests line segments, approximates curves and compares reserved text, image and graphic-frame extents. Transparent whitespace makes some checks conservative. Preset edges and complex shapes are approximations. Filled interiors, invisible overlaps in raster images, arrowhead outlines, text embedded in photos, masters and every Office effect are outside full coverage. Check the `review` list, visible output and the counts. A successful structural check does not verify a citation or the identity of the part a leader touches.

## 3. Real font and export proof

On Windows with desktop PowerPoint, save a closed local copy with a unique name. The exporter opens it read-only and rejects embedded active objects or externally linked media. Use it with trusted schematic files. It exports a PNG per page and a PDF unless `-SkipPdf` is supplied. Output is written to a new folder.

```powershell
.\scripts\office_proof.ps1 -InputFile .\figures\collection.pptx -OutputFolder .\proof -Width 2200
python scripts/studio.py check figures/collection.pptx --metrics proof/metrics.json --project work/project.json --strict --require-notes --silhouettes --out measured.json
```

The file hash must match. The metrics include slide number, shape ID, measured extent and rotation without the label text. PowerPoint points are converted to logical pixels at 96 per inch. Unrotated measured bounds can enlarge the reserved box. For rotated text, the oriented shape is preserved and excess beyond its outer bounds is reported separately. The output PNG width is independent of these units.

Reopen the file and inspect each proof at intended print or projection size. Compare repeated states, labels and notes. Check that arrows point to the correct feature, the transparent background is intact, and the PDF crop leaves all strokes and letters visible. Confirm the target editor before claiming cross-editor compatibility.
