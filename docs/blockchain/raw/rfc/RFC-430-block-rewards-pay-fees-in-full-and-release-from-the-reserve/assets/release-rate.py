"""Figure 1 of the Parameter rationale in RFC-430."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

I_MAX = 0.01
SIGMA = 0.01                      # standard deviation of the noise of delta_t
EPOCHS_PER_YEAR = 365 / 7.5
TAU = 2 / np.log(100)             # delta_t = e^(-t/tau) reaches 1% after 2 years
BANDS = [(0.01, r"$\delta^\ast = 1\%$  ($\Lambda = 3\cdot10^7$ LOGOS)"),
         (1 / 6, r"$\delta^\ast = 1/6$  ($\Lambda = 5\cdot10^8$ LOGOS, adopted)")]

rng = np.random.default_rng(7)
t = np.arange(int(10 * EPOCHS_PER_YEAR)) / EPOCHS_PER_YEAR
delta = np.exp(-t / TAU) + SIGMA * rng.standard_normal(t.size)

fig, axes = plt.subplots(3, 1, figsize=(11, 7.5), sharex=True)
axes[0].plot(t, 100 * delta, lw=0.9, color="tab:red")
axes[0].set_ylabel(r"$\delta_t$ (%)")
axes[0].set_title("Deviation of the inferred total stake from target")
for ax, (band, label) in zip(axes[1:], BANDS):
    rate = I_MAX * np.clip(delta / band, 0, 1)
    ax.plot(t, 100 * rate, lw=0.9, color="tab:green")
    ax.set_ylabel("release (% of $S_{cap}$/yr)")
    ax.set_ylim(-0.05, 1.08)
    ax.set_title("Annualized release, " + label)
axes[-1].set_xlabel("time (years)")
for ax in axes:
    ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(Path(__file__).with_name("release-rate.png"), dpi=150)
