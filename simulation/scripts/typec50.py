"""Exercise the 50-page Type-C interlock, including known failure cases."""
import argparse
import os
from itertools import product

os.environ["BP_RESULT"] = "typec50"
import numpy as np

from core_util import VAL, change, edge, run, sample, save
from check_power50 import CURRENT, check as check_export, require

TEMPLATE = (VAL / "a0-50/typec.cir").read_text()
# Only reuse the three front-end models. The corrected FF and eFuse come from protection53.lib.
legacy = (VAL / "a0-45/typec.cir").read_text()
FRONT = legacy[legacy.index(".subckt BP_TLV9021"):legacy.index("* Master samples")]


def steps(initial, *events):
    pts = [f"0 {initial}"]
    for ms, value in events:
        pts.append(f"{ms}m {initial} {ms+.001:g}m {value}")
        initial = value
    return f"PWL({' '.join(pts)})" if events else str(initial)


def simulate(name, end=12, *, vdd=1.8, cap=100, direct=False, peer=5, plug=0,
             load="1e12", req=steps(0, (2, 3.3)), reset=None, pg=0, flt=0, usb=5.1):
    inputs = f"""{FRONT}
.param cwait={cap}n
V18 vdd 0 {vdd}
Vreq req 0 {req}
Vrst reset 0 {vdd if reset is None else reset}
Vpg pg_low 0 {pg}
Vflt flt_low 0 {flt}
Vusb usb 0 {usb}
Vpeer peer 0 {peer}
Vplug plug 0 {plug}
Rload vbus 0 {load}"""
    deck = TEMPLATE
    if direct:
        # Prior simplified gate. No divider on VBUS. U4503c monitors AUX_EN.
        deck = deck[:deck.index("* SAMPLE")] + "Egate gate 0 clr 0 1\n" + deck[deck.index("* POWER"):]
        deck = change(deck, [("R2605 aux oc 22k", "R2605 s0 oc 10k"),
                             ("R2608 oc 0 100k", "R2608 oc 0 47k"),
                             ("XU4503c oc", "XU4503c aux")])
    else:
        deck += ".save v(ck) v(ok)\n"
    return run(name, change(deck, [("* INPUTS", inputs)]) + f".tran 3u {end}m 0 3u\n.end\n")


def interval(d, signal, start, stop):
    t = d["time"] * 1e3
    return d[signal][(t >= start) & (t <= stop)]


