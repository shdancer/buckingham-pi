"""Check the A0 snapshot and SPICE structure without executing any netlist."""
import argparse
import csv
import io
import json
import re
from collections import Counter, defaultdict
from decimal import Decimal
from pathlib import Path

SIM = Path(__file__).resolve().parents[1]
ROOT = SIM.parent
MODELS = SIM / "models"
ASSIGN = {
    "2.54-1*3P针": "BP_HDR",
    "RK806S-5": "BP_RK806S5",
    "SGM2590DXN5G/TR": "BP_SGM2590D", "TPS259474ARPWR": "BP_TPS259474A",
    "TMI3112H": "BP_TMI3112H",
    "TMI3255S": "BP_TMI3255S", "PESD5V5C1BLYL": "BP_PESD5V5C1BL",
    "SMAJ13CA": "BP_SMAJ13CA", "SS34": "BP_SS34_MDD", "1N5819WS": "BP_1N5819WS",
    "HCM0703-4R7-R": "BP_HCM0703_4R7", "X252024MOB4SI": "BP_X252024MOB4SI",
    "NX2520SA-26MHZ-STD-CSX-1": "BP_NX2520SA_26", "TS-1088R-02026": "BP_TS1088",
    "TF-01A": "BP_TF01A", "2.54-1*3P": "BP_HDR", "DC-005-5A-2.5": "BP_DC005",
}
VENDOR = {"TPS22918DBVR": "TPS22918_TRANS", "TPS2553QDBVRQ1": "TPS2553_TRANS",
          "TPS7A9101DSKR": "TPS7A91_TRANS",
          "SN74LVC1T45DBVR": "SN74LVC1T45", "SN74LVC1G07DBVR": "SN74LVC1G07"}
ASSIGN.update(VENDOR)
# Part-specific limits and sources are in models/interfaces.md.
CONTACTS = {
    "GT-USB-7092A": ("40m", "Type-C 单触点上限"),
    "UEA1913-40063-4F": ("30m", "仅电源和地，其他触点改 50m"),
    "USB-A-D-S-B-TH": ("30m", "每层独立，电源触点扫描假设"),
    "1-2199230-5": ("55m", "单触点，TE 系列上限参考"),
    "HDMI-001C": ("30m", "单触点上限"),
    "20449-001E": ("20m", "单触点初始上限，无射频参数"),
    "X2530WV-2x20-PTSN": ("20m", "单触点初始上限"),
    "X2530WV-2x18-PTSN": ("10m", "单触点初始上限"),
}
INTERFACES = {
    "ESDA7P120-1U1M": ("BP_ESDA7P120", "a0-45/surge.cir 正向浪涌折线"),
    "R6RL010471C077MH0XX": ("BP_RL470", "a0-45/surge.cir 单颗储能"),
    "SMAJ20A": ("BP_SMAJ20A", "仅正向 VBUS 浪涌"),
    "TPS259470ARPWR": ("BP_TPS259470A", "a0-45/typec.cir 正向近似，反向另测"),
    "TLV9021DBVR": ("BP_TLV9021", "a0-45/typec.cir 开漏比较器"),
    "SN74LVC2G17DBVR": ("BP_LVC17", "a0-45/typec.cir 实例化两路"),
    "SN74LVC3G17DCUR": ("BP_LVC17", "a0-45/typec.cir 实例化三路"),
    "74LVC1G11GW,125": ("BP_LVC11", "a0-45/typec.cir 三输入与"),
    "SN74LVC1G74DCUR": ("BP_LVC74", "a0-45/typec.cir 异步清零"),

    "3225-25-12-10-10/4B": ("BP_LIMING_25M", "1、3 脚 BVD，动参数待测"),
    "01EC1801": ("BP_01EC1801", "有极性铝电解，120 Hz 损耗上界估算，ESR 待测"),
    "ESD73034D-ES": ("BP_ESD73034D_ES", "四通道端口负载，触发后另用 POST"),
    "HUSB311BLA": ("BP_HUSB311BLA", "外设角色与中断由外部激励"),
    "CH334H": ("BP_CH334H", "3.3 V 负载、复位上拉与晶振端口"),
    "X322512MSB4SI": ("BP_X322512MSB4SI", "BVD 负载牵引，动参数待测"),
    "AMDLA7030Q-3R3MT": ("BP_AMDLA7030Q_3R3MT", "低偏置串联 RL"),
    "RTL8211F-CG": ("BP_RTL8211F_CG", "供电与复位负载，1 A 为压力测试"),
    "HR911130C": ("BP_HR911130C", "四对绕组与中心抽头，忽略共模扼流圈及 LED"),
    "FTC252012S2R2MBCA": ("BP_FTC252012S2R2MBCA", "低偏置串联 RL"),
    "WNM6002-3/TR": ("BP_WNM6002_3", "仅开关与寄生电容"),
    "B5819W": ("BP_B5819W_JD", "1 脚阴极，低电流压降待实测"),
    "2SK3018": ("BP_2SK3018_SLK", "Slkor 低速开关，阈值需扫描"),
    "AP6275S": ("BP_AP6275S", "仅峰值负载与使能条件"),
    "QT252S-37.400MEEJ-T": ("BP_QT252S_37M4", "候选温区待核，动参数待测"),
    "TPS22975DSGR": ("BP_TPS22975", "自建带放电版本，C3712 折入 tr1090，不可用 N 型替换"),
    "KT-0603R": ("BP_KT0603R", "红灯 25 °C 正向曲线"),
    "KT-0805G": ("BP_KT0805G", "绿灯 25 °C 正向曲线"),
}
for suffix in ("R24MBCD", "R47MBCA", "1R0MBCA"):
    part = "FTC252012S" + suffix
    ASSIGN[part] = "BP_" + part


