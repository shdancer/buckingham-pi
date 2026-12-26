* P54. P53 PG is independently forced, including a deliberately missed PG.
Vs3 s3 0 {supply}
R5307 s3 mr 10k
R5308 mr 0 100k
Spg53 mr 0 pg53 0 pull
Rmr s3 mr 90k
Cmr mr 0 10p
R5401 usb raw_sns 100k
R5402 raw_sns 0 10k
X5401 raw_sns mr s3 path 0 BP_SUP53 vit={vit} hyst={hyst} td={delay}
R5403 s0 path 4.7k
Cpath path 0 10p
* AUXOFF goes high after valid inrush. No credit for load-side fault response.
* Start from actual enable, inject loss, independent of U5303 and FLT.
Bstart start 0 v=(v(gate)>1.2 ? 1 : 0)
Rage start age {inrush/1n}
Cage age 0 1n
Bstop stop 0 v=1-v(start)
Sstop age 0 stop 0 pull
Xovaux ov 0 over BP_HYST up=1.2 dn=1.09
Bdrive drive 0 v=(min(v(start),v(age))<.63212056 ? 1 :
+ (min(v(usb)-2.42,.5-v(over))<0 ? 1 : v(loss)))
Saux caux 0 drive 0 pull
R4509 s0 caux 4.7k
R5404 caux aref 10k
R5405 s0 aref 22k
R5406 mr aref 200k
R5407 gate atime 200k
C5403 atime 0 {timer}
D5401 caux atime bas51
.model bas51 D(is={isat} n=1.45 rs=1 cjo=2p)
* 100 ns typical comparator, delay approximated at the decision node
Bcmp cmp 0 v=(v(atime)>v(aref)+{vos} ? 1 : 0)
Rcmp cmp od 144.27
Ccmp od 0 1n
S5402 mr 0 od 0 comp51
.model comp51 sw(ron=40 roff=1e12 vt=.5 vh=.001)
.save v(path) v(mr) v(aref) v(atime) v(caux) v(usb) v(ck) v(ok)
X5405a path guard s3 0 BP_LVC17 rise=1.8 fall=1.05
Coc oc 0 10p
.save v(guard) v(s0)
