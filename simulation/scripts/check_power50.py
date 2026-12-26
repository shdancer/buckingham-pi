"""Audit the 50-page schematic export against 53-io-rc, including the fitted BOM."""
import argparse
import csv
import hashlib
import json
import re
from collections import Counter
from itertools import product
from pathlib import Path

from check_models import placements

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "simulation/netlists/A0"
CURRENT = BASE / "50-power"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(path):
    export = json.loads(path.read_text())
    components = export.pop("components")
    export.pop("projectId")
    parts = {}
    for comp in components.values():
        p = comp["props"]
        ref = p["Designator"]
        require(ref not in parts, ref)
        pins = {k: v["net"] for k, v in comp["pinInfoMap"].items()}
        parts[ref] = (p, pins)
    return parts, export


def check_snapshot():
    # sha256 of the exact archived inputs at faa9ef0. Never fall back silently.
    for name, digest in {
        "source.json": "1b2e0bb6225600a6455e5dc786c0ea2c9480f6231fce4137dd55d6593b063e5f",
        "bom.csv": "238642fb85168991619717e37143ef007cb67a68a14593bf49f03dca59ed7b52",
    }.items():
        require(hashlib.sha256((CURRENT / name).read_bytes()).hexdigest() == digest, name)
    print("50-power snapshot (faa9ef0), no live schematic or docs checks")


def check_bom(parts, snapshot=False, *, folder=CURRENT, expected=969):
    file = folder / "bom.csv"
    if not snapshot:
        require(file.read_bytes() == (ROOT / "docs/parts-a0.csv").read_bytes(), "BOM snapshot")
    rows = list(csv.reader(file.open(encoding="utf-8-sig")))[1:]
    by_ref = {}
    for row in rows:
        refs = row[1].split()
        require(len(refs) == int(row[2]), row[1])
        for ref in refs:
            require(ref not in by_ref, ref)
            by_ref[ref] = row
    fitted = {r for r, (p, _) in parts.items() if p["Add into BOM"] == "yes"}
    require(fitted == by_ref.keys() and len(fitted) == expected, "fitted parts")
    codes = {r: p["Supplier Part"] for r, (p, _) in parts.items() if p.get("Supplier Part")}
    if not snapshot:
        matched = list(csv.reader((ROOT / "docs/erc-match-a0.csv").open(encoding="utf-8-sig")))[1:]
        require({row[1]: row[2] for row in matched} == codes and len(matched) == len(codes), "ERC list")
    for ref, row in by_ref.items():
        p = parts[ref][0]
        require(p["Origin Footprint"] == row[7], "footprint " + ref)
        if ref in codes:
            require(row[6] == codes[ref], "supplier " + ref)
        elif ref != "U4":
            require(row[3] == p["Value"], "value " + ref)
    print(f"{len(rows)} BOM groups, {len(fitted)} fitted, {len(codes)} supplier IDs on drawing")


def check_enables():
    # kOhm, mA. S0 low, all resistors +/-1%. Worst sinking leakage into
    # U4301 PG (3 uA), the two EN pins (1 uA each), FLT and U4503 (1 + 5 uA).
    for fault in (False, True):
        cases = []
        for scales in product((.99, 1.01), repeat=6):
            up, pd, rs, sd, rf, fd = [x * y for x, y in zip((10, 100, 10, 100, 22, 100), scales)]
            g = 1 / up + 1 / pd + 1 / (rs + sd) + 1 / (rf if fault else rf + fd)
            sink = .004 + .001 * sd / (rs + sd) + (0 if fault else .006 * fd / (rf + fd))
            aux = (3.139 / up - sink) / g
            ssd = (aux - .001 * rs) * sd / (rs + sd)
            oc = 0 if fault else (aux - .006 * rf) * fd / (rf + fd)
            cases.append((aux, ssd, oc))
        aux, ssd, oc = map(min, zip(*cases))
        require(min(aux, ssd) > 1.2 and (fault or oc > 1.56), "auxiliary enables")
        print(f"FLT grounded={fault}: AUX_EN >= {aux:.3f}, SSD EN >= {ssd:.3f}, C_OC_N >= {oc:.3f} V")


def check(path, *, snapshot=False):
    if snapshot:
        require(path == CURRENT / "source.json", "snapshot requires archived export")
        check_snapshot()
    old, original_rules = load(BASE / "53-io-rc/source.json")
    new, rules = load(path)
    if not snapshot:
        refs, _ = placements(ROOT / "design/Buckingham-Pi")
        require(refs.keys() == new.keys(), "sheet/export designators")
        for r, (p, _) in new.items():
            require(refs[r][:2] == (" ".join(p.get("Value", "").split()), p.get("Manufacturer Part", "")), r)
    check_bom(new, snapshot)
    expected = {r for r in old if not re.fullmatch(r"[A-Z]+(?:4[6-8]|53)\d\d", r)}
    # The auxiliary branch reuses the exact QFN design from page 44, with one bulk capacitor.
    template = {r.replace("44", "53"): r for r in old if re.fullmatch(r"[A-Z]+44\d\d", r)
                and r not in {"C4404", "C4407"}}
    template["U5303"] = template.pop("U5301")
    require(expected | template.keys() == new.keys(), "wrong removals/additions")
    reroute = {
        "AUX_EN": "U4301.3 U1302.2 R1305.2 R1306.1 R2801.1 R2605.2",
        "VCC_3V3_S0": "R1305.1 R4509.1",
        "USB_RAW": "C2601.1 C2610.1 R2606.1 R2609.1 U2601.5 U2604.5",
        "C_FLT_OK": "U4504.6", "C_RST_OK": "U4504.3",
        "C_GATE": "U4505.5", "C_AUX": "R4509.2 TP4501.1",
    }
    edits = {pin: net for net, pins in reroute.items() for pin in pins.split()}
    for r, (p, pins) in new.items():
        orig, original_pins = old[template.get(r, r)]
        target = {i: (net.replace("SYS_", "USB_") if r in template else edits.get(f"{r}.{i}", net))
                  for i, net in original_pins.items()}
        require(pins == target, f"{r} {pins} expected {target}")
        for k in ("Manufacturer Part", "Footprint", "Symbol", "Supplier Part", "Add into BOM"):
            require(p.get(k) == orig.get(k), f"{r} {k}")
        value = {"R2605": "22k", "R2608": "100k", "R4509": "10k", "R5309": "1.2k"}.get(r, orig.get("Value"))
        require(value == p.get("Value"), r)
    n = sum(len(pins) for _, pins in new.values())
    nets = Counter(net for _, pins in new.values() for net in pins.values() if net)
    require(min(nets.values()) >= 2, "single-pin net")
    old_nets = original_rules["designRule"]["netRule"]
    original_rules["designRule"]["netRule"] = {
        net: old_nets.get(net, {"net": net, "ruleMap": {"TrackPhysics": ""}}) for net in nets
    }
    require(rules == original_rules, "unexpected rule, differential pair or class change")
    print(f"{len(new)} parts, {n} pins, {len(nets)} named nets, all pin changes accounted for")
    check_enables()
    for rail, current, ron in [("53-io-rc", 3.475, .020), ("50-power", 0, 0)]:
        low = 4.977 - current * ron - .9 * (.045 + 2 * .040)
        print(f"{rail} Type-C low {low:.4f} V, margin {(low-4.75)*1000:.1f} mV before copper/ripple")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", nargs="?", type=Path, default=CURRENT / "source.json")
    parser.add_argument("--snapshot", action="store_true", help="verify archived 50-power only")
    args = parser.parse_args()
    check(args.export, snapshot=args.snapshot)
