"""Check the immutable R18 worktree baseline. No EDA or third-party packages required."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PROJECT = ROOT / "design/pcb-a0-local/r18/A0-Route"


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
    assert len(groups) == 764 and all(len(nodes) == 1 for nodes in groups.values())
    for n, ends in (("VDD2_DDR_S3", ["R1607.2", "U3.R1", "L403.2"]),
                    ("VCCIO_SD_S0", ["U2.65", "C516.1", "C705.1", "R715.1", "U1.2A8"])):
        assert all(pins[pin] == (n, pins[ends[0]][1]) for pin in ends)
    tap = read("r1607")
    assert [r["drc_count"] for r in tap] == ["0", "0"]
    assert tap[-1]["sha256"] == result["sha256"] and float(tap[-1]["via_disk_L4_main_fraction"]) == 1
    positions = {i: (obj["netName"], obj["centerX"]*.0254, obj["centerY"]*.0254)
                 for kind, i, obj in records(PROJECT / "pcb/PCB1.epcb2") if kind == "VIA"}
    ground = {i: xy[1:] for i, xy in positions.items() if xy[0] == "GND"}
    planes = read("planes")
    assert {row["layer"] for row in planes} == {"15", "18"}
    assert all(row["pieces"] == "1" and int(row["via_centres_after_inset_0.1mm"]) == len(ground)
               for row in planes)
    assert len(ground) == 1097
    markers = read("ground-evidence")
    common = next(r for r in read("shared") if r["net"] == "GND")
    outside = set(next(r["待排引脚"] for r in read("unrouted") if r["网络"] == "GND").split())
    assert len(outside) == int(common["parked_pins"]) == 16
    for report, placed, missing in (("drc-rebuild", {"C4404.2", "R4406.2"}, set()),
                                    ("drc", {"C4404.2", "R4406.2", "4b09299932cdc609"}, set())):
        sample = [r for r in markers if r["pass"] == report]
        assert len(sample) == len({r["marker"] for r in sample}) == (18 if report == "drc-rebuild" else 19)
        assert {r["pad"] or r["via"] for r in sample if r["via"]} == placed
        assert {r["marker"] for r in sample if not r["via"]} == outside - missing
        for row in sample:
            if not row["via"]:
                continue
            if row["pad"]:
                assert pins[row["pad"]] == pins["U2.69"]
            else:
                assert report == "drc" and row["via"] == "4b09299932cdc609"
                assert row["marker"] == "e2282"
                assert math.dist(ground[row["via"]], (97.93, 30.56)) < .00001
                assert min(float(row[k]) for k in ("L2_edge_mm", "L5_edge_mm")) > .299
            assert row["connected_group"] == "U2.69"
            assert math.dist(ground[row["via"]], (float(row["x_mm"]), float(row["y_mm"]))) < .00001
            assert min(float(row["L2_edge_mm"]), float(row["L5_edge_mm"])) >= .20
    print("Raw GND stability FAIL 18 to 19, count FAIL 19 > 17. Board-only DRC has no GND markers.")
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

    for net in ("SD0_CD_N", "I2C3_SCL", "I2C3_SDA", "SD0_EN", "SD1_D3", "REC_ADC", "UART0_TX", "UART0_RX", "TX_HPD",
                "USB2_R1", "C_GATE", "C_GUARD_OK", "C_RST_OK", "C_RX1N_SOC",
                "C_RX1P_SOC", "C_RX2N_SOC", "C_RX2P_SOC", "C_TX2P_SOC", "C_TX2N_SOC",
                "C_DP_SOC", "C_DM_SOC", "HUB_UP_DP_SOC", "HUB_UP_DM_SOC"):
        assert len({group for name, group in pins.values() if name == net}) == 1, net
    for ends in (("C605.1", "U1.2J10"), ("C2703.1", "U1.2F11"),
                 ("C612.1", "R607.1", "U1.2A10"), ("C605.2", "C612.2", "C2703.2", "U2.69")):
        assert len({pins[k] for k in ends}) == 1
    assert all(float(row["capsule_gap_mm"]) >= .10 for row in read("slot"))
    assert len(read("rx1-edge")) == 2
    for row in read("rx1-edge"):
        assert float(row["edge_mm"]) >= .50
        assert float(row["gap_length_mm"]) == float(row["gap_area_mm2"]) == 0
        assert float(row["slot_corner_mm"]) > 0
    assert len(read("slot-ground")) == 4
    assert all(float(r["main_wall_contact_mm"]) > .77 for r in read("slot-ground"))
    raw = read("native-audit")
    assert [(r["pass"], r["nets"], r["markers"], r["ground"]) for r in raw] == [
        ("drc-rebuild", "115", "280", "18"), ("drc", "115", "281", "19"),
        ("board-only-drc", "90", "184", "0")]
    assert all(int(r["other"]) == 0 for r in raw)
    assert len(read("crystal-crossings")) == 0
    assert sum(int(r["load_vias"]) for r in read("neck") if float(r["diameter_mm"]) == .20) == 87
    assert all(r["load_vias"] == r["reachable_vias"] for r in read("neck") if float(r["diameter_mm"]) == .20)
    print("R18", result["sha256"], "· 57 files · 1088 components · 3907 pins · 668 nets")


if __name__ == "__main__":
    check()