def check(*, snapshot=False):
    check_export(CURRENT / "source.json", snapshot=snapshot)
    rows = []

    def record(name, d, ms, on, *, vmin=0, vmax=5.3):
        gate, vbus, current = (sample(d, n, ms) for n in ["gate", "vbus", "i(vpeer)"])
        require(gate > 1.5 if on else gate < .1, f"{name} gate {gate} at {ms}ms")
        require(vmin <= vbus <= vmax, f"{name} VBUS {vbus} at {ms}ms")
        rows.append([name, ms, *[f"{x:.6f}" for x in (gate, vbus, current, sample(d, "aux", ms),
                                                    sample(d, "ssd", ms))]])

    d = simulate("direct", direct=True, plug=1)
    record("direct", d, 10, True)
    require(sample(d, "i(vpeer)", 10) > .3, "control case did not source")
    for peer, vdd, cap in product([.8, 4.75, 5, 5.25], [1.674, 1.8, 1.926], [80, 100, 120]):
        name = f"biased-{peer}-{vdd}-{cap}"
        d = simulate(name, peer=peer, plug=1, vdd=vdd, cap=cap)
        require(d["v(gate)"].max() < .1 and d["i(vpeer)"].max() < 0, name)
        record(name, d, 10, False, vmin=peer-.005, vmax=peer+.005)

    for load in [10.4, 5.62]:
        name = f"load-{load}"
        d = simulate(name, load=load)
        record(name, d, 10, True, vmin=5)
        require(interval(d, "v(gate)", 4, 12).min() > 1.5, "self interruption")
        print(name, f"gate at {edge(d,'gate',1.2):.4f} ms, load {sample(d,'vbus',10)/load:.4f} A")

    retry = steps(0, (2, 3.3), (75, 0), (80, 3.3))
    d = simulate("unplug", 90, req=retry, plug=steps(1, (6, 0)))
    require(interval(d, "v(gate)", 0, 80).max() < .1, "late turn-on")
    record("unplug", d, 72, False, vmax=.4)
    record("unplug", d, 88, True, vmin=5)

    for name, fault in [("reset", dict(reset=steps(1.8, (9, 0), (12, 1.8)))),
                        ("pg", dict(pg=steps(0, (9, 1), (12, 0)))),
                        ("flt", dict(flt=steps(0, (9, 1), (12, 0))))]:
        d = simulate(name, 22, load=10.4, **fault)
        record(name, d, 8, True, vmin=5)
        record(name, d, 11, False, vmax=.1)
        record(name, d, 20, False, vmax=.1)
        require(interval(d, "v(gate)", 9.1, 22).max() < .1, f"{name} unexpected restart")
        if name == "flt":
            require(min(d["v(aux)"].min(), d["v(ssd)"].min()) > 1.2, "FLT affected buck enables")

    # A 0.3 ms low clears Q but does not reset the Schmitt clock.
    d = simulate("short-low", 26, load=10.4, req=steps(0, (2, 3.3), (9, 0), (9.3, 3.3),
                                                       (16, 0), (20, 3.3)))
    record("short-low", d, 8, True, vmin=5)
    record("short-low", d, 15, False, vmax=.1)
    record("short-low", d, 25, True, vmin=5)
    require(interval(d, "v(ck)", 8, 16).min() > 1.5, "unexpected clock release")

    # First retry at +20 ms, then just after 0.8 V, then below the TLV9021 threshold.
    d = simulate("residual", 86, req=steps(0, (2, 3.3), (10, 0), (30, 3.3), (44, 0),
                                           (53.5, 3.3), (74, 0), (79, 3.3)))
    record("residual", d, 9, True, vmin=5)
    record("residual", d, 32, False, vmin=.8)
    record("residual", d, 55, False, vmin=.65, vmax=.8)
    record("residual", d, 73, False, vmax=.5)
    record("residual", d, 85, True, vmin=5)
    print("discharge after request low, ms", edge(d, "vbus", .8, 10, fall=True)-10,
          edge(d, "ok", .9, 10)-10)

    # Document unsafe cases explicitly. Independent input OV need not assert FLT.
    d = simulate("ov", 22, load=10.4, usb=steps(5.1, (9, 5.8), (12, 4.7), (15, 5.1)))
    record("ov", d, 11, True, vmax=.1)
    record("ov", d, 20, True, vmin=5)
    # Without a reported fault, USB_RAW can return into a connector that is now powered.
    # The reverse comparator releases at a typical 104.1 mV forward difference.
    # Deliberately miss FLT here. A real reverse event can pull FLT low.
    for peer in (5.0, 4.9):
        name = f"raw-return-{peer}"
        d = simulate(name, 24, usb=steps(5.1, (9, 0), (16, 5.1)),
                     peer=peer, plug=steps(0, (14, 1)))
        record(name, d, 15, True, vmin=peer-.005)
        record(name, d, 22, True)
        current = sample(d, "i(vpeer)", 22)
        require(current > .7 if peer == 4.9 else current < 0, name)

    # CLEAR must still be active at the delayed edge to block a pending request.
    for name, release, enabled in [("pg-before-clock", 2.4, True), ("pg-after-clock", 4, False)]:
        d = simulate(name, pg=steps(1, (release, 0)), load=10.4)
        record(name, d, 10, enabled, vmin=5 if enabled else 0, vmax=5.3 if enabled else .1)

    # Same peer on either side of the nominal 2.874 ms sampling edge.
    d = simulate("before-clock", plug=steps(0, (2.6, 1)))
    record("before-clock", d, 10, False, vmin=4.9)
    require(d["v(gate)"].max() < .1, "pre-sample connection allowed")
    d = simulate("late-peer", plug=steps(0, (4, 1)))
    record("late-peer", d, 10, True)
    require(sample(d, "i(vpeer)", 10) > .3, "late source sensitivity")
    save("metrics", "case time_ms gate_V vbus_V into_peer_A aux_en_V ssd_en_V", rows)
    print(len(rows), "samples checked including known risks")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", action="store_true", help="replay archived 50-power only")
    check(snapshot=parser.parse_args().snapshot)