def require(ok, message):
    if not ok:
        raise ValueError(message)


def magnitude(value, kind):
    unit = {"R": "[RΩ]?", "C": "F?", "L": "H?", "Y": "Hz"}[kind]
    match = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([pnuµμmkM]?)" + unit + r"(?:\s+.*)?", value)
    require(match, "unrecognized value " + value)
    power = {"p": -12, "n": -9, "u": -6, "µ": -6, "μ": -6, "m": -3, "": 0, "k": 3, "M": 6}
    return Decimal(match[1]).scaleb(power[match[2]])


def placements(project):
    refs = {}
    pages = defaultdict(list)
    for file in sorted((project / "sch").rglob("*.esch2")):
        attrs = defaultdict(dict)
        for line in file.read_text().splitlines():
            if '"type":"ATTR"' in line:
                obj = json.loads(line.split("||", 1)[1].rstrip("|"))
                attrs[obj["parentId"]][obj["key"]] = obj.get("value")
        for item in attrs.values():
            if "Device" not in item or "Designator" not in item:
                continue
            ref = item["Designator"]
            entry = (" ".join((item.get("Value") or "").split()), item.get("Manufacturer Part", ""),
                     item.get("Assembly", ""), item.get("Supplier Part", ""))
            require(refs.setdefault(ref, entry) == entry, "conflicting parts " + ref)
            pages[ref].append(file.name[:2])
    return refs, pages


def coverage(known, project, bom):
    refs, pages = placements(project)
    parts = {}
    with bom.open(encoding="utf-8-sig") as src:
        for row in csv.DictReader(src):
            ids = row["位号"].split()
            require(len(ids) == int(row["数量"]), row["位号"])
            for ref in ids:
                require(ref not in parts and ref in refs, ref)
                parts[ref] = row
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\n")
    writer.writerow(["位号", "页", "图纸标称", "清单状态", "候选型号", "子电路", "实例参数", "限制或替代"])
    totals = Counter()
    for ref, (value, mpn, assembly, supplier) in refs.items():
        args = model = note = ""
        item = parts.get(ref, {})
        part = item.get("候选型号", "")
        state = item.get("A0 核对状态", "")
        if ref in {"MH2801", "MH2802"} and not item:
            state, note = "接地孔", "机械安装孔，不建单独模型"
        elif not item:
            require(assembly == "DNP" or ref.startswith("TP"), "no BOM row for " + ref)
            state = "不装" if assembly == "DNP" else "测试点"
        else:
            require(assembly != "DNP", ref)
            require(not mpn or mpn == part, "MPN mismatch " + ref)
            require(not supplier or supplier == item["立创编号"], "supplier mismatch " + ref)
            label = " ".join(item["图纸标称"].split())
            if value != label:
                # Vendor symbols may expose only a rating or an empty Value field.
                require(mpn and mpn == part, "unbound value mismatch " + ref)
                if ref[0] in "RCLY":
                    require(magnitude(value, ref[0]) == magnitude(label, ref[0]), "value mismatch " + ref)
                value = label
            if ref in {"U1", "U3", "U4"}:
                note = "不建芯片模型，仅检查外围电路"
            elif ref == "D202" and part == "5 V TVS":
                note = "待选型，必装，禁止代用 D1201"
            elif part == "DC-S019A-D025-10A":
                model, args, note = "BP_DC005", "rc=30m", "沿用插座拓扑，正负每触点 30 mΩ 压力场景，外壳另接地"
            elif part == "0451010.MRL":
                model, args, note = "BP_R", "rval=5.6m", "仅标称冷阻，不预测熔断"
            elif ref == "U4401" and part == "TPS259474ARPWR":
                model, args, note = "BP_TPS259474A", "itrip=4.90 cit=1n cdv=4.7n", "仅平均模型。过压及启动请看 a0-45 专项用例"
            elif part in CONTACTS:
                rc, note = CONTACTS[part]
                model, args = "BP_HDR", "rc=" + rc
            elif part in INTERFACES:
                model, note = INTERFACES[part]
            elif ref.startswith(("R", "C")):
                val = value.split()[0].rstrip("*").replace("M", "meg").rstrip("R")
                require(re.fullmatch(r"[0-9.]+(meg|[pnumk])?", val), ref)
                if ref.startswith("R"):
                    model = "BP_R"
                    args = "rval=" + (val if val != "0" else "1m")
                    if val == "0":
                        note = "1 mΩ 是数值占位，压降需换成实测阻值"
                else:
                    model, args = "BP_MLCC", "cnom=" + val
                    note = "标称值，未计偏压降额"
                    if ref == "C3712":
                        note = "BP_TPS22975 中已折入 tr1090，独立 CT 引脚模型才外接"
                    if part.startswith("CL"):
                        note = "可改用 Samsung/" + part[:-1] + "_*，按偏压选一个，勿并接"
                    if part in {"GRM033R60J105MEA2D", "GRM033R61A104KE15D", "GRM033R61A105ME44D"}:
                        note = "可改用 Murata/" + part[:-1] + ".mod，仅 0 V、25 °C 小信号"
            else:
                model = ASSIGN.get(part, ASSIGN.get(ref, ""))
                require(model, "no model for " + ref)
                if part in VENDOR:
                    note = {"TPS2553_TRANS": "TI 通用版，需复核 Q1 与 PWPD 端",
                            "TPS7A91_TRANS": "SBVM661，11 端顺序见第 42 页说明，另有 BP_TPS7A91",
                            "SN74LVC1G07": "仅按 SCAM106 四端口映射，需外接上拉"}.get(
                                model, "TI 原厂库，需单独导入")
                elif ref == "U1201":
                    note = "独立行为模型"
            for name in model.split():
                require(name in VENDOR.values() or name.lower() in known, name)
                if args:
                    passed = {v.split("=")[0].lower() for v in args.split()}
                    require(passed <= known[name.lower()][1], ref + " " + args)
        totals[state] += 1
        writer.writerow([ref, " ".join(sorted(set(pages[ref]))), value, state, part, model, args, note])
    print(len(refs), "placements", dict(totals))
    return buf.getvalue()


