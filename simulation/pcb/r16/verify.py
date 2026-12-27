"""Check the immutable R16 worktree baseline. No EDA or third-party packages required."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PROJECT = ROOT / "design/pcb-a0-local/r16/A0-Route"


def records(pcb):
    active = False
    with pcb.open(encoding="utf-8") as fp:
        for line in fp:
            header, body = line.rstrip("\n|").split("||", 1)
            h = json.loads(header)
            if h["type"] == "DOCHEAD":
                active = json.loads(body)["docType"] == "PCB"
            elif active and body:
                yield h["type"], h.get("id"), json.loads(body)


def check():
    result = json.loads((HERE / "summary.json").read_text())
    for name, digest in result["sha256_files"].items():
        assert sha256((ROOT / name).read_bytes()).hexdigest() == digest, name
    src = ROOT / "simulation/netlists/A0/51-window/source.json"
    schematic = json.loads(src.read_text())["components"]
    ids, attrs, pads, nets = {}, defaultdict(dict), defaultdict(dict), set()
    counts = Counter()
    for kind, key, obj in records(PROJECT / "pcb/PCB1.epcb2"):
        counts[kind] += 1
        if kind == "COMPONENT":
            ids[key] = obj["attrs"]["Unique ID"]
        elif kind == "ATTR":
            attrs[obj["parentId"]][obj["key"]] = obj["value"]
        elif kind == "PAD_NET":
            _, parent, pin, *_ = json.loads(key)
            if pin:
                name = obj["padNet"] or ""
                assert pads[parent].setdefault(pin, name) == name
        elif kind == "NET":
            nets.add(json.loads(key)[1])
    assert len(ids) == len(set(ids.values())) == 1088
    assert set(ids.values()) == set(schematic)
    total, used = 0, set()
    for parent, uid in ids.items():
        element = schematic[uid]
        for key in ("Designator", "Footprint", "Device"):
            assert attrs[parent][key] == element["props"][key], (uid, key)
        expected = {k: v.get("net") or "" for k, v in element["pinInfoMap"].items() if k}
        assert expected == pads[parent], element["props"]["Designator"]
        total += len(expected)
        used.update(expected.values())
    assert total == 3907 and nets - {""} == used - {""} and len(used - {""}) == 668
    assert [counts[k] for k in ("LINE", "VIA", "POUR", "POURED", "FILL")] == [result['primitives'][1], result['primitives'][2], 31, 31, 7]
    # Keep the raw GND diagnostic visible. Cross-check saved evidence, without rerunning EDA.
    import csv
    import math

    def read(stem):
        with (HERE / (stem + ".csv")).open(encoding="utf-8-sig") as fp:
            return list(csv.DictReader(fp))

    groups = defaultdict(set)
    pins = {}
    for row in read("pin-groups"):
        pins[row["pin"]] = row["net"], row["current_first_pin"]
        if row["prior_first_pin"]:
            groups[row["net"], row["prior_first_pin"]].add(row["current_first_pin"])
    assert len(groups) == 783 and all(len(nodes) == 1 for nodes in groups.values())
    for n, ends in (("VDD2_DDR_S3", ["R1607.2", "U3.R1", "L403.2"]),
                    ("VCCIO_SD_S0", ["U2.65", "C516.1", "C705.1", "R715.1", "U1.2A8"])):
        assert all(pins[pin] == (n, pins[ends[0]][1]) for pin in ends)
    tap = read("r1607")
    assert [r["drc_count"] for r in tap] == ["0", "2", "0"]
    assert tap[-1]["sha256"] == result["sha256"] and float(tap[-1]["via_disk_L4_main_fraction"]) == 1
    positions = {i: (obj["netName"], obj["centerX"]*.0254, obj["centerY"]*.0254)
                 for kind, i, obj in records(PROJECT / "pcb/PCB1.epcb2") if kind == "VIA"}
    ground = {i: xy[1:] for i, xy in positions.items() if xy[0] == "GND"}
    planes = read("planes")
    assert {row["layer"] for row in planes} == {"15", "18"}
    assert all(row["pieces"] == "1" and int(row["via_centres_after_inset_0.1mm"]) == len(ground)
               for row in planes)
    assert len(ground) == 1080
    markers = read("ground-evidence")
    common = next(r for r in read("shared") if r["net"] == "GND")
    outside = set(next(r["待排引脚"] for r in read("unrouted") if r["网络"] == "GND").split())
    assert len(outside) == int(common["parked_pins"]) == 22
    for report, placed, missing in (("drc-rebuild", {"C4404.2", "R4406.2"}, set()),
                                    ("drc", {"C4404.2", "R4406.2", "C1302.2"}, {"C2110.2"})):
        sample = [r for r in markers if r["pass"] == report]
        assert len(sample) == len({r["marker"] for r in sample}) == 24
        assert {r["pad"] for r in sample if r["via"]} == placed
        assert {r["marker"] for r in sample if not r["via"]} == outside - missing
        for row in sample:
            if not row["via"]:
                continue
            assert pins[row["pad"]] == pins["U2.69"]
            assert math.dist(ground[row["via"]], (float(row["x_mm"]), float(row["y_mm"]))) < .00001
            assert min(float(row["L2_edge_mm"]), float(row["L5_edge_mm"])) >= .20
    print("Raw GND count FAIL 24 > 23. All placed markers traced to existing ground vias.")
    transitions = read("gmac0-return")
    assert len(transitions) == 88
    for row in transitions:
        net, x, y = positions[row["id"]]
        assert net == row["net"]
        dist = min(math.hypot(x-u, y-v) for u, v in ground.values())
        assert abs(float(row["gnd_mm"]) - dist) < .00001
        assert int(row["over_30mil"]) == int(dist > .762)
    assert sum(int(r["ref_change"]) for r in transitions) == 74
    assert sum(int(r["over_30mil"]) * int(r["ref_change"]) for r in transitions) == 23
    print("R16", result["sha256"], "· 57 files · 1088 components · 3907 pins · 668 nets")


if __name__ == "__main__":
    check()
