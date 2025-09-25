# quasar_scrollable_plot.py
# QUASAR Coding Screener — Scrollable Multichannel Plot (EEG + ECG)
# Usage:
#   python quasar_scrollable_plot.py "EEG and ECG data_02_raw.csv"
#   python quasar_scrollable_plot.py "EEG and ECG data_02_raw.csv" --normalize
#   python quasar_scrollable_plot.py "EEG and ECG data_02_raw.csv" --downsample 4

import argparse
import pandas as pd
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from pathlib import Path

EEG_COLS = [
    "Fz","Cz","P3","C3","F3","F4","C4","P4","Fp1","Fp2",
    "T3","T4","T5","T6","O1","O2","F7","F8","A1","A2","Pz"
]
ECG_COLS = ["X1:LEOG","X2:REOG"]   # plotted in mV
CM_COL = "CM"                      # large amplitude reference; keep in µV, separate panel
IGNORE_COLS = {"X3:","Trigger","Time_Offset","ADC_Status","ADC_Sequence","Event","Comments"}

def load_data(path: Path) -> pd.DataFrame:
    # Skip metadata lines that start with '#'
    df = pd.read_csv(path, comment="#")
    # Ensure expected columns exist; silently drop unknowns
    keep = ["Time"] + [c for c in EEG_COLS + ECG_COLS + [CM_COL] if c in df.columns]
    drop = [c for c in df.columns if c not in keep and c not in IGNORE_COLS]
    df = df[[c for c in df.columns if c in keep or c in IGNORE_COLS]]
    # Coerce numeric
    for c in keep:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna(subset=["Time"]).reset_index(drop=True)
    return df

def zscore_cols(df: pd.DataFrame, cols):
    zdf = df.copy()
    for c in cols:
        if c in zdf:
            s = zdf[c]
            zdf[c] = (s - s.mean()) / (s.std(ddof=0) + 1e-12)
    return zdf

def downsample(df: pd.DataFrame, factor: int):
    if factor <= 1:
        return df
    # Simple stride downsample (fast and preserves alignment with Time)
    return df.iloc[::factor, :].reset_index(drop=True)

def build_figure(df: pd.DataFrame, normalize=False) -> go.Figure:
    eeg_cols = [c for c in EEG_COLS if c in df.columns]
    ecg_cols = [c for c in ECG_COLS if c in df.columns]
    has_cm = CM_COL in df.columns

    # Optional normalization (per-column z-score). ECG is normalized in mV if not normalized.
    plot_df = df.copy()
    if normalize:
        plot_df = zscore_cols(plot_df, eeg_cols + ecg_cols + ([CM_COL] if has_cm else []))
        ecg_to_mv = False
    else:
        # Convert ECG µV -> mV (divide by 1000)
        for c in ecg_cols:
            plot_df[c] = plot_df[c] / 1000.0
        ecg_to_mv = True

    # Two stacked panels: row 1 EEG (µV or z), row 2 ECG (mV or z) + CM (µV or z)
    rows = 2
    specs = [[{"secondary_y": False}], [{"secondary_y": False}]]
    fig = make_subplots(
        rows=rows, cols=1, shared_xaxes=True, vertical_spacing=0.07,
        row_heights=[0.65, 0.35], specs=specs,
        subplot_titles=(
            f"EEG ({'z-score' if normalize else 'µV'})",
            f"ECG ({'z-score' if normalize else 'mV'}) + CM ({'z-score' if normalize else 'µV'})"
        ),
    )

    # EEG traces
    for ch in eeg_cols:
        fig.add_trace(
            go.Scatter(
                x=plot_df["Time"], y=plot_df[ch],
                name=ch, mode="lines",
                hovertemplate="Time=%{x:.4f}s<br>" + f"{ch}=%{{y:.3f}}" + (" z" if normalize else " µV")
            ),
            row=1, col=1
        )

    # ECG traces (legendgroup to allow group toggling)
    for ch in ecg_cols:
        unit = "z" if normalize else "mV"
        fig.add_trace(
            go.Scatter(
                x=plot_df["Time"], y=plot_df[ch],
                name=ch, mode="lines",
                legendgroup="ECG",
                hovertemplate="Time=%{x:.4f}s<br>" + f"{ch}=%{{y:.3f}} {unit}"
            ),
            row=2, col=1
        )

    # CM trace
    if has_cm:
        unit = "z" if normalize else "µV"
        fig.add_trace(
            go.Scatter(
                x=plot_df["Time"], y=plot_df[CM_COL],
                name=CM_COL, mode="lines",
                legendgroup="CM",
                hovertemplate="Time=%{x:.4f}s<br>" + f"{CM_COL}=%{{y:.3f}} {unit}"
            ),
            row=2, col=1
        )

    # Layout & interactions
    fig.update_layout(
        hovermode="x unified",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, font=dict(size=10)),
        margin=dict(l=60, r=20, t=60, b=40),
        xaxis=dict(title="Time (s)", rangeslider=dict(visible=True), type="linear"),
        xaxis2=dict(title="Time (s)"),
    )

    # Axis labels
    fig.update_yaxes(title_text=("z-score" if normalize else "EEG (µV)"), row=1, col=1)
    bottom_title = "z-score" if normalize else ("ECG (mV)" + ("; CM (µV)" if has_cm else ""))
    fig.update_yaxes(title_text=bottom_title, row=2, col=1)

    # Quick show/hide buttons
    eeg_idxs = list(range(1, 1 + len(eeg_cols)))
    ecg_start = 1 + len(eeg_cols)
    ecg_count = len(ecg_cols) + (1 if has_cm else 0)
    ecg_idxs = list(range(ecg_start, ecg_start + ecg_count))

    def vis_mask(show_eeg: bool, show_ecg: bool):
        m = []
        for i in range(1, 1 + len(eeg_cols) + ecg_count):
            if i in eeg_idxs:
                m.append(show_eeg)
            else:
                m.append(show_ecg)
        return m

    fig.update_layout(
        updatemenus=[
            dict(
                type="buttons",
                direction="right",
                x=1.0, xanchor="right", y=1.12, yanchor="top",
                buttons=[
                    dict(label="Show All", method="update",
                         args=[{"visible": vis_mask(True, True)}]),
                    dict(label="EEG Only", method="update",
                         args=[{"visible": vis_mask(True, False)}]),
                    dict(label="ECG+CM Only", method="update",
                         args=[{"visible": vis_mask(False, True)}]),
                ],
            )
        ]
    )

    return fig

def main():
    ap = argparse.ArgumentParser(description="Scrollable multichannel EEG/ECG plotter (Plotly).")
    ap.add_argument("csv", type=Path, nargs="?",  # make it optional
                    default=Path(__file__).parent / "EEG and ECG data_02_raw.csv",
                    help="Path to CSV (default: EEG and ECG data_02_raw.csv in same folder)")
    ap.add_argument("--normalize", action="store_true",
                    help="Plot z-scores per channel instead of raw units")
    ap.add_argument("--downsample", type=int, default=1,
                    help="Stride factor for speed (e.g., 4 keeps every 4th sample)")
    args = ap.parse_args()

    df = load_data(args.csv)
    df = downsample(df, args.downsample)
    fig = build_figure(df, normalize=args.normalize)
    fig.show()

if __name__ == "__main__":
    main()
