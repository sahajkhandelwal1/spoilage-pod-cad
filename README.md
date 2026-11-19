# Food-spoilage sensing pod: concept CAD

A parametric, visual-only CAD model of the pod for Samsung Solve for Tomorrow. One Python source builds
every output, so the STEP file, the interactive viewer, the stills and the bill of materials always agree.

**This is a concept model.** Nothing in it has to work. Dimensions are approximate and taken from
typical real parts. Each part has a one-line purpose you can say out loud if a judge points at it.

## What is in the model

- 105 part types, 174 placed parts, 1,866 bodies, in a DIA 104 x 77 mm pod.
- All 68 parts from the CAD handoff (0.1 to 5.10), plus 37 additions.
- Three tiers, colour-coded in the viewer and stills:
  - **Core** (57, green): what a first buildable prototype needs.
  - **Extended** (34, blue): the full-vision sensing from the handoff.
  - **Frontier** (14, violet): research-grade additions such as the micro-GC column, FAIMS chip,
    Peltier cold trap, Nafion dryer, ethylene absorber loop, mini spectrometer, radar and LoRa.

The handoff's 96 x 46 mm envelope could not hold its own parts list (17 mm tall sensors in a 14 mm
layer), so the pod was grown and the gas layer split into a pneumatics deck and a sensor deck.

Layers, bottom to top: base shell, L0 charging and mounting, mid-frame chassis, L1 power, L2 logic
and AI, L3A pneumatics deck, L3B gas sensing chamber, L4 optical deck, L5 interface, intake ring, top shell.

## Files

| File | Use |
|---|---|
| `out/pod.step` | Assembled solid model. Open in Fusion 360 (File > Open). Components are named and coloured. |
| `out/pod_exploded.step` | Same model with every part already moved to its exploded position. |
| `out/pod.glb` | Mesh for the web viewer, or any glTF viewer. |
| `out/renders/*.png` | Stills: hero, see-through with air path, section, exploded (plain, labelled, tier-coloured, dark), one per layer. |
| `out/BOM.md`, `out/bom.csv` | Bill of materials with tier, size, reference part and purpose. |
| `out/parts.json` | Part data the viewer reads. |

## Viewer

```bash
npm run dev --prefix viewer
```

Then open http://localhost:5173. Drag to orbit, scroll to zoom.

- **Explode slider**: layers separate first, then parts lift off their boards. Play animates it.
- **Materials / Tiers**: realistic colours, or core / extended / frontier colours.
- **Callouts**: leader-line labels for the key parts.
- **See-through shell**, **Section cut**, **Air path** (animated route from intake to exhaust).
- **Layers**: click one to isolate it. **Parts list**: search, click to highlight and read its purpose.
- **Save PNG** saves the current view.

To regenerate every still into `out/renders/`, open http://localhost:5173/?render=all with the dev
server running. Use `?render=hero,exploded` to redo only some.

## Hosted viewer

The viewer is deployed on Vercel at https://spoilage-pod-cad.vercel.app. To publish an updated model,
re-run the export and then deploy from this folder:

```bash
vercel deploy --prod
```

`.vercelignore` controls what is uploaded: the viewer source plus `out/pod.glb` and `out/parts.json`.
The Vercel project is not connected to GitHub on purpose, because `pod.glb` is git-ignored and a
build from the repository alone would fail.

## Rebuilding the model

Needs [uv](https://docs.astral.sh/uv/). The first run installs Python 3.12 and build123d.

```bash
uv run python -m pod.export
```

```bash
uv run python -m pod.checks
```

`pod.export` writes everything in `out/` (about 20 s; add `--quick` to skip the STEP files).
`pod.checks` confirms the handoff parts are all present, nothing sits outside the envelope, and no two
solid parts intersect. It currently reports 0 clashes. Tubes pushed onto barbs and screws in their
inserts overlap on purpose and are excluded; `--all` lists them.

If `uv` complains about a Python interpreter it cannot run, prefix commands with
`UV_PYTHON_PREFERENCE=only-managed`.

## Changing things

| To change | Edit |
|---|---|
| Pod name on the viewer and stills | `POD_NAME` in `pod/params.py` |
| Overall size, layer heights | top of `pod/params.py` |
| Colours and materials | `MATERIALS` in `pod/params.py` |
| Spacing of the exploded view | `GROUPS` in `pod/params.py` |
| Which parts get a callout | `CALLOUTS` in `pod/params.py` |
| A part's position, tier or purpose text | its layer file in `pod/layers/` |

`pod/helpers.py` holds the reusable makers (chips, cans, connectors, tubing, traces, standoffs).
`pod/core.py` is the part registry. `pod/glb.py` writes the mesh file.

## Suggested wording

"Concept model. Core sensing shown in green, extended sensing in blue, research-grade additions in
violet. The core parts alone make a buildable first prototype: metal-oxide array, ammonia, hydrogen
sulfide, CO2, temperature and humidity, blower, microcontroller, battery and display."
