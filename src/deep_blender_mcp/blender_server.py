from mcp.server import MCPServer
from blender_client import send_command

mcp = MCPServer("Deep_Blender_MCP")

# Provide tools to llm
@mcp.tool()
def get_scene_info() -> dict:
    """List all objects currently in the Blender scene with their names, types, locations, and scales."""
    return send_command("get_scene_info")

@mcp.tool()
def create_object(
    obj_type: str = "cube",
    name: str | None = None,
    location: list[float] | None = None,
    scale: list[float] | None = None
) -> dict:
    """Create a 3D primitive in Blender. obj_type must be one of: cube, sphere, cylinder, cone, plane."""

    return send_command(
        "create_object",
        {
            "type": obj_type,
            "name": name,
            "location": location or [0.0, 0.0, 0.0],
            "scale": scale or [1.0, 1.0, 1.0],
        },
    )

@mcp.tool()
def set_object_color(name: str, color: list[float]) -> dict:
    """Set an object's color using RGBA values from 0.0 to 1.0 (for example, [1.0, 0.0, 0.0, 1.0] for red)."""
    return send_command("set_object_color", {"name": name, "color": color})

# NEW CODE
@mcp.tool()
def set_object_material(
    name: str,
    roughness: float | None = None,
    metallic: float | None = None,
    coat_weight: float | None = None,
    transmission_weight: float | None = None,
    smooth_shading: bool | None = None,
    color: list[float] | None = None,
) -> dict:
    """Set PBR material properties (roughness, metallic, coat_weight, transmission_weight, optional RGBA color) and smooth shading on a mesh object."""
    params = {"name": name}
    if roughness is not None:
        params["roughness"] = roughness
    if metallic is not None:
        params["metallic"] = metallic
    if coat_weight is not None:
        params["coat_weight"] = coat_weight
    if transmission_weight is not None:
        params["transmission_weight"] = transmission_weight
    if smooth_shading is not None:
        params["smooth_shading"] = smooth_shading
    if color is not None:
        params["color"] = color
    return send_command("set_object_material", params)
# NEW CODE

@mcp.tool()
def delete_object(name: str) -> dict:
    """Delete an object by name, or pass 'ALL' to delete every mesh object in the scene."""
    return send_command("delete_object", {"name": name})

if __name__ == "__main__":
    mcp.run()