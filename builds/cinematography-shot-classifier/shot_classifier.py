"""
Standalone Python reimplementation of the virtual-camera recognition mechanism
in p10node/scene's src/engine/rig.ts (the "Pure maths for the virtual camera").

Not a port of rig.ts's full file (which also drives a three.js stage, handheld
shake, Catmull-Rom splines, and a shot-timeline state machine, none of which
this module touches) -- this extracts only the one generalizable, framework-free
mechanism the source itself keeps framework-free: given a camera's position
(distance, height), aim (pitch), roll and focal length relative to a 1.75m-tall
subject standing at the origin, deterministically name the shot size, camera
angle and lens class a cinematographer would call that framing.

All thresholds, the 36x20.25mm full-frame/16:9 sensor constant, and the
vfov/distFor/lensFor/frameHeightAt optics formulas are reproduced exactly as
read from the real source (clone of https://github.com/p10node/scene, file
src/engine/rig.ts, package.json version 1.1.0) -- this file does not invent
or adjust any boundary value.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

# Full-frame sensor height in mm, with a 16:9 gate (36 x 20.25mm) -- same
# constant rig.ts names SENSOR_H.
SENSOR_H = 20.25

# Chest height of the 1.75m-tall reference subject -- rig.ts's BODY.chest.
SUBJECT_CHEST_HEIGHT = 1.30


def vfov(lens_mm: float) -> float:
    """Vertical angle of view, in degrees, for a given focal length."""
    return math.degrees(2 * math.atan(SENSOR_H / (2 * lens_mm)))


def dist_for(frame_height_m: float, lens_mm: float) -> float:
    """Distance at which the frame is `frame_height_m` tall at the subject."""
    return (frame_height_m * lens_mm) / SENSOR_H


def lens_for(frame_height_m: float, dist_m: float) -> float:
    """Focal length for a frame `frame_height_m` tall at distance `dist_m`."""
    return (SENSOR_H * dist_m) / frame_height_m


def frame_height_at(dist_m: float, lens_mm: float) -> float:
    """Frame height, in metres, at distance `dist_m` with focal length `lens_mm`."""
    return (dist_m * SENSOR_H) / lens_mm


@dataclass(frozen=True)
class Reading:
    dist: float
    frame_h: float
    pitch: float
    cam_y: float
    roll: float
    size: str
    angle: str
    lens_class: str
    dutch: bool


def classify_size(frame_h: float) -> str:
    """Shot-size ladder, read verbatim from rig.ts's read(). Strictly
    decreasing thresholds; the chain is exhaustive (no gap, no overlap)."""
    if frame_h > 11:
        return "extreme-wide-shot"
    if frame_h > 3.6:
        return "wide-shot"
    if frame_h > 1.75:
        return "full-shot"
    if frame_h > 1.3:
        return "medium-wide-shot"
    if frame_h > 1.02:
        return "cowboy-shot"
    if frame_h > 0.7:
        return "medium-shot"
    if frame_h > 0.47:
        return "medium-close-up"
    if frame_h > 0.28:
        return "close-up"
    if frame_h > 0.14:
        return "choker-shot"
    return "extreme-close-up"


def classify_angle(pitch: float, cam_y: float) -> str:
    """Camera-angle ladder, read verbatim from rig.ts's read(). Order matters:
    aerial-shot is checked by height alone before any pitch branch; worms-eye
    needs both a steep upward pitch AND a low camera, distinguishing it from
    a plain low-angle shot from a merely knee-high camera."""
    if cam_y > 12:
        return "aerial-shot"
    if pitch < -68:
        return "overhead-shot"
    if pitch < -14:
        return "high-angle"
    if pitch > 55 and cam_y < 0.5:
        return "worms-eye-view"
    if pitch > 14:
        return "low-angle"
    if cam_y < 0.25:
        return "ground-level"
    if cam_y < 0.72:
        return "knee-level"
    if cam_y < 1.18:
        return "hip-level"
    if cam_y < 1.52:
        return "shoulder-level"
    return "eye-level"


def classify_lens(lens_mm: float) -> str:
    """Lens-class ladder, read verbatim from rig.ts's read()."""
    if lens_mm < 14:
        return "fisheye-lens"
    if lens_mm < 35:
        return "wide-angle-lens"
    if lens_mm > 70:
        return "telephoto-lens"
    return "normal-lens"


def read(
    cam_x: float,
    cam_y: float,
    cam_z: float,
    look_x: float,
    look_y: float,
    look_z: float,
    lens_mm: float,
    roll_deg: float = 0.0,
    subject_x: float = 0.0,
    subject_y: float = SUBJECT_CHEST_HEIGHT,
    subject_z: float = 0.0,
) -> Reading:
    """Reimplementation of rig.ts's read(r, subject). Takes the camera
    position, its look-at point, focal length and roll, and the subject
    point (default: chest height at the origin, rig.ts's own default)."""
    dx, dy, dz = cam_x - subject_x, cam_y - subject_y, cam_z - subject_z
    dist = math.hypot(dx, dy, dz)
    frame_h = frame_height_at(dist, lens_mm)

    aim_x, aim_y, aim_z = look_x - cam_x, look_y - cam_y, look_z - cam_z
    pitch = math.degrees(math.atan2(aim_y, math.hypot(aim_x, aim_z)))

    size = classify_size(frame_h)
    angle = classify_angle(pitch, cam_y)
    lens_class = classify_lens(lens_mm)
    dutch = abs(roll_deg) > 7

    return Reading(
        dist=dist,
        frame_h=frame_h,
        pitch=pitch,
        cam_y=cam_y,
        roll=roll_deg,
        size=size,
        angle=angle,
        lens_class=lens_class,
        dutch=dutch,
    )
