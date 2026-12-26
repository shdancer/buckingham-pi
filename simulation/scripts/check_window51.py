"""Verify the TPS3700 variant and unchanged NVMe / Type-C logic against 05edc3f5."""
import argparse
import hashlib
from collections import Counter

from check_power51 import BASE, NEW, ROOT, check as check_previous, check_bom, load, placements, require

WINDOW = BASE / "51-window"


def check(snapshot=False):
    check_previous(snapshot=True)
    for name, digest in {
        "source.json": "55e4c728678c8febf6a9265fd6409f00d456a54dbabc1eca92b5e87eec993243",
        "bom.csv": "f5046b3e1c53549e5108057345fad10c1108067c7ad5b2a6ef6e565b987670fe"
    }.items():
        require(hashlib.sha256((WINDOW/name).read_bytes()).hexdigest() == digest, name)
    old, before = load(NEW / "source.json")
    new, rules = load(WINDOW / "source.json")
    require(old.keys() | {"R5412"} == new.keys(), "window references")
    updated = {"R5307":"4.7k", "R5401":"120k 0.1%", "R5403":"1.8k", "R5412":"1.2k"}
    changes = {"R5307.1":"VCC_3V3_S0", "R5401.2":"C_WIN_TAP", "R5402.1":"C_RAW_OV",
               "R5403.1":"C_RAW_SNS", "R5403.2":"C_RAW_OV"}
    special = {"U5401":"C_PATH_OK GND C_RAW_SNS C_RAW_OV VCC_3V3_S3 C_PATH_OK",
               "R5412":"C_WIN_TAP C_RAW_SNS"}
    require(new["U5401"][0]["Supplier Part"]=="C33002" and
            new["U5401"][0]["Manufacturer Part"]=="TPS3700DDCR", "U5401")
    for ref,(props,pins) in new.items():
        if ref not in special:
            prev, nets = old[ref]
            for key in ["Manufacturer Part","Supplier Part","Footprint","Symbol","Add into BOM"]:
                require(prev.get(key)==props.get(key), f"{ref} {key}")
            expected = {p: changes.get(f"{ref}.{p}", "C_PATH_OK" if n in {"C_RAW_OK","C_MR_N"} else n)
                        for p,n in nets.items()}
        else:
            expected = {str(i):n for i,n in enumerate(special[ref].split(), 1)}
        require(pins==expected, ref)
        if ref != "U5401":
            value = updated[ref] if ref in updated else old[ref][0].get("Value")
            require(props.get("Value")==value, ref)
    counts = Counter(n for _, pins in new.values() for n in pins.values())
    total = sum(counts.values())
    nc = counts.pop("")
    require(min(counts.values())>=2, "single pin")
    prev = before["designRule"]["netRule"]
    before["designRule"]["netRule"] = {n:prev.get(n, {"net":n,"ruleMap":{"TrackPhysics":""}}) for n in counts}
    require(before==rules, "class, length, pair or routing rule changes")
    if not snapshot:
        refs,pages = placements(ROOT/"design/Buckingham-Pi")
        require(refs.keys()==new.keys() and pages["R5412"]==["54"], "live drawing")
        for ref,(props,_) in new.items():
            require(refs[ref][:2]==(" ".join(props.get("Value","").split()),
                                    props.get("Manufacturer Part","")),ref)
    check_bom(new,snapshot,folder=WINDOW,expected=993)
    print(f"51-window {len(new)} parts, {total} pins, {len(counts)} named nets, {nc} NC")


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--snapshot",action="store_true")
    check(parser.parse_args().snapshot)
