import pyvisa
import numpy as np
import pandas as pd
import time
import os
from datetime import datetime
import matplotlib.pyplot as plt
import math

# =====================================================
# USER SETTINGS
# =====================================================

sample_name = input(
    "\nEnter Sample Name: "
).strip()

N_AVG = 5

freqs = np.logspace(
    np.log10(20),
    np.log10(200000),
    200
)

# =====================================================
# SAVE LOCATION
# =====================================================

desktop = os.path.join(
    os.path.expanduser("~"),
    "Desktop"
)

main_folder = os.path.join(
    desktop,
    "electrode_characterization_LCR"
)

os.makedirs(
    main_folder,
    exist_ok=True
)

sample_folder = os.path.join(
    main_folder,
    sample_name
)

os.makedirs(
    sample_folder,
    exist_ok=True
)


timestamp = datetime.now().strftime(
    "%Y%m%d_%H%M%S"
)

csv_filename = os.path.join(
    sample_folder,
    f"{sample_name}_{timestamp}.csv"
)

# =====================================================
# CONNECT TO LCR
# =====================================================

rm = pyvisa.ResourceManager()

lcr = rm.open_resource(
    "USB0::0x2A8D::0x2F01::MY54415004::INSTR"
)

lcr.timeout = 30000

print("\nConnected Instrument:")
print(lcr.query("*IDN?"))

# =====================================================
# INSTRUMENT CONFIGURATION
# =====================================================

print("\nConfiguring Instrument...")

lcr.write(":FUNC:IMP ZTD")
lcr.write(":VOLT 0.1")
lcr.write(":APER LONG")

# =====================================================
# DATA STORAGE
# =====================================================

rows = []

print("\nStarting Sweep...\n")

# =====================================================
# SWEEP LOOP
# =====================================================

for i, freq in enumerate(freqs, start=1):

    lcr.write(f":FREQ {freq}")

    time.sleep(0.5)

    z_values = []
    phase_values = []

    for _ in range(N_AVG):

        response = lcr.query(":FETCh?")

        values = response.strip().split(",")

        z = float(values[0])
        phase = float(values[1])

        z_values.append(z)
        phase_values.append(phase)

        time.sleep(0.1)

    # Statistics

    z_mean = np.mean(z_values)
    z_std = np.std(z_values)

    phase_mean = np.mean(phase_values)
    phase_std = np.std(phase_values)

    z_cv = (z_std / z_mean) * 100

    phase_rad = math.radians(phase_mean)

    r = z_mean * math.cos(phase_rad)

    x = z_mean * math.sin(phase_rad)

    row = {
        "Frequency_Hz": freq,
        "R_Ohm": r,
        "X_Ohm": x,

        "Z1_Ohm": z_values[0],
        "Z2_Ohm": z_values[1],
        "Z3_Ohm": z_values[2],
        "Z4_Ohm": z_values[3],
        "Z5_Ohm": z_values[4],

        "Z_Mean_Ohm": z_mean,
        "Z_STD_Ohm": z_std,
        "Z_CV_Percent": z_cv,
        

        "Phase1_Deg": phase_values[0],
        "Phase2_Deg": phase_values[1],
        "Phase3_Deg": phase_values[2],
        "Phase4_Deg": phase_values[3],
        "Phase5_Deg": phase_values[4],

        "Phase_Mean_Deg": phase_mean,
        "Phase_STD_Deg": phase_std
    }

    rows.append(row)

    print(
    f"[{i}/{len(freqs)}] "
    f"{freq:9.1f} Hz | "
    f"Z = {z_mean:10.2f} Ω | "
    f"CV = {z_cv:.5f}%"
)

# =====================================================
# CLOSE CONNECTION
# =====================================================

lcr.close()

# =====================================================
# SAVE CSV
# =====================================================

df = pd.DataFrame(rows)

df.to_csv(
    csv_filename,
    index=False
)

# =====================================================
# REPORT GENERATION
# =====================================================

avg_cv = df["Z_CV_Percent"].mean()

max_cv = df["Z_CV_Percent"].max()