def statements(path):
    lines = []
    for raw in path.read_text().lower().splitlines():
        s = raw.strip()
        if s.startswith("+"):
            lines[-1] += " " + s[1:]
        elif s and not s.startswith("*"):
            lines.append(s)
    return lines


def check_decks(data, netlist):
    rows = {row["位号"]: row for row in csv.DictReader(io.StringIO(data))}
    count = 0
    for path in (SIM / "validation").rglob("*.cir"):
        for line in statements(path)[1:]:
            fields = line.split()
            ref = fields[0].upper()
            if re.fullmatch(r"[RC]\d{3,}", ref):
                expected = rows[ref]["实例参数"].split("=")[-1]
                require(len(fields) == 4 and fields[3] == expected, f"{path}: {line} vs {expected}")
                count += 1
    print(count, "numbered R/C instances match placement parameters")
    if not netlist:
        return
    obj = json.loads(netlist.read_text(encoding="utf-8-sig"))
    if "value" in obj:
        obj = json.loads(obj["value"])
    pins = {part["props"]["Designator"]: {int(k): p["net"] for k, p in part["pinInfoMap"].items()
                                          if k.isdigit()} for part in obj["components"].values()}
    require(rows.keys() == pins.keys(), "netlist designators differ from design")
    # Match the two independent page 42 decks against the exported physical pin numbers.
    labels = dict(zip("pre en85 en18 out85 out18 pg85 pg18 nr85 nr18 fb85 fb18 0 pull nv85 nv18".split(),
                      "PRE_PLDO_2V16 VCCA_1V8_S0 PHY_EN18 PHY_0V85 PHY_1V8 PHY_PG85 PHY_PG18 "
                      "PHY_NR85 PHY_NR18 PHY_FB85 PHY_FB18 GND VCCA_3V3_S0 NV_AVDD_0V85 NV_AVDD_1V8".split()))
    refs = {r for r in rows if rows[r]["页"] == "42" and not r.startswith("TP")}
    for deck in ("analog-rails.cir", "compat/tps7a91.cir"):
        seen = set()
        for line in statements(SIM / "validation" / deck):
            device, *fields = line.split()
            ref = device.upper().removeprefix("X")
            if ref not in refs:
                continue
            seen.add(ref)
            if ref.startswith("U"):
                order = {"bp_tps7a91": [9, 7, 1, 3, 5, 8, 4],
                         "tps7a91_trans": [9, 10, 7, 1, 2, 3, 5, 8, 4, 6, 11]}[fields[-1]]
                require(pins[ref][9] == pins[ref][10] and pins[ref][1] == pins[ref][2]
                        and pins[ref][4] == pins[ref][6] == pins[ref][11] == "GND", ref)
            else:
                order = [1, 2]
            require([labels[v] for v in fields[:-1]] == [pins[ref][i] for i in order], deck + " " + ref)
        require(seen == refs, str(refs ^ seen))
    print(len(refs), "page 42 parts match both LDO decks")


