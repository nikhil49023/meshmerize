#!/usr/bin/env python3
"""Run the urgent chassis builder through the existing direct Blender MCP."""
import argparse
import asyncio
import json
from pathlib import Path
import tomllib

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['inspect', 'build', 'render', 'unify', 'unify_render', 'unify_refine', 'unify_brace', 'unify_brace_render', 'unify_brace_check', 'unify_brace_show', 'unify_brace_orient', 'unify_brace_orient_render', 'unify_core', 'unify_core_render', 'hardware', 'hardware_check', 'hardware_render', 'hardware_usb', 'hardware_sensor'])
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    unified = args.stage.startswith('unify')
    braced = args.stage.startswith('unify_brace')
    core = args.stage.startswith('unify_core')
    hardware = args.stage.startswith('hardware')
    out = root / 'reports/chassis/2026-10-09' / ('hardware_chassis_v1' if hardware else 'chassis_final' if args.stage.startswith('unify_brace_orient') else 'unified_skeleton_v3' if core else 'unified_skeleton_v2' if braced else 'unified_skeleton_v1' if unified else 'simple_v1')
    out.mkdir(parents=True, exist_ok=True)
    config = tomllib.loads((Path.home() / '.codex/config.toml').read_text())['mcp_servers']['blender-mcp']
    if args.stage == 'inspect':
        name, tool_args = 'get_scene_info', {}
    else:
        script = root / 'src/meshmerize_simulation/scripts' / ('build_hardware_chassis_blender.py' if hardware else 'build_core_skeleton_blender.py' if core else 'build_braced_skeleton_blender.py' if braced else 'build_unified_skeleton_blender.py' if unified else 'build_simple_chassis_blender.py')
        stage = {'hardware': 'build', 'hardware_check': 'check_clearances', 'hardware_render': 'render', 'hardware_usb': 'refine_usb', 'hardware_sensor': 'refine_sensor', 'unify': 'build', 'unify_render': 'render', 'unify_refine': 'refine', 'unify_brace': 'build', 'unify_brace_render': 'render', 'unify_brace_check': 'check_clearances', 'unify_brace_show': 'show_skeleton', 'unify_brace_orient': 'orient_skeleton', 'unify_brace_orient_render': 'render_orientation', 'unify_core': 'build', 'unify_core_render': 'render'}.get(args.stage, args.stage)
        code = (
            'import importlib.util\n'
            f'spec=importlib.util.spec_from_file_location("urgent_chassis", {str(script)!r})\n'
            'module=importlib.util.module_from_spec(spec)\n'
            'spec.loader.exec_module(module)\n'
            f'module.{stage}({str(root)!r})\n'
        )
        name, tool_args = 'execute_blender_code', {'code': code}
    with (out / 'mcp_server.log').open('a') as log:
        async with stdio_client(StdioServerParameters(command=config['command'], args=config.get('args', []), env=config.get('env')), errlog=log) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                result = await session.call_tool(name, tool_args)
                response = '\n'.join(item.text for item in result.content if item.type == 'text')
                (out / f'mcp_{args.stage}.txt').write_text(response + '\n')
                print(response)
                if result.isError or 'Error executing code' in response or 'Error getting scene info' in response:
                    raise RuntimeError('Blender MCP failed; see report')


if __name__ == '__main__':
    asyncio.run(main())
