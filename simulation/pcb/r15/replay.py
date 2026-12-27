"""Audit the R14 -> R15 delta or apply selected groups to a NEW offline copy.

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
BASE = ROOT / "r14/A0-Route"
FINAL = ROOT / "r15/A0-Route"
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
    assert lib == other and len(copper) == 31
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
        if key[0] == "FILL":
            assert key[1]=='a94a841ffebe8251' and key not in old and group[key]=='npu'
            assert obj['netName']=='VDD_NPU_S0' and obj['layerId']==1 and obj['fillStyle']=='SOLID' and obj['width']==0
            assert len(obj['path'])==1 and obj['path'][0][2]=='L'
            assert [round(x*.0254,5) for x in obj['path'][0] if x!='L']==[79.1,41,80.98,41,80.98,45.7,79.1,45.7,79.1,41]
        if key[0] == "POUR":
            profiles = {'71ee5c7dcdd5cd1a': [1315.748031, 1105.905512, 'L', 1433.858268, 987.795276, 2143.700787, 987.795276, 2160.629921, 970.866142, 2413.385827, 970.866142, 2456.692913, 927.559055, 2456.692913, 870.07874, 2492.125984, 834.645669, 2570.866142, 834.645669, 2594.488189, 858.267717, 2594.488189, 913.385827, 2620.07874, 938.976378, 2779.527559, 938.976378, 2779.527559, 881.889764, 2807.086614, 854.330709, 3078.740157, 854.330709, 3133.858268, 909.448819, 3133.858268, 1002.755906, 3216.535433, 1002.755906, 3393.700787, 1179.92126, 3393.700787, 1314.96063, 3372.047244, 1336.614173, 3330.314961, 1336.614173, 3330.314961, 1541.338583, 3389.76378, 1541.338583, 3411.417323, 1562.992126, 3411.417323, 1808.267717, 3199.606299, 1808.267717, 3199.606299, 1385.03937, 3076.771654, 1262.204724, 1688.976378, 1262.204724, 1688.976378, 1839.370079, 1903.149606, 1839.370079, 1903.149606, 2000.0, 1315.748031, 2000.0, 1315.748031, 1105.905512], '0a33db34309f3184': [1543.307087, 1287.401575, 'L', 1765.748031, 1287.401575, 1775.590551, 1277.559055, 1775.590551, 1165.354331, 2267.716535, 1165.354331, 2336.614173, 1234.251969, 2618.110236, 1234.251969, 2671.259843, 1287.401575, 3342.519685, 1287.401575, 3429.527559, 1374.409449, 3429.527559, 1636.220472, 3537.007874, 1636.220472, 3537.007874, 1802.362205, 3381.889764, 1802.362205, 3381.889764, 1702.362205, 3338.976378, 1659.448819, 3181.102362, 1659.448819, 3118.110236, 1596.456693, 3118.110236, 1501.181102, 1543.307087, 1501.181102, 1543.307087, 1287.401575], 'ad1c0e343507f68b': [1860.23622, 1935.03937, 'L', 1920.472441, 1874.80315, 1928.346457, 1874.80315, 1928.346457, 1985.03937, 1915.748031, 1985.03937, 1913.385827, 1982.677165, 1860.23622, 1982.677165, 1860.23622, 1935.03937], 'b1c0890abcf78cf0': [1939.76378, 2023.622047, 'L', 1939.76378, 1868.897638, 1903.543307, 1854.330709, 1903.543307, 1441.732283, 3354.330709, 1441.732283, 3407.874016, 1495.275591, 3407.874016, 1809.055118, 3556.692913, 1809.055118, 3556.692913, 1395.669291, 3491.338583, 1330.314961, 3388.976378, 1330.314961, 3213.779528, 1155.11811, 1460.629921, 1155.11811, 1389.76378, 1225.984252, 1389.76378, 2017.716535, 1448.818898, 2076.771654, 1448.818898, 2112.204724, 1474.409449, 2137.795276, 1722.440945, 2137.795276, 1753.937008, 2106.299213, 1753.937008, 2023.622047, 1939.76378, 2023.622047], '36bc04c3ca5aac09': [3398.425197, 1501.574803, 'L', 3348.425197, 1451.574803, 1911.417323, 1451.574803, 1911.417323, 1550.0, 1911.417323, 1550.0, 1911.417323, 1848.031496, 2001.574803, 1848.031496, 2001.574803, 1726.377953, 2177.165354, 1726.377953, 2334.645669, 1568.897638, 2709.448819, 1568.897638, 2807.086614, 1665.354331, 2885.826772, 1665.354331, 2885.826772, 1751.968504, 2941.732283, 1807.874016, 3398.425197, 1807.874016, 3398.425197, 1555.905512, 3398.425197, 1555.905512, 3398.425197, 1501.574803], 'b728bf3ac10e2134': [3192.913386, 1389.370079, 'L', 3072.440945, 1268.897638, 1698.818898, 1268.897638, 1698.818898, 1832.677165, 1911.023622, 1832.677165, 1911.023622, 1650.393701, 1915.748031, 1650.393701, 1915.748031, 1637.401575, 1919.685039, 1633.464567, 2026.771654, 1633.464567, 2026.771654, 1495.275591, 2978.740157, 1495.275591, 3081.889764, 1598.425197, 3081.889764, 1818.503937, 3192.913386, 1818.503937, 3192.913386, 1389.370079]}
            assert obj['path'] == [profiles[key[1]]] and not obj['keepIsland']
            if key[1] == 'ad1c0e343507f68b':
                assert key not in old and group[key]=='localbig'
                assert (obj['name'],obj['layerId'],obj['netName'])==('R15_VDD_CPU_BIG_L6',2,'VDD_CPU_BIG_S0')
                assert obj['pourType']['pourType']=='SOLID'
            else:
                assert group[key]=='boost'
                prior=content(old[key])[1]
                assert prior.keys()==obj.keys() and {k for k in obj if obj[k]!=prior[k]}=={'path'}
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
    required = {'localbig': {'boost'},'nv6': {'boost','localbig'}, 'clkgnd': {'network'},'npu': {'boost'}, 'clkgnd': {'network'},'npu': {'boost'}}
    for group_name, needs in required.items():
        if group_name in chosen and not needs <= chosen:
            parser.error(f"{group_name} requires {', '.join(sorted(needs))}")
    if chosen == set(groups):
        shutil.copytree(FINAL, target)
        print("Copied verified R15 including native copper")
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