def structures():
    defs, uses = {}, []
    paths = []
    for line in statements(MODELS / "buckingham.lib"):
        directive, file = line.split()
        require(directive == ".include", line)
        paths.append(SIM / file)
    tests = sorted((SIM / "validation").glob("*.cir"))
    for path in paths + tests:
        scope, names = None, set()
        lines = statements(path)
        if path in tests:
            require(lines[-1] == ".end" and ".include models/buckingham.lib" in lines, path)
            lines = lines[1:]
        for line in lines:
            require(line.count("(") == line.count(")") and line.count("{") == line.count("}"), line)
            fields = line.split()
            key = fields[0]
            if key == ".subckt":
                scope_name = fields[1]
                require(scope is None and scope_name not in defs, line)
                scope = scope_name
                names = set()
                stop = fields.index("params:") if "params:" in fields else len(fields)
                pins = fields[2:stop]
                require(len(set(pins)) == len(pins), line)
                defs[scope] = (len(pins), {p.split("=")[0] for p in fields[stop+1:]})
            elif key == ".ends":
                require(fields[1] == scope, line)
                scope = None
            elif not key.startswith("."):
                require(scope or path in tests, path)
                require(key not in names, "duplicate " + line)
                if key.startswith("k"):
                    # Each magnetic coupling refers to two previously declared windings.
                    require(len(fields) == 4 and fields[1] != fields[2] and
                            all(x.startswith("l") and x in names for x in fields[1:3]), line)
                names.add(key)
                if key.startswith("x"):
                    i = next((i for i, v in enumerate(fields) if "=" in v), len(fields))
                    uses.append((fields[i-1], i-2, {s.split("=")[0] for s in fields[i:]}, line))
        require(scope is None, path)
    for target, count, params, line in uses:
        n, allowed = defs[target]
        require(n == count and params <= allowed, line)
    # Self-contained decks for direct import in the EDA plugin, outside buckingham.lib.
    for file in ("surge.cir", "typec.cir"):
        deck = statements(SIM / "validation/a0-45" / file)
        for card in deck:
            if not card.startswith(".subckt bp_"):
                continue
            _, name, *pins = card.split()
            stop = pins.index("params:") if "params:" in pins else len(pins)
            require(name not in defs and ".ends " + name in deck, card)
            defs[name] = (stop, {v.split("=")[0] for v in pins[stop+1:]})
            for statement in deck:
                tokens = statement.split()
                if tokens[0].startswith("x") and name in tokens:
                    i = tokens.index(name)
                    args = {v.split("=")[0] for v in tokens[i+1:]}
                    require(i-1 == stop and args <= defs[name][1], statement)
                    uses.append((name, i-1, args, statement))
    with (MODELS / "parameters.csv").open(encoding="utf-8-sig") as src:
        rows = list(csv.reader(src))[1:]
        require(all(len(row) == 4 and all(row) for row in rows), "missing parameter metadata")
        require({row[0].lower() for row in rows} == set(defs), "parameter model list changed")
    require(set(defs) == {t[0] for t in uses}, "subcircuit with no fixture or caller")
    print(len(defs), "subcircuits,", len(uses), "calls,", len(tests), "fixtures")
    # The placement table may supply values even if the fixture uses defaults.
    for part, (model, _) in INTERFACES.items():
        require(model.lower() in defs, part)
    require("rc" in defs["bp_hdr"][1], "contact model needs rc")
    return defs


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, default=ROOT / "design/Buckingham-Pi")
    parser.add_argument("--parts", type=Path, default=ROOT / "docs/parts-a0.csv")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--netlist", type=Path, help="also compare page 42 to exported LCEDA JSON")
    parser.add_argument("--write", action="store_true", help="refresh the reviewed placement map")
    args = parser.parse_args()
    if args.write and (args.project != ROOT / "design/Buckingham-Pi" or
                       args.parts != ROOT / "docs/parts-a0.csv") and not args.output:
        parser.error("use --output for an alternate snapshot")
    data = coverage(structures(), args.project, args.parts)
    check_decks(data, args.netlist)
    dest = args.output or MODELS / "coverage.csv"
    if args.write:
        dest.write_text(data, encoding="utf-8-sig")
    require(dest.read_text(encoding="utf-8-sig") == data, "coverage.csv needs review")
