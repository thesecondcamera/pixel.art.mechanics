"""Coordinate conventions shared by the simulator and Blender.

Track/sim data use glTF world space: X and Z horizontal (top view: X right, Z down), Y up.
Blender imports glTF as: blender (x, y, z) = gltf (X, -Z, Y).
"""
import numpy as np


def gltf_to_blender(p):
    p = np.asarray(p, dtype=float)
    return np.stack([p[..., 0], -p[..., 2], p[..., 1]], axis=-1)


def track_point_blender(track, station: int, lateral: float = 0.0, up: float = 0.0):
    """World (Blender) position at a track station with a lateral offset. In Blender space a positive
    offset is to the RIGHT of the travel direction (the track data's "left" names its +lateral side, as
    seen in the mirrored glTF top view; width_left is the room on that +lateral side)."""
    c = track["centre"][station]; n = track["normal"][station]
    xz = c + lateral * n
    y = float(track["height"][station]) + up
    return gltf_to_blender([xz[0], y, xz[1]])


def track_heading_blender(track, station: int):
    """Unit travel direction at a station, Blender space (horizontal)."""
    t = track["tangent"][station]
    v = gltf_to_blender([t[0], 0.0, t[1]])
    return v / np.linalg.norm(v)


def track_pose_blender(track, s_m: float, lateral: float = 0.0, up: float = 0.0):
    """Continuous pose at arc length s_m (metres from the start line, wraps per lap): Blender position and
    unit travel direction, linearly interpolated between the 2 m stations."""
    n = len(track["centre"])
    u = (s_m / float(track["step"])) % n
    i = int(np.floor(u)); f = u - i; j = (i + 1) % n
    c = track["centre"][i] * (1 - f) + track["centre"][j] * f
    nrm = track["normal"][i] * (1 - f) + track["normal"][j] * f
    nrm = nrm / np.linalg.norm(nrm)
    t = track["tangent"][i] * (1 - f) + track["tangent"][j] * f
    h = float(track["height"][i] * (1 - f) + track["height"][j] * f)
    xz = c + lateral * nrm
    pos = gltf_to_blender([xz[0], h + up, xz[1]])
    v = gltf_to_blender([t[0], 0.0, t[1]])
    return pos, v / np.linalg.norm(v)
