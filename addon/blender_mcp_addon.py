# blender_mcp_addon acts as a bridge bw blender and mcp server.
# converting incoming json to bpy

bl_info = {
    "name": "Blender MCP Bridge",
    "author": "Deepanshu Tevathiya",
    "version": (0, 1, 0),
    "blender": (3, 6, 0),
    "location": "View3D > Sidebar > BlenderMCP",
    "description": "Local TCP socket bridge from blender MCP server.",
    "category": "Interface"
}

import bpy
import json
import queue
import socket
import threading

HOST = "127.0.0.1"
PORT = 9876

_server_socket = None
_server_thread = None
_running = False
_command_queue: queue.Queue = queue.Queue()

def handle_get_scene_info(_params):
    objects = []
    for obj in bpy.context.scene.objects:
        objects.append({
            "name": obj.name,
            "type": obj.type,
            "location": [round(v, 3) for v in obj.location],
            "scale": [round(v, 3) for v in obj.scale]
        })
    return {"object count": len(objects), "objects": objects}

def handle_create_object(params):
    obj_type = params.get("type", "cube").lower()
    name = params.get("name")
    location = tuple(params.get("location", [0.0, 0.0, 0.0]))
    scale = tuple(params.get("scale", [1.0, 1.0, 1.0]))

    creators = {
        "cube": bpy.ops.mesh.primitive_cube_add,
        "sphere": bpy.ops.mesh.primitive_uv_sphere_add,
        "cylinder": bpy.ops.mesh.primitive_cylinder_add,
        "cone": bpy.ops.mesh.primitive_cone_add,
        "plane": bpy.ops.mesh.primitive_plane_add
    }
    if obj_type not in creators:
        raise ValueError(f"Unsupported type '{obj_type}'. Use: {list(creators.keys())}")

    creators[obj_type](location=location)
    obj = bpy.context.active_object
    obj.scale = scale
    if name:
        obj.name = name

    return {
        "name": obj.name,
        "type": obj_type,
        "location": [round(v, 3) for v in obj.location],
        "scale": [round(v, 3) for v in obj.scale],
    }

def handle_set_object_color(params):
    name = params.get("name")
    color = params.get("color", [1.0, 0.0, 0.0, 1.0])
    if len(color) == 3:
        color = [*color, 1.0]
    rgba = tuple(float(c) for c in color[:4])

    obj = bpy.data.objects.get(name)
    if not obj:
        raise ValueError(f"Object '{name}' not found")

    mat_name = f"{obj.name}_Mat"
    mat = bpy.data.materials.get(mat_name) or bpy.data.materials.new(name=mat_name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True

    mat.diffuse_color = rgba
    if mat.node_tree:
        bsdf = mat.node_tree.nodes.get("Principled BSDF")
        if bsdf and "Base Color" in bsdf.inputs:
            bsdf.inputs["Base Color"].default_value = rgba

    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)

    return {"name": obj.name, "material": mat.name, "color": list(rgba)}

# NEW CODE
def handle_set_object_material(params):
    name = params.get("name")
    obj = bpy.data.objects.get(name)
    if not obj or obj.type != "MESH":
        raise ValueError(f"Mesh object '{name}' not found")

    applied = {}
    if params.get("smooth_shading") is not None:
        smooth = bool(params["smooth_shading"])
        for poly in obj.data.polygons:
            poly.use_smooth = smooth
        applied["smooth_shading"] = smooth

    mat_name = f"{obj.name}_Mat"
    mat = obj.active_material or bpy.data.materials.get(mat_name) or bpy.data.materials.new(name=mat_name)
    if hasattr(mat, "use_nodes"):
        mat.use_nodes = True

    if obj.data.materials:
        obj.data.materials[0] = mat
    else:
        obj.data.materials.append(mat)

    bsdf = mat.node_tree.nodes.get("Principled BSDF") if mat.node_tree else None
    if bsdf:
        if params.get("color") is not None:
            color = params["color"]
            if len(color) == 3:
                color = [*color, 1.0]
            rgba = tuple(float(c) for c in color[:4])
            mat.diffuse_color = rgba
            if "Base Color" in bsdf.inputs:
                bsdf.inputs["Base Color"].default_value = rgba
            applied["color"] = list(rgba)

        for param_key, input_names in (
            ("roughness", ("Roughness",)),
            ("metallic", ("Metallic",)),
            ("coat_weight", ("Coat Weight", "Clearcoat")),
            ("transmission_weight", ("Transmission Weight", "Transmission")),
        ):
            val = params.get(param_key)
            if val is not None:
                for input_name in input_names:
                    if input_name in bsdf.inputs:
                        bsdf.inputs[input_name].default_value = float(val)
                        applied[param_key] = float(val)
                        break

    return {"name": obj.name, "material": mat.name, "applied": applied}
