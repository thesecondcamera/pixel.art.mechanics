"""Golden-hour lighting rig (sun lamp + physical sky) and Cycles/Eevee render presets."""
import math
import bpy
from mathutils import Vector


def golden_hour(scene, elevation_deg=8.0, azimuth_deg=200.0, sun_strength=7.0, sky_strength=0.12, warmth=(1.0, 0.62, 0.33)):
    """azimuth: compass-like angle in Blender XY (0 = +X, 90 = +Y). Sun light travels from that direction."""
    el, az = math.radians(elevation_deg), math.radians(azimuth_deg)
    to_sun = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    sun = bpy.data.objects.get("PKC_Sun")
    if sun is None:
        sun = bpy.data.objects.new("PKC_Sun", bpy.data.lights.new("PKC_Sun", "SUN")); scene.collection.objects.link(sun)
    sun.data.energy = sun_strength; sun.data.color = warmth; sun.data.angle = math.radians(1.2)
    sun.rotation_euler = (-to_sun).to_track_quat("-Z", "Y").to_euler()
    world = scene.world or bpy.data.worlds.new("PKC_World"); scene.world = world
    world.use_nodes = True; nt = world.node_tree; nt.nodes.clear()
    sky = nt.nodes.new("ShaderNodeTexSky"); sky.sky_type = "MULTIPLE_SCATTERING"
    sky.sun_elevation = el; sky.sun_rotation = az - math.pi / 2; sky.sun_disc = False
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = sky_strength
    out = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(sky.outputs["Color"], bg.inputs["Color"]); nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return sun


def moonlight(scene, elevation_deg=28.0, azimuth_deg=200.0, strength=2.6, ambient=0.55, colour=(0.62, 0.76, 1.0), sky=(0.16, 0.22, 0.62)):
    """A bright moon and an even blue sky: night that can still be read on a phone. Angles as in golden_hour."""
    sun = golden_hour(scene, elevation_deg, azimuth_deg, strength, 0.0, colour); sun.data.angle = math.radians(2.5)
    nt = scene.world.node_tree; nt.nodes.clear(); bg = nt.nodes.new("ShaderNodeBackground"); out = nt.nodes.new("ShaderNodeOutputWorld")
    bg.inputs["Color"].default_value = (*sky, 1.0); bg.inputs["Strength"].default_value = ambient; nt.links.new(bg.outputs["Background"], out.inputs["Surface"])
    return sun


def cycles_preset(scene, w=360, h=640, samples=32, supersample=1):
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.max_bounces = 4; scene.cycles.diffuse_bounces = 2; scene.cycles.glossy_bounces = 2
    scene.cycles.transparent_max_bounces = 8
    try:
        scene.cycles.use_denoising = True
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception as e:  # build without OIDN
        print("denoiser unavailable:", e); scene.cycles.use_denoising = False
    scene.render.resolution_x, scene.render.resolution_y = w * supersample, h * supersample
    scene.render.resolution_percentage = 100
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
