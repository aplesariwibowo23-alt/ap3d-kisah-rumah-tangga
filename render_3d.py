import bpy, math, os
from mathutils import Vector

OUT = os.environ.get("VIDEO_OUT", "ap3d_3d_test.mp4")
FPS = 15
DURATION = 30
FRAMES = FPS * DURATION

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

def mat(name, color, rough=0.8):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.roughness = rough
    return m

skin = mat("Warm skin", (0.78,0.48,0.32))
hair = mat("Dark brown hair", (0.12,0.055,0.035))
blue = mat("Light blue dress", (0.28,0.58,0.78))
maroon = mat("AP maroon shirt", (0.38,0.075,0.13))
black = mat("Black trousers", (0.035,0.035,0.045))
white = mat("White shoes", (0.92,0.92,0.88))
eye = mat("Eyes", (0.025,0.02,0.02))
mouth = mat("Mouth", (0.32,0.055,0.065))
cream = mat("Warm wall", (0.82,0.75,0.65))
floor_mat = mat("Wood floor", (0.38,0.24,0.17))
sofa_mat = mat("Sofa", (0.52,0.31,0.25))
window_mat = mat("Window glass", (0.32,0.56,0.62))

def smooth(obj, material):
    obj.data.materials.append(material)
    if obj.type == "MESH":
        for p in obj.data.polygons: p.use_smooth = True
    return obj

def sphere(name, loc, scale, material, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=20, ring_count=12, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; smooth(o,material)
    if parent: o.parent=parent; o.location=loc
    return o

def cube(name, loc, scale, material, bevel=0.08):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material)
    if bevel:
        mod=o.modifiers.new("Soft edges","BEVEL"); mod.width=bevel; mod.segments=3
        o.modifiers.new("Weighted normals","WEIGHTED_NORMAL")
    return o

def cylinder(name, loc, radius, depth, material, parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=radius, depth=depth, location=loc)
    o=bpy.context.object; o.name=name; smooth(o,material)
    if parent: o.parent=parent; o.location=loc
    return o

def make_arm(name, shoulder, material, phase):
    pivot=bpy.data.objects.new(name+" pivot",None); bpy.context.collection.objects.link(pivot)
    pivot.location=shoulder
    arm=cylinder(name+" upper arm",(0,0,-0.48),0.105,0.95,material,pivot)
    hand=sphere(name+" hand",(0,0,-0.99),(0.14,0.14,0.15),skin,pivot)
    for frame, angle in [(1,-0.12),(38,0.28),(75,-0.18),(112,0.22),(150,-0.12),
                         (188,0.28),(225,-0.18),(262,0.22),(300,-0.12),
                         (338,0.28),(375,-0.18),(412,0.22),(450,-0.12)]:
        pivot.rotation_euler[1]=angle + 0.05*math.sin(frame/18+phase)
        pivot.keyframe_insert(data_path="rotation_euler",frame=frame)
    return pivot