# NEW CODE

def handle_delete_object(params):
    name = params.get("name")
    if name == "ALL":
        removed = []
        for obj in list(bpy.context.scene.objects):
            if obj.type == "MESH":
                removed.append(obj.name)
                bpy.data.objects.remove(obj, do_unlink=True)
        return {"deleted": removed}

    obj = bpy.data.objects.get(name)
    if not obj:
        raise ValueError(f"Object '{name}' not found")
    bpy.data.objects.remove(obj, do_unlink=True)
    return {"deleted": [name]}

HANDLERS = {
    "get_scene_info": handle_get_scene_info,
    "create_object": handle_create_object,
    "set_object_color": handle_set_object_color,
    # NEW CODE
    "set_object_material": handle_set_object_material,
    # NEW CODE
    "delete_object": handle_delete_object
}

# Main thread queue processor (blender takes the command and send reply every 50ms)
def _process_queue():
    while not _command_queue.empty():
        req, reply_q = _command_queue.get()
        try:
            cmd = req.get("command")
            params = req.get("params", {})
            if cmd not in HANDLERS:
                raise ValueError(f"Unknown command: {cmd}")
            result = HANDLERS[cmd](params)
            reply_q.put({"status": "ok", "result": result})
        except Exception as e:
            reply_q.put({"status": "error", "message": str(e)})
    return 0.05 if _running else None

#Background TCP socket server, run in backgrround, starts and stops server
def _socket_loop():
    global _server_socket
    _server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    _server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    _server_socket.bind((HOST, PORT))
    _server_socket.listen(5)
    _server_socket.settimeout(0.5)

    while _running:
        try:
            conn, _ = _server_socket.accept()
        except socket.timeout:
            continue
        except OSError:
            break

        with conn: 
            try:
                data = conn.recv(65536).decode("utf-8")
                if not data:
                    continue
                req = json.loads(data)
                reply_q: queue.Queue = queue.Queue()
                _command_queue.put((req, reply_q))
                response = reply_q.get(timeout=10.0)
            except Exception as e:
                response = {"status": "error", "message": str(e)}
            conn.sendall(json.dumps(response).encode("utf-8"))

def start_server():
    global _running, _server_thread
    if _running:
        return
    _running = True
    bpy.app.timers.register(_process_queue)
    _server_thread = threading.Thread(target=_socket_loop, daemon=True)
    _server_thread.start()

def stop_server():
    global _running, _server_socket
    _running = False
    if _server_socket:
        try:
            _server_socket.close()
        except OSError:
            pass
        _server_socket = None

# Start and stop server and register and unregister classes
class BLENDERMCP_OT_start(bpy.types.Operator):
    bl_idname = "blendermcp.start_server"
    bl_label = "Start MCP Bridge"

    def execute(self, context):
        start_server()
        return {"FINISHED"}


class BLENDERMCP_OT_stop(bpy.types.Operator):
    bl_idname = "blendermcp.stop_server"
    bl_label = "Stop MCP Bridge"

    def execute(self, context):
        stop_server()
        return {"FINISHED"}


class BLENDERMCP_PT_panel(bpy.types.Panel):
    bl_label = "Blender MCP Bridge"
    bl_idname = "BLENDERMCP_PT_panel"
    bl_space_type = "VIEW_3D"
    bl_region_type = "UI"
    bl_category = "BlenderMCP"

    def draw(self, context):
        layout = self.layout
        if _running:
            layout.label(text=f"Running on {HOST}:{PORT}", icon="CHECKMARK")
            layout.operator("blendermcp.stop_server", icon="PAUSE")
        else:
            layout.label(text="Stopped", icon="X")
            layout.operator("blendermcp.start_server", icon="PLAY")


classes = (BLENDERMCP_OT_start, BLENDERMCP_OT_stop, BLENDERMCP_PT_panel)


def register():
    for cls in classes:
        bpy.utils.register_class(cls)


def unregister():
    stop_server()
    for cls in reversed(classes):
        bpy.utils.unregister_class(cls)