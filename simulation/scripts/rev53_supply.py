"""Independent solver and finite upstream reservoir. See rev53.md for scope."""
from rev53 import *
def feed():
    rows=[]
    for rail,lag,trip in [('USB',1,5.522),('SYS',1.2,5.491)]:
        # Approximate the common 12 V branch current ceiling with a saturating
        # current source. The actual upstream eFuse trips, not a current regulator.
        base_deck=(OUT/f'{rail}-on.cir').read_text()
        for ceiling in (4.44,8.88):
            txt=base_deck
            for j in range(8):
                tx=f'''Rd{j} new{j} n{j} .055
Cbus{j} new{j} 0 50.2u
Bfeed{j} 0 new{j} i=min({ceiling},(12-v(new{j}))/.045)
Vsw{j} cmd{j} 0 PWL(0 0 1u 0 1.01u 1)
Vold{j} old{j} 0 5.223
Sstart{j} old{j} n{j} oldctl{j} 0 ctl
Bold{j} oldctl{j} 0 v=1-v(cmd{j})'''
                tx=tx.replace(f'Rd{j} new{j} n{j} .055',f'Rd{j} src{j} n{j} .055\nSnew{j} new{j} src{j} cmd{j} 0 ctl')
                txt=change(txt,[(f'Rd{j} dc n{j} .1',tx)])
            txt=txt.replace('.options', '.nodeset '+' '.join(f'v(new{j})=12' for j in range(8))+'\n.options')
            d=run(f'feed-{rail}-{ceiling}-on',txt)
            for j in range(8):
                t=edge(d,'raw'+str(j),trip)*1e3+lag
                assert 1<t<99
                txt=change(txt,[(f'Vctl{j} ctl{j} 0 1\n',f'Vctl{j} ctl{j} 0 PWL(0 1 {t}u 1 {t+.001}u 0)\n')])
            res=run(f'feed-{rail}-{ceiling}',txt)
            for j in range(8):
                rows.append([rail,ceiling,4.7 if j<4 else 1,20 if j%4<2 else 45,j%2,min(res[f'v(new{j})']),max(res[f'v(raw{j})']),max(res[f'v(o{j})']),max(res[f'i(l{j})'])])
    save('feed','rail ceiling_A L_uH raw_uF highR input_low_V RAW_V out_V peak_A',rows)

def independent():
    import cross52
    for rail,lag in [('USB',1),('SYS',1.2)]:
        tag=f'{rail}-{lag}'
        deck=(OUT/(tag+'.cir')).read_text()
        d=readraw(OUT/(tag+'.raw'))['time']
        deck=re.sub(r'(?m)^(L[0-9]+ .+)$',r'\1 Rser=0',deck)
        meas=[]
        for j in range(8):
            for n in ('raw'+str(j),'o'+str(j)):
                meas.append(('v'+str(len(meas)),f'max V({n}) from=0 to=100u',max(d['v('+n+')'])))
        cross52.tests.append((tag,deck,meas))
    cross52.lt()
if __name__=='__main__':
    feed()
    if '--lt' in __import__('sys').argv:independent()
