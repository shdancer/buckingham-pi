"""Audit the R11 -> R12 delta or apply selected groups to a NEW offline copy.

Run with no arguments to verify. A partial replay omits all POURED caches.
Rebuild copper and check DRC in EasyEDA Pro before evaluating a partial replay.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import shutil

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2] / "design/pcb-a0-local"
BASE = ROOT / "r11/A0-Route"
FINAL = ROOT / "r12/A0-Route"
PCB = Path("pcb/PCB1.epcb2")


def parts(project):
    library, objects, copper = [], {}, []
    active = False
    for line in (project / PCB).read_text().splitlines():
        header, body = line.rstrip("|").split("||", 1)
        h = json.loads(header)
        kind = h["type"]
        if kind == "DOCHEAD":
            active = json.loads(body)["docType"] == "PCB"
        if not active:
            library.append(line)
        elif kind == "POURED":
            copper.append(line)
        else:
            key = kind, h.get("id")
            assert key not in objects, key
            objects[key] = line
    return library, objects, copper


def content(line):
    head, body = map(json.loads, line.rstrip("|").split("||", 1))
    head.pop("ticket", None)
    return head, body


def audit():
    summary = json.loads((HERE / "summary.json").read_text())
    for project, key in [(BASE, "baseline_pcb_sha256"), (FINAL, "sha256")]:
        assert hashlib.sha256((project / PCB).read_bytes()).hexdigest() == summary[key]
    lib, old, _ = parts(BASE)
    other, new, copper = parts(FINAL)
    assert lib == other and len(copper) == 30
    with (HERE / "changes.csv").open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    group = {(r["kind"], r["id"]): r["team"] for r in rows}
    changed = {k for k, v in new.items() if k not in old or content(old[k]) != content(v)} | (old.keys() - new.keys())
    assert len(rows) == len(group) == summary["changed_objects"] and changed == group.keys()
    assert len(new.keys() - old.keys()) == summary["added_objects"]
    assert len(old.keys() - new.keys()) == summary["removed_objects"]
    for row in rows:
        key = row["kind"], row["id"]
        assert row["action"] == ("remove" if key not in new else "update" if key in old else "add")
        obj = content((new if key in new else old)[key])[1]
        assert obj.get("netName", "") == row["net"]
        if key in new and key[0] == "LINE":
            dx = abs(obj["startX"] - obj["endX"])
            dy = abs(obj["startY"] - obj["endY"])
            assert min(dx, dy, abs(dx - dy)) * .0254 < .0001
        if key[0] == "VIA":
            assert abs(obj["holeDiameter"] * .0254 - .30) < 1e-6
            assert abs(obj["viaDiameter"] * .0254 - .40) < 1e-6
        if key[0] == "POUR":
            if key[1] == "de700d3feca554e7":
                assert obj["netName"] == "VDD_DDR_S0" and obj["layerId"] == 17
                assert obj["name"] == "R2_VDD_DDR_S0_7" and group[key] == "ddr-rail"
                previous = content(old[key])[1]
                assert {k for k in obj if obj[k] != previous[k]} == {"path"}
                assert set(obj) == set(previous)
                assert obj["keepIsland"] is False
            else:
                assert obj["netName"] == "GND" and obj["layerId"] == 2
    return group, lib, old, new


def main():
    group, library, old, new = audit()
    groups = sorted(set(group.values()))
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="A new, empty project destination")
    parser.add_argument("--group", choices=groups, action="append")
    args = parser.parse_args()
    print("Verified", len(group), "changed objects in", ", ".join(groups))
    if not args.output:
        if args.group:
            parser.error("Provide --output to replay selected groups")
        return
    target = args.output.resolve()
    if target.exists() or any(p in target.parents for p in (BASE, FINAL)):
        parser.error("Use a new destination outside the source projects")
    chosen = set(args.group or groups)
    required = {
        "v33": {"ddr", "phy-power", "usb-hdmi-b"},
        "ufs-en": {"storage-c"},
        "neck": {"ddr-rail"},
        "shield": {"xtal24"},
        "side-return": {"io-clear", "ddr"},
        "network-c": {"io-clear", "xtal24"},
    }
    for group_name, needs in required.items():
        if group_name in chosen and not needs <= chosen:
            parser.error(f"{group_name} requires {', '.join(sorted(needs))}")
    if chosen == set(groups):
        shutil.copytree(FINAL, target)
        print("Copied verified R12 including native copper")
        return
    result = library.copy()
    for key in dict.fromkeys([*old, *new]):
        if key not in new and group[key] in chosen:
            continue
        line = new.get(key, old.get(key))
        if key in group and group[key] not in chosen:
            if key not in old:
                continue
            line = old[key]
        header, body = line.split("||", 1)
        fields = json.loads(header)
        fields["ticket"] = len(result) - len(library) + 1
        result.append(json.dumps(fields, separators=(",", ":"), ensure_ascii=False) + "||" + body)
    shutil.copytree(BASE, target)
    (target / PCB).write_text("\n".join(result) + "\n")
    print("Partial replay only. Rebuild all copper and run native checks.")


if __name__ == "__main__":
    main()
