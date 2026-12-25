"""53-page corrections layered on the archived stimuli. See recheck.md."""
from core_util import change
import re

LIB = '.include models/custom/control.lib\n.include models/custom/protection53.lib\n'


def between(txt, start, stop, replacement):
    i = txt.index(start)
    return txt[:i]+replacement+txt[txt.index(stop,i):]


def update_tc(t,tag,delay):
    t=between(t,'* Master samples','R2304 req',LIB)
    t=change(t,[('ov vbus 0 BP_TPS259470A','ov vbus ready 0 BP_TPS259470A'),
                ('.save v(aux)', '.save v(ready) v(req) v(usb) v(aux)')])
    # Retain independent fault injection for the original matrix. Use real
    # EN/OV/ready in the coupled cases. 'miss' deliberately masks all flags.
    if tag not in ('miss','nofirst','early','mid','both','direct'):
        t=change(t,[('min(v(age),v(start))','min(v(ready),min(v(age),v(start)))')])
    t=between(t,"Bmr trip",".save",f"""R4601 usb sns 100k
R4602 sns 0 10k
R4603 s3 sns33 56k
R4604 sns33 0 8.66k
R4605 vdd sns18 34.8k
R4606 vdd18 sns18 10k
R4607 vdd18 0 1k
X4601 sns mr s3 rail 0 BP_SUP53 td={delay}m
X4602 sns33 s3 s3 rail 0 BP_SUP53 td={delay}m
X4603 sns18 s3 s3 rail 0 BP_SUP53 td={delay}m
""")
    # Remove old externally prescribed rail reset.
    return re.sub(r'(?m)^(?:Vinhibit|Srail) .*\n','',t).replace(' v(hold)','')


def update_ports(t):
    return between(t,'Vaa aa','Ctypec', LIB+"""R2609 bus aov 34.8k
R2610 aov 0 10k
Xa bus en aov o0 a_ready 0 BP_TPS259470A dv=6.8n
Vcgate cg 0 pwl(0 0 34m 0 34.001m 1.8)
Xc bus cg aov typec c_ready 0 BP_TPS259470A
""")


def update_lan(t,tag):
    # The original tests start with powered rails. Drive the actual MR
    # and divider, not the supervisor output. Use independent rail order.
    io = '10m 1.8 10.0001m 0' if tag=='abrupt' else '10.1m 1.8 10.2m 0'
    mr = '10.1m 3 10.2m 0' if tag=='abrupt' else '9.9898m 3 9.9899m 0'
    t=between(t,'Vtrip low','Bnorm norm', LIB+f"""Vio io 0 pwl(0 1.8 {io})
Vmr mr 0 pwl(0 3 {mr})
R5201 io sns 34.8k
R5202 sns 0 12k
Cpg pg 0 10p
X5201 sns mr s pg 0 BP_SUP53
""")
    return t.replace('.save v(s)', '.save v(sns) v(io) v(mr) v(s)')
