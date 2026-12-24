# Lantern: Algae Air Purifier

<p align="center">
  <img src="images/model.png" alt="Lantern 3D model in Fusion 360" height="420">
  <img src="images/front_and_back.jpg" alt="Front and back views of the 3D model" height="420">
</p>

A design study for a 1.39 m tall air purifier that combines a 41 L living algae column with a HEPA and carbon filter.

The water stands low on the base. The filter, fan, pump and electronics sit in a "crown" on top, carried by two aluminium spines. Any leak runs down into a tray, away from the electronics.

## Key numbers

These are calculated or estimated design values, not measurements. No prototype has been built yet.

| Item | Result |
|---|---|
| Size | 400 × 400 mm footprint, 1385 mm tall |
| Dry weight | 15.6 kg |
| Culture volume | 41 L |
| Tip angle, worst case | 12.1° empty, 16.6° full |
| Same parts with the tank on top | 9.1° full |
| Clean air delivery | about 300 m³/h at full speed |
| Noise at 1 m | 33 dB(A) on low, 59 dB(A) at full speed |
| Algae circulation | one full loop in about 13 s |
| Power | 72 W maximum, from an external 24 V supply |
| Drain and refill | about 9 minutes |

## What is in this repository

| Folder or file | Contents |
|---|---|
| `cad/` | STEP models (assembled and exploded) and a mass report, from Fusion 360 |
| `drawings/` | General arrangement, tank joint, crown joint, flows and electronics, plus assembly and care guides (PDF and PNG) |
| `images/` | Renders, labelled exploded view and labelled section. The room scenes are simple drawn backdrops. |
| `calc/` | Python script for stability, stress, circulation, airflow, noise and power, with its results |
| `parts_list.csv` | 43 parts with specification, material, process and weight |

To run the calculations again (no extra packages needed):

```
python calc/engineering.py
```

## Status

- The 3D model, drawings and calculations are done.
- Still to do: build a prototype, write the firmware and app, and test for leaks, noise and airflow.
- The biggest open risk is the acrylic tube cracking after long contact with the alkaline algae culture. This needs a material test first.
