"""Coordinate conventions shared by the simulator and Blender.

Track/sim data use glTF world space: X and Z horizontal (top view: X right, Z down), Y up.
Blender imports glTF as: blender (x, y, z) = gltf (X, -Z, Y).
"""
import numpy as np


def gltf_to_blender(p):
    p = np.asarray(p, dtype=float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], axis=-1)


def track_point_blender(track, station: int, lateral: float = 0.0, up: float = 0.0):
    """World (Blender) position at a track station with a lateral offset (+ = left of travel direction)."""
    c = track["centre"][station]; n = track["normal"][station]
    xz = c + lateral * n
    y = float(track["height"][station]) + up
    return gltf_to_blender([xz[0], y, xz[1]])


def track_heading_blender(track, station: int):
    """Unit travel direction at a station, Blender space (horizontal)."""
    t = track["tangent"][station]
    v = gltf_to_blender([t[0], 0.0, t[1]])
    return v / np.linalg.norm(v)
