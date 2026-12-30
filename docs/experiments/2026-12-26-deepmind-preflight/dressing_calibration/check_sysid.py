"""Read-only capability inventory; this is NOT system identification or a fitted result."""
import importlib
import importlib.util
import json
import mujoco
from importlib import metadata

needed=('absl','colorama','imageio','jinja2','matplotlib','plotly','yaml','scipy','tabulate','typing_extensions')
record={'mujoco':mujoco.__version__, 'modules_available':{m:importlib.util.find_spec(m) is not None for m in needed}}
package=importlib.import_module('mujoco.sysid')
record['public_api_available']={name:hasattr(package,name) for name in ('Parameter','ParameterDict','optimize','build_residual_fn','SystemTrajectory','CustomRolloutFn')}
try:
    importlib.import_module('mujoco.sysid._src.optimize')
    record['optimizer_module_import']='ok'
except ImportError as e:
    record['optimizer_module_import']=str(e)
record['sysid_extra_declared_requirements']=[x for x in metadata.requires('mujoco') if 'extra == "sysid"' in x]
print(json.dumps(record,indent=2))
