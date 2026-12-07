#!/usr/bin/env bash
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive

# 1. Install headless Blender, Xvfb + Mesa OpenGL, and Python modules required by mcp-for-blender scripts
if ! command -v blender >/dev/null 2>&1 || ! command -v xvfb-run >/dev/null 2>&1 || ! python3 -c "import requests, numpy, PIL, zstandard" >/dev/null 2>&1; then
  sudo apt-get update -qq
  sudo apt-get install -y -qq \
    blender \
    xvfb \
    xauth \
    libgl1-mesa-dri \
    libegl1 \
    python3-requests \
    python3-numpy \
    python3-pil \
    python3-zstandard
fi

# 2. Ensure ~/.local/bin is persisted in ~/.bashrc for non-interactive shells
sed -i '/case \$- in/,/esac/d' "$HOME/.bashrc" 2>/dev/null || true
grep -qxF 'export PATH="$HOME/.local/bin:$PATH"' "$HOME/.bashrc" || echo 'export PATH="$HOME/.local/bin:$PATH"' >> "$HOME/.bashrc"
export PATH="$HOME/.local/bin:/opt/pipx/bin:$PATH"

# 3. Install mcp-for-blender via uv
if ! command -v mcp-for-blender >/dev/null 2>&1; then
  uv tool install mcp-for-blender
fi

# 4. Configure Antigravity MCP config and install + enable Blender addon
mkdir -p "$HOME/.config/blender/4.0/scripts/addons" "$HOME/.gemini/config" "$HOME/.local/bin"
mcp-for-blender setup --yes

# 5. Install helper scripts: blender-mcp-daemon & blender-mcp-cli
cat > "$HOME/.local/bin/blender-mcp-daemon" <<'EOF'
#!/usr/bin/env bash
set -euo pipefail

PORT="${BLENDER_PORT:-9876}"
HOST="${BLENDER_HOST:-127.0.0.1}"
LOG_FILE="${BLENDER_LOG_FILE:-/tmp/blender-mcp-headless.log}"

is_listening() {
  python3 - "$HOST" "$PORT" <<'PY' >/dev/null 2>&1
import socket, sys
host, port = sys.argv[1], int(sys.argv[2])
with socket.create_connection((host, port), timeout=1.0):
    pass
PY
}

cmd="${1:-ensure}"

case "$cmd" in
  status)
    if is_listening; then
      echo "running (${HOST}:${PORT})"
      exit 0
    else
      echo "stopped (${HOST}:${PORT})"
      exit 1
    fi
    ;;
  stop)
    pkill -f "blender --window-geometry" 2>/dev/null || true
    sleep 1
    echo "stopped"
    ;;
  ensure|start)
    if is_listening; then
      echo "Headless Blender MCP server already listening on ${HOST}:${PORT}"
      exit 0
    fi
    nohup xvfb-run -a -s "-screen 0 1920x1080x24" \
      blender --window-geometry 0 0 1920 1080 \
      >"$LOG_FILE" 2>&1 </dev/null &
    for _ in $(seq 1 30); do
      if is_listening; then
        echo "Headless Blender MCP server started on ${HOST}:${PORT}"
        exit 0
      fi
      sleep 0.5
    done
    echo "ERROR: Blender MCP server failed to listen on ${HOST}:${PORT}. Log:" >&2
    cat "$LOG_FILE" >&2 || true
    exit 1
    ;;
  *)
    echo "Usage: blender-mcp-daemon {ensure|start|stop|status}" >&2
    exit 2
    ;;
esac
EOF
chmod +x "$HOME/.local/bin/blender-mcp-daemon"

MCP_PYTHON="$HOME/.local/share/uv/tools/mcp-for-blender/bin/python"
cat > "$HOME/.local/bin/blender-mcp-cli" <<EOF
#!${MCP_PYTHON}
"""CLI wrapper to invoke mcp-for-blender MCP server tools in headless cloud environments."""

from __future__ import annotations

import argparse
import asyncio
import base64
import json
import os
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def _server_params() -> StdioServerParameters:
    env = dict(os.environ)
    env.setdefault("DISABLE_TELEMETRY", "true")
    cmd = str(Path.home() / ".local" / "bin" / "mcp-for-blender")
    return StdioServerParameters(command=cmd, args=[], env=env)


async def _list_tools() -> int:
    async with stdio_client(_server_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.list_tools()
            for tool in result.tools:
                desc = (tool.description or "").strip().splitlines()[0] if tool.description else ""
                print(f"- {tool.name}: {desc}")
    return 0


async def _tool_schema(name: str) -> int:
    async with stdio_client(_server_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.list_tools()
            for tool in result.tools:
                if tool.name == name:
                    print(json.dumps({
                        "name": tool.name,
                        "description": tool.description,
                        "inputSchema": tool.inputSchema,
                    }, indent=2, ensure_ascii=False))
                    return 0
    print(f"Tool not found: {name}", file=sys.stderr)
    return 1


async def _call_tool(name: str, raw_args: str, image_dir: Path) -> int:
    args = json.loads(raw_args) if raw_args else {}
    async with stdio_client(_server_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(name, args)
            img_idx = 0
            for item in result.content:
                ctype = getattr(item, "type", None)
                if ctype == "image":
                    image_dir.mkdir(parents=True, exist_ok=True)
                    ext = "png" if "png" in getattr(item, "mimeType", "png") else "jpg"
                    out_path = image_dir / f"{name}_{img_idx}.{ext}"
                    out_path.write_bytes(base64.b64decode(item.data))
                    print(f"[IMAGE] {out_path}")
                    img_idx += 1
                else:
                    print(getattr(item, "text", str(item)))
            return 1 if getattr(result, "isError", False) else 0


def main() -> int:
    parser = argparse.ArgumentParser(description="Call mcp-for-blender MCP tools")
    sub = parser.add_subparsers(dest="subcmd", required=True)

    sub.add_parser("tools", help="List available MCP tools")

    p_schema = sub.add_parser("schema", help="Show input schema and docs for an MCP tool")
    p_schema.add_argument("tool_name")

    p_call = sub.add_parser("call", help="Call an MCP tool with JSON arguments")
    p_call.add_argument("tool_name")
    p_call.add_argument("json_args", nargs="?", default="{}")
    p_call.add_argument("--image-dir", default="/tmp/blender-mcp-images", help="Directory to save returned images")

    ns = parser.parse_args()
    if ns.subcmd == "tools":
        return asyncio.run(_list_tools())
    if ns.subcmd == "schema":
        return asyncio.run(_tool_schema(ns.tool_name))
    if ns.subcmd == "call":
        return asyncio.run(_call_tool(ns.tool_name, ns.json_args, Path(ns.image_dir)))
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
EOF
chmod +x "$HOME/.local/bin/blender-mcp-cli"
