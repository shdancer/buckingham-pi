"""Re-run the extracted circuits on the fixed A0 snapshot. Keep revisions separate."""
from core_util import *
import sys, hashlib
if __name__=='__main__':
    digest=hashlib.sha256((OUT/'source.json').read_bytes()).hexdigest()
    if digest!='ad1a122f07c4e05924b4119cf955bbeebbb1ff19aad39f047b8beb6a3d2dfc4b':
        sys.exit('Changed input. Review circuit values and pin mapping before comparing revisions.')
    if (OUT/'placements.csv').read_bytes()!=(SIM/'models/coverage.csv').read_bytes():
        sys.exit('Review placement snapshot before running this baseline.')
    for script in ('prepare_compat','core_smoke','core_pdn','core_power','core_switch','core_edges','core_ports','core_load','core_margin','core_impedance','core_audit','core_plot'):
        print(script,flush=True)
        subprocess.run([sys.executable,'-B',str(SIM/'scripts'/(script+'.py'))],check=True,cwd=SIM)
