"""Optional plot after typec50.py --snapshot and recovery51.py. Requires matplotlib."""
import argparse
import os
from pathlib import Path

sim = Path(__file__).resolve().parents[1]
os.environ["MPLCONFIGDIR"] = str(sim / "results" / "mpl")
os.environ["BP_RESULT"] = "recovery51"
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from core_util import readraw

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--window", action="store_true", help="compare 51-window to 51-recovery")
window = parser.parse_args().window
fig, axes = plt.subplots(2, 2, figsize=(11, 6), layout="constrained")
colors = ["#ae480b", "#006962", "#485889"]
cases = [
    ("A   Overvoltage after AUX release", 22, "VBUS (V)",
     [("50 / OV at 9 ms", "typec50/ov", "v(vbus)"), ("51 / same input", "recovery51/ov", "v(vbus)")]),
    ("B   Board current into 4.9 V peer", 24, "Current (A)",
     [("50 / lost RAW", "typec50/raw-return-4.9", "i(vpeer)"),
      ("51 / same input", "recovery51/return-4.9", "i(vpeer)")]),
    ("C   Early OV at 4 ms, no PG or FLT report", 19, "Voltage (V)",
     [("USB_RAW", "recovery51/early-ov-4", "v(usb)"),
      ("VBUS", "recovery51/early-ov-4", "v(vbus)"), ("C_GATE", "recovery51/early-ov-4", "v(gate)")]),
    ("D   SSD restart, host held high", 900, "Voltage (V)",
     [("SSD_3V3", "recovery51/nv-300", "v(ssd)"), ("PERST#", "recovery51/nv-300", "v(perst)")])]
if window:
    cases = [
        ("A   5.8 V during initial inrush", 19, "VBUS (V)",
         [("TPS3808", "recovery51/early-ov-4", "v(vbus)"),
          ("TPS3700", "window51/early", "v(vbus)")]),
        ("B   Missing PG and FLT, external 4.9 V", 19, "Current into peer (A)",
         [("TPS3808", "recovery51/overlap-missed-flt", "i(vpeer)"),
          ("TPS3700", "window51/peer", "i(vpeer)")]),
        ("C   5.34 V, opposing threshold corners", 19, "VBUS (V)",
         [("Early OV", "window51/near", "v(vbus)"),
          ("Early OV + PG low", "window51/near-pg", "v(vbus)")]),
        ("D   Normal shutdown and retry at 30 ms", 40, "Voltage (V)",
         [("Request", "window51/retry-30", "v(req)"),
          ("C_PATH_OK", "window51/retry-30", "v(path)"),
          ("VBUS", "window51/retry-30", "v(vbus)")])]
for ax, (title, end, ylabel, signals) in zip(axes.flat, cases):
    for i, (label, file, key) in enumerate(signals):
        d = readraw(sim / "results" / (file + ".raw"))["time"]
        ax.plot(d["time"]*1000, d[key], label=label, lw=2, color=colors[i], ls=["-", "--", ":"][i])
    ax.set(xlim=(0,end), xlabel="Time (ms)", ylabel=ylabel)
    ax.spines[["top","right"]].set_visible(False)
    ax.grid(color="#dce4e9", lw=.65)
    ax.legend(loc="lower center", bbox_to_anchor=(.5,1), ncol=len(signals), frameon=False, fontsize=9)
    if title.startswith("B "):
        ax.set_xlim(14.5, end)
        ax.set_ylim(-.08, 1)
    ax.set_title(title, loc="left", y=1.15, fontsize=12, weight="bold")
name = "51-window/window.png" if window else "51-recovery/recovery.png"
fig.savefig(sim / "reports/A0" / name, dpi=130)
