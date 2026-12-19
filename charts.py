"""Chart helpers for Part C (no image files written)."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns


def city_ticket_bar(tickets: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(8, 4))
    counts = tickets.groupby("city").size().sort_values(ascending=False)
    counts.plot(kind="bar", ax=ax, color="steelblue")
    ax.set_title("Tickets by city")
    ax.set_ylabel("Ticket count")
    return fig, {"top_city": counts.index[0], "top_count": int(counts.iloc[0])}


def resolution_histogram(tickets: pd.DataFrame):
    fig, ax = plt.subplots(figsize=(8, 4))
    hrs = tickets["resolution_hours"].dropna()
    ax.hist(hrs, bins=30, color="coral", edgecolor="white")
    ax.set_title("Resolution time distribution")
    ax.set_xlabel("Hours")
    return fig, {"median_hours": float(hrs.median())}


def correlation_heatmap(features: pd.DataFrame, cols):
    fig, ax = plt.subplots(figsize=(8, 6))
    mat = features[cols].apply(pd.to_numeric, errors="coerce").corr()
    sns.heatmap(mat, annot=False, cmap="coolwarm", center=0, ax=ax)
    ax.set_title("Feature correlation")
    return fig, {"max_abs_corr": float(mat.where(~np.eye(len(cols), dtype=bool)).abs().max().max())}