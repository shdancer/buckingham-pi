"""Check the immutable R12 worktree baseline. No EDA or third-party packages required."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
PROJECT = ROOT / "design/pcb-a0-local/r12/A0-Route"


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
    assert [counts[k] for k in ("LINE", "VIA", "POUR", "POURED", "FILL")] == [result['primitives'][1], result['primitives'][2], 30, 30, 6]
    print("R12", result["sha256"], "· 57 files · 1088 components · 3907 pins · 668 nets")


if __name__ == "__main__":
    check()
