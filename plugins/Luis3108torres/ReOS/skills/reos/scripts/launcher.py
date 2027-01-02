"""Start the pinned stdio peers without a shell or a globally installed Node."""
import os,sys,shutil
from pathlib import Path
root=Path.home()/'Library/Application Support/ReOS/bin'
target=sys.argv[1]
if target not in ('rea','agent-device'): raise SystemExit('Servidor desconhecido')
if target=='rea': os.environ['REA_MCP_TOOL_FAMILIES']='artifact,application,session'
if (root/target).is_file():
    os.execv(str(root/'node'),[str(root/'node'),str(root/target),'mcp'])
if shutil.which(target): os.execvp(target,[target,'mcp'])
raise SystemExit('ReOS: execute a configuração local descrita no README.')
