* TPS3700 SBVS187G 6.5-6.6. Pin 3 UV, pin 4 OV. OD common node path.
Vs3 s3 0 {supply}
R5307 s0 path 4.7k
R5308 path 0 100k
Spg53 path 0 pg53 0 pull
Cpath path 0 20p
R5401 usb tap 120k
R5412 tap raw_sns 1.2k
R5403 raw_sns raw_ov 1.8k
R5402 raw_ov 0 10k
Xina raw_sns 0 a BP_HYST up=.4 dn=.3945
Xinb raw_ov 0 b BP_HYST up={ovr} dn={ovf}
* Delay per input direction (not output polarity), nominal 10 mV overdrive.
* First-order pulse sensitivity only. No guaranteed deglitch time.
Xda a da winlag
Xdb b db winlag
.subckt winlag raw dig
Bf 0 t i=(v(raw)-v(t))*1n*.693147/(v(raw)>.5 ? 29u : 18u)
Ct t 0 1n
Xq t 0 dig BP_HYST up=.501 dn=.499
.ends winlag
Bn na 0 v=1-v(da)
Sina path 0 na 0 outwin
Sinb path 0 db 0 outwin
.model outwin sw(ron=70 roff=1e12 vt=.5 vh=.05)
.save v(raw_sns) v(raw_ov) v(da) v(db)
