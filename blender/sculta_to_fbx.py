"""Převod modelu ze Sculty (.glb) na FBX pro Unity (stejné nastavení os jako ostatní modely prostředí).
Použití: blender -b -P sculta_to_fbx.py -- vstup.glb výstup.fbx
Materiály „Tint_RRGGBB“ zůstávají – ve hře se násobí barvou instance (Props.Mat)."""
import bpy, sys
a = sys.argv[sys.argv.index("--") + 1:]
src, dst = a[0], a[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=src)
objs = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.ops.object.select_all(action="DESELECT")
for o in objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = objs[0]
if len(objs) > 1:
    bpy.ops.object.join()
ob = bpy.context.view_layer.objects.active
bpy.ops.object.parent_clear(type="CLEAR_KEEP_TRANSFORM")
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
ob.name = ob.data.name = bpy.path.display_name_from_filepath(dst)
for p in ob.data.polygons:
    p.use_smooth = False
print("[Sculta->FBX]", ob.name, "verts", len(ob.data.vertices), "mats", [m.name for m in ob.data.materials],
      "z", min(v.co.z for v in ob.data.vertices), max(v.co.z for v in ob.data.vertices),
      "y", min(v.co.y for v in ob.data.vertices), max(v.co.y for v in ob.data.vertices))
bpy.ops.export_scene.fbx(filepath=dst, use_selection=True, object_types={"MESH"},
                         apply_scale_options="FBX_SCALE_ALL", axis_forward="-Z", axis_up="Y",
                         bake_space_transform=True, mesh_smooth_type="FACE", use_mesh_modifiers=True,
                         add_leaf_bones=False, path_mode="AUTO", embed_textures=False)
