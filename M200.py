import sys
import time

# Z-Probing – Detect the z-height of the workpiece with a tool-sensor
# Copyright (C) 2026  Andreas Kircher
# Licensed under the terms described in License.txt

# M200 – Z probing macro for simCNC
# - Touch probe mounted `toolToEdgeZ` mm above the workpiece surface when triggered
# - Sets program Z so that the contact point is Z = +toolToEdgeZ (e.g. +40 mm)
# - The script adjusts the current active work offset
# - Then retracts by `retractAfter` in +Z (away from the workpiece)
# - Safety check: abort if X/Y is too close to machine zero (limit switch side)
# - If the probe is already triggered at the start, abort and ask the user to move Z away
#   until the probe is released
# - Usage: call M200 from G-code or the MDI/console
#
# Example tool probe used during development:
#   https://www.sorotec.de/shop/Tool-Length-Sensor-Sorotec-Small-8mm.html

################################################
# Settings
################################################

probeIndex   = 0      # Touch probe index (Probe 0 in Special IO of simCNC)

fastStroke   = 5.0    # Maximum downward travel for fast probing (mm)
extraStroke  = 3.0    # Additional travel for slow probing (mm)

fastVel      = 300.0  # Feedrate for fast probing (mm/min)
slowVel      = 100.0  # Feedrate for slow probing (mm/min)

retractFine  = 2.0    # Retract distance before fine probing (mm)
delay        = 0.2    # Pause before fine probing (s)

toolToEdgeZ  = 40.0   # Distance tip of tool -> workpiece top when probe triggers (mm) 
retractAfter = 5.0    # Desired retract AFTER setting, in +Z (mm, away from workpiece)

# Safety clearance in machine coordinates to axis end positions X/Y
SAFE_DIST_XY = 2.0    # e.g. 2 mm away from machine zero

################################################
# Safety check before probing
################################################

# Read machine coordinates
machPos = d.getPosition(CoordMode.Machine)
machX   = machPos[Axis.X.value]
machY   = machPos[Axis.Y.value]

# Check if too close to machine zero (limit switch side)
if machX <= SAFE_DIST_XY or machY <= SAFE_DIST_XY:
    err_text = (
        "Abort M200: X or Y is too close to machine zero "
        "(X={:.3f}, Y={:.3f}). Please move a few mm away and try again."
        .format(machX, machY)
    )
    print(err_text)
    msg.err(err_text, "M200 error")
    sys.exit(0)

################################################
# Probe check: is the touch probe already triggered?
################################################

testPos    = d.getPosition(CoordMode.Program)
testTarget = testPos.copy()   # same position, no movement

probeAlreadyOn = False

try:
    # If the probe is already triggered now, executeProbing
    # should immediately return True or raise an exception.
    probeAlreadyOn = d.executeProbing(
        CoordMode.Program, testTarget, probeIndex, slowVel
    )
except SimCncException:
    # If simCNC complains here about probe/limit, treat it as "probe active"
    probeAlreadyOn = True

if probeAlreadyOn:
    err_text = (
        "Abort M200: Touch probe is already triggered.\n"
        "Please move the Z-axis away from the workpiece until the probe is released,\n"
        "then run M200 again."
    )
    print(err_text)
    msg.err(err_text, "M200 error")
    sys.exit(0)

################################################
# Probing sequence
################################################

# 1) Fast probing: max. fastStroke downward (program coordinates)
startPos = d.getPosition(CoordMode.Program)

fastTarget = startPos.copy()
fastTarget[Axis.Z.value] -= fastStroke

if not d.executeProbing(CoordMode.Program, fastTarget, probeIndex, fastVel):
    err_text = (
        "Abort M200: Fast probing failed.\n"
        "The probe did not trigger within {:.1f} mm.\n"
        "Program Z was NOT changed. Check that the probe is below the tool."
        .format(fastStroke)
    )
    print(err_text)
    msg.err(err_text, "M200 error")
    sys.exit(0)

# 2) Retract and slow probing (additional downward travel)
d.moveAxisIncremental(Axis.Z, retractFine, fastVel)
time.sleep(delay)

slowStart = d.getPosition(CoordMode.Program)
slowTarget = slowStart.copy()
slowTarget[Axis.Z.value] -= extraStroke

if not d.executeProbing(CoordMode.Program, slowTarget, probeIndex, slowVel):
    err_text = (
        "Abort M200: Slow probing failed.\n"
        "The probe did not trigger within {:.1f} mm.\n"
        "Program Z was NOT changed."
        .format(extraStroke)
    )
    print(err_text)
    msg.err(err_text, "M200 error")
    sys.exit(0)

# Fine contact position in program coordinates
finePos = d.getProbingPosition(CoordMode.Program)

################################################
# 3) Set program Z so that contact point is Z = +40
################################################

touchZ = finePos[Axis.Z.value]          # previous program Z at contact point

desiredZ_at_contact = toolToEdgeZ       # 40 mm above workpiece top

# Tell the controller: "At the current real position, program Z shall be +40."
d.setAxisProgPosition(Axis.Z, desiredZ_at_contact)

print(
    "Contact point was prog Z = {:.4f}, now set to Z = {:.4f} "
    "(probe 40 mm above workpiece)."
    .format(touchZ, desiredZ_at_contact)
)

################################################
# 4) Retract away from workpiece by retractAfter in +Z
################################################

retractDist = retractAfter  # e.g. 5.0 mm

if retractDist != 0:
    d.moveAxisIncremental(Axis.Z, retractDist, fastVel)
    print("Retracted by {:.3f} mm.".format(retractDist))
else:
    print("No move to retract.")

# Debug output
progPosAfter = d.getPosition(CoordMode.Program)
print(
    "After M200: current program Z = {:.4f} "
    "(expected approx. +{:.1f} mm above workpiece)."
    .format(progPosAfter[Axis.Z.value], toolToEdgeZ + retractAfter)
)
