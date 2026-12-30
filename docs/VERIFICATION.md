# Verification for v1.2.0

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

## Student workflows

The complete installation is the folder containing [SKILL.md](../skills/scientific-figure-studio/SKILL.md). Test the [quick start](../skills/scientific-figure-studio/START_HERE.md) in a new project with the installation outside the output directory.

```sh
python scripts/agent_setup.py
python scripts/paper.py demo --out paper-examples
python scripts/paper.py build paper-examples/route/figure.json --preset single --out narrow-example
python scripts/rename_label.py paper-examples/device/figure.pptx "Clamp" "Jaw" --page 1 --out edited.pptx
```

| Scope | What was verified |
| --- | --- |
| Project folder installation | The ten [documented host locations](../skills/scientific-figure-studio/references/agent-guide.md) were populated in clean project folders with spaces and Chinese characters. Every copy was checked by file digest and ran a three-step example with Python site packages disabled. Repeating a copy left it intact. A modified local file prevented replacement. |
| Four student examples | Each single-slide PowerPoint file was rebuilt and compared at package-part level. The device, route, comparison and plate have 7, 12, 4 and 8 text objects respectively. Each includes speaker notes. |
| Physical sizes | Desktop PowerPoint exported and measured 44 examples with 404 text objects. These covered the four layouts and seven route lengths from 2 to 8 steps, each at 85, 150, 178 and 305 mm. All 44 passed their configured checks. |
| Follow-up request | An isolated trial supplied five Chinese steps and a separate illustration. The trial produced an 85 mm route with 8 pt labels, an annotated figure and a revision with two shorter labels. The three files passed separate desktop measurements of 14 text objects. The source illustration retained its original bytes. |
| Word export | PowerPoint proof files were matched to the input presentations and bitmaps by digest. Microsoft Word opened the four resulting files. Each contained one image measuring 149.98 mm for a 150 mm target and bilingual captions on one page. Tests reject a stale source or an edited proof image. |
| Original Blender teaching models | Eight scenes passed 27 named contact checks and 21 camera target checks. The two cantilever views also test the clamped region against the support. |

Host discovery, permission prompts and model behavior vary. The installation checks do not establish live login or invocation in ten products. No macOS or Linux desktop proof has been claimed. The Python helpers work without an account. A host agent may require one.

A trial marker first landed on the gold electrode adjacent to a dark backing layer. Both are opaque, so a transparency check alone could not distinguish them. After relocation the unmarked source pixel at (685, 699) was dark blue. The device report now includes pixel locations and RGBA samples when Pillow is available on suitable inputs. Use these to inspect an ambiguous point. They cannot establish material identity. For custom pictures, the user still needs to check the visible part against the original. For named teaching examples a camera-specific first-hit map provides an additional check.

## Regression cases

A right-aligned PowerPoint label at 13.5 pt extended about 4.8 slide pixels beyond its text box. Three callouts passed the earlier rectangle check with an 8-pixel offset. Preflight now accounts for the end of a paragraph and flags all three. The repaired presentation passed the measured check. The test suite uses small fixtures in place of private work.

A marker edge could touch a spring turn or a slot while its center fell on transparent space. The revised PNG check rejects both original positions. The corrected coil marker hits the wire. The channel marker now points at the visible gasket wall. A camera-ray test also detects an opaque part in front of the requested target, including a hand knob in front of a screw.

## Python, Blender and the seven original layouts

| Check | Result |
| --- | --- |
| Python 3.12 and 3.13 with Pillow | All 45 tests passed on each interpreter |
| Base Python without site packages | 43 passed. The two optional silhouette tests were skipped |
| Blender 5.3.1 | Nine tests passed. Cases include a missed seat, a visible obstruction and camera rays in orthographic and perspective views |
| Spring and flow-cell scenes | 8 named pair checks in each of 3 fixture states, plus 4 checks on the exploded assembly. All 28 passed |
| Callout targets | All 16 template points hit the expected surface. The example generators also checked 9 landmarks in each fixture state and 8 in the exploded cell |
| Desktop PowerPoint | Opened, saved a separate copy of each single figure and the combined deck, and reopened each copy |
| Collection | 7 pages, 7 notes, 355 drawing objects, 176 text objects matched to PowerPoint measurements, 16 anchors, 1 motion arrow, 3 protected features |
| Collection check | No flagged geometry issues or unsupported elements in the tested collection |
| PDF proof | 7 individually framed pages with bookmarks. Pages 5 and 7 also carry composition credits. All pages rendered and inspected |

A separate trial started from three source renderings and their landmarks. The trial exposed two important cases. A leader can reach the center of a visible gauge and still obscure its pointer. An inlet label can point to the correct fitting while crossing a rear screw. Named protected zones flag both cases. A separate test moved an arrow across the surface of the knob. The silhouette test detected the overlap.

The geometric checks are conservative. They do not recognize the scientific meaning of the pictures. Inspect every output at the target size and verify physical assumptions, artwork permissions and credit lines. The models illustrate the mechanisms. Their dimensions, scale positions and material responses are not experimental measurements.