def make_character(label, x, is_female):
    base=0.0
    # legs and shoes
    for dx in (-0.22,0.22):
        cylinder(label+" leg",(x+dx,0.0,0.62),0.13,1.25,black if not is_female else skin)
        cube(label+" shoe",(x+dx,-0.10,0.12),(0.38,0.62,0.22),white,0.08)
    # torso / dress
    if is_female:
        bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=0.72, radius2=0.34, depth=1.75, location=(x,0,1.95))
        torso=bpy.context.object; torso.name=label+" blue dress"; smooth(torso,blue)
        sphere(label+" upper body",(x,0,2.75),(0.47,0.34,0.58),blue)
    else:
        sphere(label+" maroon torso",(x,0,2.18),(0.57,0.34,0.78),maroon)
        cube("AP badge",(x,-0.345,2.25),(0.46,0.045,0.32),maroon,0.03)
        # readable AP as 3D text on shirt
        bpy.ops.object.text_add(location=(x-0.16,-0.38,2.18))
        t=bpy.context.object; t.name="AP logo"; t.data.body="AP"; t.data.size=0.23
        t.data.extrude=0.002; t.data.materials.append(white)
    # neck, head, hair
    cylinder(label+" neck",(x,0,3.02),0.17,0.38,skin)
    sphere(label+" head",(x,-0.015,3.55),(0.48,0.42,0.57),skin)
    if is_female:
        sphere(label+" ponytail",(x+0.38,0.18,3.75),(0.22,0.22,0.55),hair)
        sphere(label+" hair cap",(x,0.03,3.93),(0.49,0.43,0.30),hair)
        # fringe
        sphere(label+" fringe",(x-0.12,-0.35,3.86),(0.30,0.13,0.18),hair)
    else:
        sphere(label+" curly hair",(x,0.015,3.98),(0.50,0.44,0.30),hair)
        for dx,dz in [(-.30,.02),(-.15,.16),(0,.19),(.16,.15),(.30,.02)]:
            sphere(label+" curl",(x+dx,-0.04,3.99+dz),(0.16,0.16,0.16),hair)
    # face looking toward camera (-Y)
    for dx in (-0.17,0.17):
        sphere(label+" eye",(x+dx,-0.405,3.61),(0.045,0.035,0.065),eye)
    mouth_obj=sphere(label+" talking mouth",(x,-0.425,3.37),(0.105,0.035,0.025),mouth)
    # simple mouth motion
    for frame in range(1,FRAMES+1,8):
        mouth_obj.scale.z=0.025 if (frame//8)%2==0 else 0.075
        mouth_obj.keyframe_insert(data_path="scale",frame=frame)
    # animated arm pivots
    make_arm(label+" left arm",(x-0.43,-0.01,2.72),skin,0.0 if is_female else 1.4)
    make_arm(label+" right arm",(x+0.43,-0.01,2.72),skin,1.8 if is_female else 0.5)

def point_camera(obj, target):
    obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()

# Warm living-room set
cube("Back wall",(0,1.5,3.0),(13,0.25,7),cream,0)
cube("Floor",(0,0,0),(13,10,0.18),floor_mat,0)
cube("Window",( -3.7,1.30,4.1),(2.4,0.08,1.8),window_mat,0.02)
cube("Window divider vertical",(-3.7,1.20,4.1),(0.07,0.12,1.8),white,0)
cube("Window divider horizontal",(-3.7,1.20,4.1),(2.4,0.12,0.07),white,0)
cube("Sofa",(3.2,0.55,0.85),(3.4,0.9,1.25),sofa_mat,0.22)
cube("Sofa back",(3.2,0.88,1.48),(3.4,0.32,1.3),sofa_mat,0.18)
make_character("DIA", -1.15, True)
make_character("AP", 1.15, False)

# Dialogue header and subtitle plaque as scene geometry
cube("Title plaque",(0,-1.55,5.55),(8.4,0.12,0.72),maroon,0.12)
bpy.ops.object.text_add(location=(-3.72,-1.63,5.43), rotation=(math.radians(90),0,0))
title=bpy.context.object; title.name="Series title"; title.data.body="KISAH RUMAH TANGGA  |  AP 3D"
title.data.size=0.38; title.data.extrude=0.002; title.data.materials.append(white)

# Camera, orthographic for a clean vertical composition
bpy.ops.object.camera_add(location=(0,-14,5.1))
cam=bpy.context.object; cam.name="Portrait camera"; point_camera(cam,(0,0,2.7))
cam.data.type="ORTHO"; cam.data.ortho_scale=8.7
bpy.context.scene.camera=cam

# Studio lights
for loc, energy, size in [((-5,-7,8),950,6),((5,-3,6),650,5),((0,3,7),500,4)]:
    bpy.ops.object.light_add(type="AREA",location=loc)
    light=bpy.context.object; light.data.energy=energy; light.data.shape="DISK"; light.data.size=size
    point_camera(light,(0,0,2.3))

scene=bpy.context.scene
scene.render.engine="BLENDER_WORKBENCH"
scene.display.shading.light="STUDIO"
scene.display.shading.color_type="MATERIAL"
scene.display.shading.show_shadows=True
scene.display.shading.show_cavity=True
scene.display.shading.cavity_type="BOTH"
scene.display.shading.curvature_ridge_factor=1.4
scene.display.shading.curvature_valley_factor=1.0
scene.render.resolution_x=720
scene.render.resolution_y=1280
scene.render.resolution_percentage=100
scene.render.fps=FPS
scene.frame_start=1
scene.frame_end=FRAMES
scene.render.image_settings.file_format="FFMPEG"
scene.render.ffmpeg.format="MPEG4"
scene.render.ffmpeg.codec="H264"
scene.render.ffmpeg.constant_rate_factor="MEDIUM"
scene.render.filepath=os.path.abspath(OUT)
scene.view_settings.view_transform="Standard"
scene.world.color=(0.08,0.08,0.08)
scene.frame_set(1)
bpy.ops.render.render(animation=True)
print("3D_VIDEO_CREATED="+os.path.abspath(OUT))

# Prototype milestone: first articulated 3D scene test.
