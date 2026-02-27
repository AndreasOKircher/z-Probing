# Z-Probing Macro for simCNC

This repository contains a Python macro for **simCNC** that automates Z probing with a fixed-height tool probe.

The macro is intended to be used as `M200` from the simCNC MDI console or assigned to a button in simCNC screen.

---

## Overview

The script performs a two-stage probing routine with safety checks:

- **Safety checks**
  - Aborts if X or Y (in *machine coordinates*) is too close to machine zero (limit switch side).
  - Aborts if the touch probe is already triggered at the start (no motion is executed in this case).

- **Probing sequence**
  - Fast Z probing downwards up to a limited travel (`fastStroke`).
  - Small retract and a slower, more precise probing pass (`extraStroke`).
  - Reads the final contact position in *program coordinates*.

- **Z zeroing and retract**
  - Assumes the touch probe triggers at a known distance `toolToEdgeZ` above the workpiece surface.
  - Sets **program Z** so that the contact point is at `Z = +toolToEdgeZ` (e.g. `+40 mm`).
  - Then retracts by `retractAfter` in **+Z** (away from the workpiece), so the final position is
    `toolToEdgeZ + retractAfter` above the workpiece surface.
  - Sets **program Z** in the **currently active work offset** so that the contact point is at
    `Z = +toolToEdgeZ` (e.g. `+40 mm`).
  - Pullback distance `retractAfter` let you safely remove the probe

This matches a common CAM convention:

- `Z = 0` at the **workpiece top** (work offset, e.g. G54).
- Positive Z = tool in the air above the workpiece.
- Negative Z = tool inside the material.

---

## Files

- `M200.py`  
  The simCNC Python script implementing the probing macro.

- `Ressources/Probing.png`  
  Photo of the spindle and tool sensor setup used during development.

![Probing on CNC milling machine](Ressources/Probing.png)


## Usage

### 1. Check that `M200` is free

simCNC maps Python scripts to M-codes by filename. Before using this macro, verify in simCNC that:

- There is **no other script** already assigned to `M200`.  
- If `M200` is occupied, either:
  - Rename this script and use a different M-code, or
  - Reassign/remove the existing `M200` mapping.

### 2. Install the script

Copy `M200.py` into your simCNC profile’s `scripts` folder, e.g.:

```text
C:\Program Files\simCNC\profiles\<YourProfile>\scripts\M200.py
```

After copying, restart simCNC or reload scripts if needed.

### 3. Assing probe in simCNC
- Assign the probe in simCNC 
  - Configuration →  Module →  IO Signals (incl. NO or NC)
- The script assumes currenly Probe 0


### 4. Running the macro

- Move X/Y above the tool probe (manual).
- Move Z in reach of `faststroke` above the probe (the tool distance to the sensor)
- Ensure:
  - X and Y are **not** at their machine zero / limit positions.
  - The probe is **not** already triggered.
- Run `M200`:
  - From the MDI/console: `M200`
  - Or create and assign a "button" in simCNC and assign this macro.
> Note: The macro always adjusts Z in the **currently active work offset**
> (e.g. G54, G55, …). Select the work offset you want to probe before
> running `M200`. You can confirm which offset has been changed in simCNC
> by checking the **Offsets** tab (G54/G55/… values).

### 5. After M200

- The macro:
  - Probes down (fast + slow),
  - Sets program Z so the contact point is at `Z = toolToEdgeZ`,
  - Retracts by `retractAfter` in +Z.
- At the end, the tool is `toolToEdgeZ + retractAfter` mm above the workpiece surface in program Z coordinates.
- Remove the probe sensor
- A subsequent move to `Z0` should bring the tool tip exactly to the workpiece top.

---

## Configuration

The main parameters are defined at the top of `M200.py`:

```python
probeIndex   = 0      # Touch probe index (Probe 0 in Configuration | Module | IO Signals)

fastStroke   = 5.0    # Maximum downward travel for fast probing (mm)
extraStroke  = 3.0    # Additional travel for slow probing (mm)

fastVel      = 300.0  # Feedrate for fast probing (mm/min)
slowVel      = 100.0  # Feedrate for slow probing (mm/min)

retractFine  = 2.0    # Retract distance before fine probing (mm)
delay        = 0.2    # Pause before fine probing (s)

toolToEdgeZ  = 40.0   # Distance tool tip -> workpiece top when probe triggers (mm)
retractAfter = 5.0    # Retract AFTER setting, in +Z (mm)

SAFE_DIST_XY = 2.0    # Safety distance from machine zero in X/Y (machine coords)
```

Adjust these values to match your machine and probe:

- **`toolToEdgeZ`** must match the physical height of your probe: distance from the point where the tool tip touches the probe to the workpiece surface when the probe triggers.
- **`retractAfter`** controls how far above the contact point the tool ends up, so you can safely remove the probe.
- **`SAFE_DIST_XY`** is a simple guard to avoid probing while an axis is near its machine limit.

---

## Check that M200 is not already assigned

simCNC maps Python scripts to M‑codes by filename. Before using this macro, verify in simCNC that:

- No other script is already assigned to **M200**
- If M200 is already used:
  - Rename this script and use a different M‑code

Cross check in simCNC and look for existing M-codes:  
Macro → Show Script Editor → File → Open
or open the folder :
```text
C:\Program Files\simCNC\profiles\<YourProfile>\scripts\
```
---

## Requirements

- simCNC with Python scripting enabled.  
- `d`, `Axis`, `CoordMode`, `SimCncException`, and `msg` are provided by the simCNC scripting environment (they are not defined in this repository).

The macro was developed and tested with:

- simCNC + CSMIO hardware

---

### Probe hardware used during development

This macro was developed and tested using a fixed‑height touch probe similar to this model:

**Sorotec Tool Length Sensor (Small, 8 mm)**  
https://www.sorotec.de/shop/Tool-Length-Sensor-Sorotec-Small-8mm.html

Any similar normally‑closed (NC) or normally‑open (NO) tool probe with a defined trigger height can be used, as long as the value of `toolToEdgeZ` is set correctly and the Probe 0 is assigned accordingly (NC or NO).

---
## Safety

- **Always** verify behavior in the air before probing near real hardware.
- Make sure machine limits, soft limits, and probe wiring are configured correctly in simCNC.
- Adapt `SAFE_DIST_XY`, `fastStroke`, and feedrates to your machine’s travel and speed limits.

Use at your own risk.


## License

This project is licensed under the terms described in `License.txt`.

**Copyright (C) 2026  Andreas Kircher**

All rights reserved unless otherwise stated in the license file.
