#!/usr/bin/env python3
"""Execute one chassis-builder stage through the directly configured Blender MCP.

No lazy gateway. The selected server command/env are read locally, never printed.
Run init before other stages; Blender keeps the imported builder module alive.
"""
import argparse
import asyncio
import json
from pathlib import Path
import tomllib

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


async def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('stage', choices=['inspect','init','build_base','build_motors','build_trays','build_electronics','build_sensor_caster','finish_geometry','clear_fastener_recesses','refine_assembly','check_assembly_access','make_print_layout','export_validate','check_assembly_intersections','check_screw_head_clearance','check_adjustment_range','check_usb_clearance','make_fit_coupon','render_views','show_chassis'])
    parser.add_argument('--workspace', type=Path, required=True)
    args=parser.parse_args()
    root=args.workspace.resolve()
    report=root/'reports/chassis/2026-10-09/modular_v1'
    report.mkdir(parents=True,exist_ok=True)
    config=tomllib.loads((Path.home()/'.codex/config.toml').read_text())['mcp_servers']['blender-mcp']
    if args.stage=='inspect':
        tool='get_scene_info';tool_args={'user_prompt':'start constructing the chassis.'}
    else:
        tool='execute_blender_code'
        if args.stage=='init':
            script=root/'src/meshmerize_simulation/scripts/build_modular_chassis_blender.py'
            model=root/'src/meshmerize_description/models/modular_chassis_v1'
            code=(f'import importlib.util, sys\nspec=importlib.util.spec_from_file_location("maze_chassis_builder", {str(script)!r})\n'
                  'cb=importlib.util.module_from_spec(spec)\nsys.modules["maze_chassis_builder"]=cb\nspec.loader.exec_module(cb)\n'
                  f'cb.init({str(model)!r}, {str(report)!r})')
        else:
            script=root/'src/meshmerize_simulation/scripts/build_modular_chassis_blender.py'
            code=(f'import ast\nfrom pathlib import Path\nimport maze_chassis_builder as cb\n'
                  f'tree=ast.parse(Path({str(script)!r}).read_text())\n'
                  'nodes=[n for n in tree.body if isinstance(n,ast.FunctionDef)]\n'
                  f'exec(compile(ast.Module(body=nodes,type_ignores=[]),{str(script)!r},"exec"),cb.__dict__)\n'
                  f'cb.{args.stage}()')
        tool_args={'code':code,'user_prompt':'start constructing the chassis.'}
    with (report/'mcp_server.log').open('a') as errlog:
        async with stdio_client(StdioServerParameters(command=config['command'],args=config.get('args',[]),env=config.get('env')),errlog=errlog) as (r,w):
            async with ClientSession(r,w) as session:
                await session.initialize()
                result=await session.call_tool(tool,tool_args)
                messages=[b.text for b in result.content if b.type=='text']
                text='\n'.join(messages)
                (report/f'mcp_{args.stage}.txt').write_text(text+'\n')
                print(text)
                if result.isError or 'Error executing code:' in text or 'Rejected by safe mode' in text:
                    raise RuntimeError('Blender MCP stage failed; see saved response')


if __name__=='__main__':
    asyncio.run(main())