worst_freq = df.loc[
    df["Z_CV_Percent"].idxmax(),
    "Frequency_Hz"
]

min_impedance = df["Z_Mean_Ohm"].min()

max_impedance = df["Z_Mean_Ohm"].max()

report_path = os.path.join(
    sample_folder,
    f"{sample_name}_Report.txt"
)

with open(report_path, "w") as report:

    report.write(
        "=====================================\n"
    )

    report.write(
        "ELECTRODE CHARACTERIZATION REPORT\n"
    )

    report.write(
        "=====================================\n\n"
    )

    report.write(
        f"Sample Name : {sample_name}\n"
    )

    report.write(
        f"Date : {datetime.now()}\n\n"
    )

    report.write(
        f"Frequency Range : {freqs[0]:.2f} Hz to {freqs[-1]:.2f} Hz\n"
    )

    report.write(
        f"Number of Points : {len(freqs)}\n"
    )

    report.write(
        f"Averages per Point : {N_AVG}\n\n"
    )

    report.write(
        f"Average CV (%) : {avg_cv:.6f}\n"
    )

    report.write(
        f"Maximum CV (%) : {max_cv:.6f}\n"
    )

    report.write(
        f"Worst Frequency (Hz) : {worst_freq:.2f}\n\n"
    )

    report.write(
        f"Maximum Impedance (Ohm) : {max_impedance:.2f}\n"
    )

    report.write(
        f"Minimum Impedance (Ohm) : {min_impedance:.2f}\n"
    )

    
# =====================================================
# COMBINED BODE PLOT
# =====================================================

fig, ax = plt.subplots(
    2,
    1,
    figsize=(10,8),
    sharex=True
)

# Impedance

ax[0].semilogx(
    df["Frequency_Hz"],
    df["Z_Mean_Ohm"],
    'o-',
    linewidth=2,
    markersize=4
)

ax[0].set_ylabel("|Z| (Ω)")

ax[0].grid(
    True,
    which="both",
    linestyle="--",
    alpha=0.6
)

# Phase

ax[1].semilogx(
    df["Frequency_Hz"],
    df["Phase_Mean_Deg"],
    'o-',
    linewidth=2,
    markersize=4
)

ax[1].set_xlabel("Frequency (Hz)")
ax[1].set_ylabel("Phase (°)")

ax[1].grid(
    True,
    which="both",
    linestyle="--",
    alpha=0.6
)

fig.suptitle(
    f"{sample_name}\nBode Plot",
    fontsize=16
)

plt.tight_layout()

bode_plot = os.path.join(
    sample_folder,
    f"{sample_name}_{timestamp}_Bode.png"
)

plt.savefig(
    bode_plot,
    dpi=300
)

plt.show()

# =====================================================
# NYQUIST PLOT
# =====================================================

plt.figure(figsize=(8,8))

plt.plot(
    df["R_Ohm"],
    -df["X_Ohm"],
    marker='o',
    linewidth=2,
    markersize=6
)

plt.xlabel("Z' (Ω)")
plt.ylabel("-Z'' (Ω)")

plt.title(
    f"{sample_name}\nNyquist Plot"
)

plt.grid(
    True,
    linestyle="--",
    alpha=0.6
)

plt.gca().set_aspect(
    'equal',
    adjustable='box'
)

plt.tight_layout()

nyquist_plot = os.path.join(
    sample_folder,
    f"{sample_name}_{timestamp}_Nyquist.png"
)

plt.savefig(
    nyquist_plot,
    dpi=300
)

plt.show()

# =====================================================
# STABILITY SUMMARY
# =====================================================

avg_cv = df["Z_CV_Percent"].mean()

max_cv = df["Z_CV_Percent"].max()

worst_freq = df.loc[
    df["Z_CV_Percent"].idxmax(),
    "Frequency_Hz"
]

print("\nStability Summary")

print(
    f"Average CV : {avg_cv:.5f}%"
)

print(
    f"Maximum CV : {max_cv:.5f}%"
)

print(
    f"Worst Frequency : {worst_freq:.2f} Hz"
)