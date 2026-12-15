"""Read-only interpreter probe; imports only, no ROS Context/Node/participant."""
import importlib
import json
import os
from pathlib import Path
import platform
import sys

root=next(p for p in Path(__file__).resolve().parents if (p/'AGENTS.md').is_file())
sys.path.insert(0,str(root/'src'))
out=dict(python=sys.executable,version=sys.version,architecture=platform.machine(),
         distribution=os.environ.get('WSL_DISTRO_NAME'),imports={},ros_contexts_created=0,dds_participants=0)
for name in ['rclpy','std_msgs.msg','autonomy.adapters.scenario_ros2_node','autonomy.adapters.scenario_bridge']:
    try:
        module=importlib.import_module(name)
        out['imports'][name]=dict(status='PASS',path=getattr(module,'__file__',None))
    except Exception as exc:out['imports'][name]=dict(status='FAIL',error=repr(exc))
try:
    from rclpy.utilities import get_rmw_implementation_identifier
    out['rmw']=get_rmw_implementation_identifier()
except Exception as exc:out['rmw_error']=repr(exc)
out['status']='PASS' if all(v['status']=='PASS' for v in out['imports'].values()) and out.get('rmw')=='rmw_fastrtps_cpp' else 'FAIL'
print(json.dumps(out,ensure_ascii=False))
raise SystemExit(0 if out['status']=='PASS' else 1)
