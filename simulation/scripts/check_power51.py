"""Pin-by-pin contract for the P54 fault recovery tests, relative to faa9ef0."""
import argparse
import hashlib
from collections import Counter

from check_power50 import BASE, CURRENT, ROOT, check_bom, check_snapshot, load, placements, require

NEW = BASE / "51-recovery"
# Ordered by physical pin number, '-' denotes NC. Supplier IDs for fitted silicon.
ADDED = """
U5401 C19653 C_RAW_OK GND C_MR_N - C_RAW_SNS VCC_3V3_S3
U5402 C32712901 C_MR_N GND C_AREF C_ATIME VCC_3V3_S3
U5403 C19653 NV_PG GND VCC_3V3_S3 NV_CT NV_SNS VCC_3V3_S3
U5404 C282348 NV_RST_1V8 GND C_RST_OK NV_RST_SAFE VCC_1V8_S0 NV_READY
U5405 C10429 C_RAW_OK GND NV_PG NV_READY VCC_3V3_S3 C_GUARD_OK
D5401 C391389 C_ATIME C_AUX
C5401 100n VCC_3V3_S3 GND
C5402 100n VCC_3V3_S3 GND
C5403 100n C_ATIME GND
C5404 100n VCC_3V3_S3 GND
C5405 100n VCC_1V8_S0 GND
C5406 100n VCC_3V3_S3 GND
R5401 100k_0.1% USB_RAW C_RAW_SNS
R5402 10k_0.1% C_RAW_SNS GND
R5403 4.7k VCC_3V3_S0 C_RAW_OK
R5404 10k C_AUX C_AREF
R5405 22k VCC_3V3_S0 C_AREF
R5406 200k C_MR_N C_AREF
R5407 200k C_GATE C_ATIME
R5408 75k_0.1% SSD_3V3 NV_SNS
R5409 12k_0.1% NV_SNS GND
R5410 100k VCC_3V3_S3 NV_CT
R5411 4.7k VCC_3V3_S3 NV_PG
"""
EDITS = {"U2701.3": "NV_RST_SAFE", "R2605.2": "C_GUARD_OK", "U5303.3": "C_MR_N",
         "R5307.1": "VCC_3V3_S3", "R5307.2": "C_MR_N", "R5308.1": "C_MR_N",
         "TP5303.1": "C_MR_N"}
VALUES = {"R5307": "10k", "R5308": "100k", "R4509": "4.7k"}


def check(snapshot=False):
    check_snapshot()
    for name, digest in {
        "source.json": "05edc3f5f4766bc74b90a2080c8a31e12b1571e2bee9c93548a621f81b8aa019",
        "bom.csv": "bdb6926794653b25d85d81e27a112a6d01a36746c687a04cd6f361aac7e47bb7",
    }.items():
        require(hashlib.sha256((NEW / name).read_bytes()).hexdigest() == digest, name)
    old, prev = load(CURRENT / "source.json")
    new, rules = load(NEW / "source.json")
    added = set()
    for line in ADDED.strip().splitlines():
        ref, value, *nets = line.split()
        added.add(ref)
        props, pins = new[ref]
        key = "Supplier Part" if ref[0] in "UD" else "Value"
        require(props[key] == value.replace("_", " "), ref)
        require(pins == {str(i): ("" if n == "-" else n) for i,n in enumerate(nets, 1)}, ref)
    require(old.keys() | added == new.keys(), "unaccounted designators")
    for ref, (props, pins) in old.items():
        now, actual = new[ref]
        for key in ["Manufacturer Part", "Supplier Part", "Footprint", "Symbol", "Add into BOM"]:
            require(now.get(key) == props.get(key), f"{ref} {key}")
        require(now.get("Value") == VALUES.get(ref, props.get("Value")), ref)
        require(actual == {p: EDITS.get(f"{ref}.{p}", n) for p,n in pins.items()}, ref)
    counts = Counter(n for _, pins in new.values() for n in pins.values())
    total = sum(counts.values())
    nc = counts.pop("")
    require(min(counts.values()) >= 2, "dangling named net")
    oldrules = prev["designRule"]["netRule"]
    prev["designRule"]["netRule"] = {
        n: oldrules.get(n, {"net": n, "ruleMap": {"TrackPhysics": ""}}) for n in counts}
    require(rules == prev, "changed net rules or pair/group definitions")
    if not snapshot:
        refs, pages = placements(ROOT / "design/Buckingham-Pi")
        require(refs.keys() == new.keys(), "live references")
        for ref, (props, _) in new.items():
            require(refs[ref][:2] == (" ".join(props.get("Value", "").split()),
                                     props.get("Manufacturer Part", "")), ref)
        require(all(pages[r] == ["54"] for r in added), "P54")
    check_bom(new, snapshot, folder=NEW, expected=992)
    print(f"51-recovery {len(new)} parts, {total} pins, {len(counts)} named nets, {nc} NC")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot", action="store_true", help="skip live drawing and docs checks")
    check(parser.parse_args().snapshot)
