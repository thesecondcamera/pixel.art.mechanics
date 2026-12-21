"""M4 shot animation: per-frame plans (pure numpy, no Blender) and the Blender frame renderer.

    motion.py   camera springs, impact shake, kart body motion from trajectories
    shots.py    one plan per trailer shot: kart poses, camera, props for every frame
    render.py   Blender runner: renders a shot's frames with passes, resumable, preview mode
    post.py     pixel-art post with temporal hysteresis (pure numpy)
"""
