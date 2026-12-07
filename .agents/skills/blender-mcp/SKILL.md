---
name: blender-mcp
description: Control headless Blender 4.0 and mcp-for-blender (ahujasid/mcp-for-blender) in this cloud environment to create, edit, inspect, import assets, and render 3D scenes, interior spaces, glTF/GLB exports, and multi-angle visual previews.
---
# MCP for Blender (Headless Cloud Environment)

This repository configures headless **Blender 4.0** (with Xvfb + Mesa OpenGL) and **`mcp-for-blender`** listening on `localhost:9876`.

## 1. Check / Start Headless Blender Daemon

Verify that the headless Blender socket server is listening on `127.0.0.1:9876`:

```bash
blender-mcp-daemon status
```

If it is stopped, start it persistently in the background using `run_command` with `IsDaemon: true`:

```bash
xvfb-run -a -s "-screen 0 1920x1080x24" blender --window-geometry 0 0 1920 1080
```

## 2. Call `mcp-for-blender` Tools via `blender-mcp-cli`

Use `blender-mcp-cli` (at `~/.local/bin/blender-mcp-cli`) to inspect schemas and call any MCP tool exposed by `mcp-for-blender`:

```bash
# List all MCP tools
blender-mcp-cli tools 2>/dev/null

# Inspect input schema & documentation of a tool
blender-mcp-cli schema execute_blender_code 2>/dev/null
blender-mcp-cli schema look 2>/dev/null

# Query current scene objects, dimensions, and hierarchy
blender-mcp-cli call get_scene_info '{}' 2>/dev/null

# Execute Python (bpy) code inside the live Blender instance
blender-mcp-cli call execute_blender_code '{"code": "import bpy\nbpy.ops.mesh.primitive_cube_add(location=(0, 0, 1))"}' 2>/dev/null

# Render multi-angle / camera / viewport visual verification images
blender-mcp-cli call look '{"mode": "angles"}' --image-dir /tmp/blender-renders 2>/dev/null
```

Always inspect rendered `[IMAGE]` PNG files using `view_file` to verify geometry, scale, materials, lighting, and camera framing before delivering results.
