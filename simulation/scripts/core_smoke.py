from core_util import *
files=['rails','analog-rails','compat/tps7a91','compat/tps22918','compat/hub-reset','switches','io-power','compat/tps22975n-reference','power','usb-bulk','io-dc','contacts','passive','magnetics','crystal-12','crystal-25','crystal-37.4','compat/hcm0703','compat/mlcc-ac']
checks=[]
for f in files:
    txt=(VAL/(f+'.cir')).read_text()
    name=f.replace('/','-')
    try:
        d=run(name,txt,ps='_ps.lib' in txt,timeout=22)
        status='complete'
    except (ValueError,subprocess.TimeoutExpired) as e:
        status=str(e)
    print(name,status,flush=True)
    checks.append([f,status])
save('fixture_status','deck result',checks)

if any(row[1]!='complete' for row in checks):raise RuntimeError('See fixture_status.csv')
