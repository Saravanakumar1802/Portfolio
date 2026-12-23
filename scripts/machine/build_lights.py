"""Lights and cameras placed in the site's coordinates."""
import math

import bpy
from kit import T2B, Vector, lin


def _aim(ob, loc, target):
    a, b = T2B @ Vector(loc), T2B @ Vector(target)
    ob.location, ob.rotation_euler = a, (b - a).to_track_quat('-Z', 'Y').to_euler()


def light(name, group, kind, loc, target, watts, color, size=0.1, size_y=None, angle=None, blend=0.5):
    d = bpy.data.lights.new(name, kind)
    d.energy, d.color = watts, lin(color)
    if kind == 'AREA':
        d.shape, d.size, d.size_y = 'RECTANGLE', size, size_y or size
    else:
        d.shadow_soft_size = size
    if kind == 'SPOT':
        d.spot_size, d.spot_blend = math.radians(angle), blend
    o = bpy.data.objects.new(name, d)
    bpy.context.scene.collection.objects.link(o)
    _aim(o, loc, target)
    o['group'], o['watts'], o.visible_camera = group, watts, False
    return o


def camera(name, pos, target, fov=36):
    c = bpy.data.cameras.new('cam_' + name)
    c.sensor_fit, c.angle_y, c.clip_start = 'VERTICAL', math.radians(fov), 0.02
    o = bpy.data.objects.new('cam_' + name, c)
    bpy.context.scene.collection.objects.link(o)
    _aim(o, pos, target)
    return o
