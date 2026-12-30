# Drawing a scientific schematic

Choose a composition by the relationships that must survive reduction. A load path needs physical continuity. A taxonomy needs comparable categories. An assembly needs alignment. A process needs a defensible order.

## Study the reference before drawing

1. Read the original caption and identify the purpose of every panel. Verify the printed figure number in context. Image-file suffixes and PDF page numbers can mislead.
2. Mark an empty page with the locations of the subject, examples, labels, key and outer margins. Record their relative widths. Note which parts depend on radius, angle, camera or scale.
3. Map each old role to a new scientific role. For a tactile overview, a possible sequence is contact mechanics, transduction and the task. For a materials paper it could be fabrication, structure and function. Drop any relationship unsupported by the new topic.
4. Build the framework in PowerPoint. Keep each sector, component or stage grouped. Place low-detail silhouettes temporarily to balance visual mass. Substitute original renders or approved figures. Check a proof at intended size before polishing color.
5. Attribute any adapted layout in the source record. Figures reproduced inside a new composition need their own attribution. See [provenance.md](provenance.md).

## Seven working arrangements

### An operating principle in two states

Choose `pair` when the claim depends on a change visible at the same scale. Put the reference at left. Lock the camera, framing, light, fixed supports and component colors. Check corresponding fixed landmarks by comparing coordinates. If a view is cropped, apply the same physical crop to the other view. Use the same crop margins in normalized image coordinates on equally framed images.

Draw a single arrow for the changed input. End its shaft in free space with a visible gap to the part. Use dot-ended lines for identity. Position the center of the dot on a visible face of the part. For a thin coil or the edge of an opening, inspect the dot center after moving or cropping the picture. A view of the same fixture can answer a different question from its partner. In the example, the left panel locates the sensor, and the right panel locates the parts that descend. Keep the functional change identifiable without a paragraph.

### An exploded view or apparatus drawing

Use `assembly` for one large view. Trace the order of interfaces from the support up to the actuator or contact layer. Explode along a real insertion axis. Match holes to shanks, ports to channels and windows to the viewing path. Shorten registration lines at the nearest surfaces. Show long fasteners at a separate height only if that order is plausible. Put one leader per named part wherever possible.

The flow-cell example illustrates a gasket opening and two ports. A rendering of the channel alone cannot establish flow uniformity, pressure rating or sealing. Label the part the reader can actually see.

### A technical route

Use `route` when order matters. Each panel depicts a change to the previous state. Name the stage or component above the view and put a short action below. Keep unchanged geometry in register. Arrows indicate order. A feedback loop, branching protocol or simultaneous operation needs an explicitly redrawn path. Avoid a false sequence.

### Two kinds of radial figure

- **Function wheel** (`wheel`). Give the center a whole assembly. Six sectors name functions. Each outer illustration identifies one part and each short explanation specifies its role. Keep labels outside the part silhouettes. Use equal area only for a non-quantitative grouping.
- **Layered overview** (`atlas`). Reserve the center for the phenomenon. Give the inner ring three related processes. Divide the next ring into six categories, each with two examples. Match the hue of a process to two adjacent domains. Use equal illustration height where silhouettes permit. Keep the outer perimeter quiet. The template adapts the composition of [Wang et al., Fig. 1](https://doi.org/10.1007/s40820-023-01013-9).

An arrowed ring can imply a cycle. Use it only if that reading is appropriate, explain a reading order in the caption, or convert the arrows to plain sectors. Do not suggest quantities using sector areas.

### Taxonomy and illustrated comparison

Use `taxonomy` for six groups of short terms attached to a two-class center. The first four groups attach to the upper half and the last two to the lower half. The letters a–f connect the terms to sectors. A compact key can explain independent checks, instruments or design rules. The composition adapts [Yuan et al., Fig. 1](https://doi.org/10.1002/advs.202514499).

Use `catalog` to compare four families of four mechanisms. Set one explicit criterion per row. For each entry use an English name, a physically recognizable miniature and a short label for the actual observable or action. Keep the same viewing angle and surface colors for equivalent parts. If scales vary, say so in the caption. Keep row labels and reading order legible in grayscale. A four-by-four plate should remain readable as individual cells after reduction.

## Drawing conventions

- Reserve dark ink for type and leaders. Give one accent each to moving parts, the active interface and the readout. Reuse colors by meaning. Preserve contrast in grayscale through words, outline, position and shape.
- Use real geometry where layer thickness, openings, clearance, optical paths or occlusion matter. A bevel should distinguish edges without changing a functional gap. Reduce reflections that resemble contacts or signal paths.
- For an optical system, label illumination, interaction region, return or transmission path and actual detector. Distinguish an observed intensity, a wavelength change and an inferred load. Do not turn a contact location into a physical detector, or a conceptual mapping into a measured calibration.
- In a multidisciplinary figure, define one referent for each arrow style. Put the input nearest its entry point. Reserve arrowheads for order, direction or flow and dots for part names. Where two signals share a path, distinguish them by labelled direction or different line styles.
- Fit a coherent label rather than a sentence. Put qualifiers in the caption. If a label collides, first shorten it, then switch sides, stagger the rail or reframe the image. A name that fits on a monitor can disappear in print. Measure the actual line start against the rendered text. For a right-aligned label, reserve about one third of an em past the nominal end, plus half the stroke, the reading gap and a small rounding margin.

## Judge size in the final medium

Use the venue's current instructions if known. Measure the illustration width in the actual layout after cropping. For an original slide width of `W` inches and a placed width of `w` inches, a `p` point label prints at `p × w / W` points. A 15-inch wide slide placed at 7.5 inches halves the lettering size. Increase the label size or simplify a figure that cannot meet the venue's minimum. Check native line thickness after the same reduction.

For a thesis defense, show one message at a time and put secondary detail into a separate view. For a paper, examine the figure at printed size and then zoom into callout endpoints. Preserve the original PPTX and any 3D source. Deliver a clean export without the editor interface. Exported PDF pages may still contain rasterized renderings.
