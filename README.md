# Blender MCP

A local Model Context Protocol (MCP) server that connects AI agents (Antigravity, Claude Code, Codex) to Blender for AI-driven 3D modeling.

## Architecture

```text
AI Client (MCP Client) ──stdio──> blender_server.py (MCP Server) ──> blender_client.py (TCP Client) ──127.0.0.1:9876──> blender_mcp_addon.py (Blender)
```

## Available Tools

- `get_scene_info` – List all objects in the current Blender scene (name, type, location, scale).
- `create_object` – Spawn a 3D primitive (`cube`, `sphere`, `cylinder`, `cone`, `plane`) with optional name, location, and scale.
- `set_object_color` – Apply an RGBA color to an object.
- `delete_object` – Delete a specific object by name, or pass `"ALL"` to clear all meshes.

## Prerequisites

- [Blender](https://www.blender.org/) 3.6+
- [uv](https://docs.astral.sh/uv/) (Python package manager)

## 1. Clone & Install

```bash
git clone [https://github.com/DeepanshuTevathiya/](https://github.com/DeepanshuTevathiya/)<repo-name>.git
cd <repo-name>
uv sync
```

## 2. Set Up the Blender Add-on

1. Open Blender and go to **Edit → Preferences → Add-ons**.
2. Click the top-right dropdown → **Install from Disk...** (or **Install...** in older versions).
3. Select `addon/blender_mcp_addon.py` and enable **Interface: Blender MCP Bridge**.
4. In the 3D Viewport, press **`N`** → open the **BlenderMCP** tab → click **Start MCP Bridge**.

> Keep Blender open with the bridge running (`127.0.0.1:9876`) while using the MCP server.

## 3. Configure Your AI Client

Replace `<PATH_TO_REPO>` with the full path to your cloned folder (e.g., `E:\PROJECTS\MAJOR\Deep_blender_mcp`).

### Antigravity CLI (`agy`)

**PowerShell:**
```powershell
$uv = (Get-Command uv).Source
agy mcp add blender -- "$uv" --directory "<PATH_TO_REPO>" run python src/deep_blender_mcp/blender_server.py
```

**macOS / Linux:**
```bash
agy mcp add blender -- "$(which uv)" --directory "<PATH_TO_REPO>" run python src/deep_blender_mcp/blender_server.py
```

### Claude Code

```bash
claude mcp add blender --scope user -- uv --directory "<PATH_TO_REPO>" run python src/deep_blender_mcp/blender_server.py
```

### OpenAI Codex CLI

```bash
codex mcp add blender -- uv --directory "<PATH_TO_REPO>" run python src/deep_blender_mcp/blender_server.py
```

### Manual JSON Config (Antigravity IDE / Claude Desktop)

```json
{
  "mcpServers": {
    "blender": {
      "command": "uv",
      "args": [
        "--directory",
        "<PATH_TO_REPO>",
        "run",
        "python",
        "src/deep_blender_mcp/blender_server.py"
      ]
    }
  }
}
```

## License

This project is licensed under the [MIT License](LICENSE).

## 👤 Author

**Deepanshu Tevathiya**
- LinkedIn: [deepanshu-tevathiya](https://www.linkedin.com/in/deepanshu-tevathiya/)
- GitHub: [@DeepanshuTevathiya](https://github.com/DeepanshuTevathiya)
