

import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
import numpy as np

from config import KARNATAKA_GRID, CONFIDENCE_COLORS


def build_forecast_chart(forecast_df, title, plant_type,
                         baseline_df=None, next_24_only=True):
    """
    Line chart with P10-P90 shaded uncertainty band.
    Optionally overlays persistence baseline as dotted line.
    """
    df = forecast_df.copy()
    if next_24_only:
        df = df.head(24)

    color      = "#F59E0B" if plant_type == "solar" else "#3B82F6"
    band_color = "rgba(245,158,11,0.15)" if plant_type == "solar"                  else "rgba(59,130,246,0.15)"
    outer_band = "rgba(245,158,11,0.07)" if plant_type == "solar"                  else "rgba(59,130,246,0.07)"

    times = df["time"] if "time" in df.columns else df.index
    p5    = (df["P10"] * 0.85).clip(lower=0)
    p95   = df["P90"] * 1.08

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=pd.concat([times, times[::-1]]),
        y=pd.concat([p95, p5[::-1]]),
        fill="toself", fillcolor=outer_band,
        line=dict(color="rgba(0,0,0,0)"),
        showlegend=True, name="P5–P95 (outer)", hoverinfo="skip",
    ))


    fig.add_trace(go.Scatter(
        x=pd.concat([times, times[::-1]]),
        y=pd.concat([df["P90"], df["P10"][::-1]]),
        fill="toself", fillcolor=band_color,
        line=dict(color="rgba(0,0,0,0)"),
        showlegend=True, name="P10–P90 (likely range)", hoverinfo="skip",
    ))


    fig.add_trace(go.Scatter(
        x=times, y=df["P50"],
        mode="lines+markers",
        line=dict(color=color, width=2.5),
        marker=dict(size=5, color=color),
        name="P50 (central forecast)",
        hovertemplate=(
            "<b>%{x|%H:%M}</b><br>"
            "Forecast: %{y:.1f} MW<br>"
            "<extra></extra>"
        ),
    ))


    if baseline_df is not None:
        base   = baseline_df.head(24) if next_24_only else baseline_df
        base_t = base["time"] if "time" in base.columns else base.index
        fig.add_trace(go.Scatter(
            x=base_t,
            y=base["persistence"] if "persistence" in base.columns else base["P50"],
            mode="lines",
            line=dict(color="#9CA3AF", width=1.5, dash="dot"),
            name="Persistence baseline",
            hovertemplate=(
                "<b>%{x|%H:%M}</b><br>"
                "Baseline: %{y:.1f} MW<br>"
                "<extra></extra>"
            ),
        ))


    if "confidence" in df.columns and "time" in df.columns:
        for _, row in df.iterrows():
            conf_color = {
                "High":   "rgba(34,197,94,0.06)",
                "Medium": "rgba(245,158,11,0.06)",
                "Low":    "rgba(239,68,68,0.06)"
            }.get(row["confidence"], "rgba(0,0,0,0)")
            fig.add_vrect(
                x0=row["time"],
                x1=row["time"] + pd.Timedelta(hours=1),
                fillcolor=conf_color, layer="below", line_width=0,
            )

    fig.update_layout(
        title=dict(text=title, font=dict(size=15)),
        xaxis=dict(title="Hour", tickformat="%H:%M",
                   showgrid=True, gridcolor="#f0f0f0"),
        yaxis=dict(title="Power Output (MW)", showgrid=True,
                   gridcolor="#f0f0f0", rangemode="tozero"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02,
                    xanchor="right", x=1, font=dict(size=11)),
        height=380,
        margin=dict(l=50, r=20, t=60, b=40),
        plot_bgcolor="white",
        paper_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
    )

    return fig


def build_drivers_chart(drivers_list, title="Key Weather Drivers"):
    """
    Horizontal bar chart showing the dominant driver per time block.
    drivers_list: output from llm.identify_key_drivers()
    """
    if not drivers_list:
        return go.Figure()

    driver_colors = {
        "cloud_cover":  "#6B7280",
        "GHI":          "#F59E0B",
        "wind_speed":   "#3B82F6",
        "temperature":  "#EF4444",
    }

    blocks  = [d["block"]  for d in drivers_list]
    drivers = [d["driver"] for d in drivers_list]
    reasons = [d["reason"] for d in drivers_list]
    colors  = [driver_colors.get(d, "#9CA3AF") for d in drivers]
    values  = [1] * len(drivers_list)   # equal width bars

    fig = go.Figure()

    for i, (block, driver, reason, color) in enumerate(
        zip(blocks, drivers, reasons, colors)
    ):
        fig.add_trace(go.Bar(
            x=[1],
            y=[block],
            orientation="h",
            marker_color=color,
            marker_line_width=0,
            name=driver,
            text=f"{driver.replace('_', ' ').title()}: {reason}",
            textposition="inside",
            insidetextanchor="start",
            hovertext=reason,
            hoverinfo="text",
            showlegend=(driver not in [
                d["driver"] for d in drivers_list[:i]
            ]),
        ))

    for d in drivers_list:
        if d.get("flag"):
            fig.add_annotation(
                x=0.99, y=d["block"],
                text=f"⚠ {d['flag']}",
                showarrow=False,
                xanchor="right",
                font=dict(size=11, color="#EF4444"),
                xref="paper",
            )

    fig.update_layout(
        title=dict(text=title, font=dict(size=15)),
        barmode="stack",
        xaxis=dict(visible=False, range=[0, 1.2]),
        yaxis=dict(
            title="",
            tickfont=dict(size=12),
            autorange="reversed",
        ),
        height=280,
        margin=dict(l=120, r=20, t=50, b=20),
        plot_bgcolor="white",
        paper_bgcolor="rgba(0,0,0,0)",
        legend=dict(
            orientation="h",
            yanchor="bottom", y=1.02,
            xanchor="right", x=1,
            font=dict(size=11),
        ),
    )
    return fig


def build_comparison_chart(forecast_df, actual_df, title,
                           plant_type="solar"):
    """
    Compares what our formula would have predicted for yesterday
    vs what actually happened (from Open-Meteo historical).
    actual_df: historical weather re-run through forecast formula
    """
    color_fc  = "#F59E0B" if plant_type == "solar" else "#3B82F6"
    color_act = "#10B981"

    times_fc  = forecast_df["time"] if "time" in forecast_df.columns \
                else range(len(forecast_df))
    times_act = actual_df["time"] if "time" in actual_df.columns \
                else range(len(actual_df))

    fig = go.Figure()

    fig.add_trace(go.Scatter(
        x=times_act,
        y=actual_df["P50"],
        mode="lines+markers",
        line=dict(color=color_act, width=2.5),
        marker=dict(size=5),
        name="Yesterday actual (simulated)",
        hovertemplate=(
            "<b>%{x|%H:%M}</b><br>Actual: %{y:.1f} MW<extra></extra>"
        ),
    ))

    fig.add_trace(go.Scatter(
        x=times_fc,
        y=forecast_df["P50"].head(len(actual_df)),
        mode="lines",
        line=dict(color=color_fc, width=2, dash="dash"),
        name="Formula forecast",
        hovertemplate=(
            "<b>%{x|%H:%M}</b><br>Forecast: %{y:.1f} MW<extra></extra>"
        ),
    ))


    if len(forecast_df) >= len(actual_df):
        fc_vals  = forecast_df["P50"].head(len(actual_df)).values
        act_vals = actual_df["P50"].values
        mae      = np.mean(np.abs(fc_vals - act_vals))
        fig.add_annotation(
            x=0.02, y=0.96,
            xref="paper", yref="paper",
            text=f"MAE: {mae:.1f} MW",
            showarrow=False,
            font=dict(size=13, color="#374151"),
            bgcolor="rgba(255,255,255,0.8)",
            bordercolor="#ddd",
            borderwidth=1,
            borderpad=6,
        )

    fig.update_layout(
        title=dict(text=title, font=dict(size=15)),
        xaxis=dict(
            title="Hour", tickformat="%H:%M",
            showgrid=True, gridcolor="#f0f0f0",
        ),
        yaxis=dict(
            title="Power Output (MW)",
            showgrid=True, gridcolor="#f0f0f0",
            rangemode="tozero",
        ),
        legend=dict(orientation="h", yanchor="bottom", y=1.02,
                    xanchor="right", x=1, font=dict(size=11)),
        height=320,
        margin=dict(l=50, r=20, t=60, b=40),
        plot_bgcolor="white",
        paper_bgcolor="rgba(0,0,0,0)",
        hovermode="x unified",
    )
    return fig

def build_region_summary_chart(cluster_forecasts):
    """
    Grouped bar chart showing P10/P50/P90 for each cluster.
    Gives a quick Karnataka-wide overview.
    """
    clusters, p10s, p50s, p90s, colors = [], [], [], [], []

    for cluster_name, cf in cluster_forecasts.items():
        next24 = cf[cf["hour"].between(6, 20)]
        df     = next24 if not next24.empty else cf
        clusters.append(cluster_name.replace(" Karnataka", "").replace(" Belt", ""))
        p10s.append(round(float(df["P10"].mean()), 1))
        p50s.append(round(float(df["P50"].mean()), 1))
        p90s.append(round(float(df["P90"].mean()), 1))
        ctype = KARNATAKA_GRID["clusters"][cluster_name]["type"]
        colors.append("#F59E0B" if ctype == "solar" else "#3B82F6")

    fig = go.Figure()

    fig.add_trace(go.Bar(
        name="P90 (high estimate)",
        x=clusters,
        y=p90s,
        marker_color=[
            f"rgba({int(c.lstrip('#')[0:2],16)},"
            f"{int(c.lstrip('#')[2:4],16)},"
            f"{int(c.lstrip('#')[4:6],16)},0.3)"
            for c in colors
        ],
        marker_line_width=0,
    ))
    fig.add_trace(go.Bar(
        name="P50 (central)",
        x=clusters,
        y=p50s,
        marker_color=colors,
        marker_line_width=0,
        text=[f"{v} MW" for v in p50s],
        textposition="outside",
        textfont=dict(size=12),
    ))
    fig.add_trace(go.Bar(
        name="P10 (low estimate)",
        x=clusters,
        y=p10s,
        marker_color=["#9CA3AF"] * len(clusters),
        marker_line_width=0,
    ))

    fig.update_layout(
        title=dict(
            text="Karnataka Cluster Forecast Summary (daytime avg)",
            font=dict(size=15)
        ),
        barmode="overlay",
        xaxis=dict(title="", tickfont=dict(size=12)),
        yaxis=dict(
            title="Average Power Output (MW)",
            showgrid=True, gridcolor="#f0f0f0",
            rangemode="tozero",
        ),
        legend=dict(orientation="h", yanchor="bottom", y=1.02,
                    xanchor="right", x=1, font=dict(size=11)),
        height=360,
        margin=dict(l=50, r=20, t=70, b=40),
        plot_bgcolor="white",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig

if __name__ == "__main__":
    from weather import fetch_all_plants_simulated
    from forecast import (
        forecast_all_plants, aggregate_all_clusters,
        compute_persistence_baseline,
    )
    from llm import identify_key_drivers

    print("=== Testing charts.py ===")
    weather_data      = fetch_all_plants_simulated()
    plant_forecasts   = forecast_all_plants(weather_data)
    cluster_forecasts = aggregate_all_clusters(plant_forecasts)
    baselines         = compute_persistence_baseline(plant_forecasts)


    fc  = plant_forecasts["Bellary Solar Farm A"]
    bl  = baselines["Bellary Solar Farm A"]
    fig = build_forecast_chart(fc, "Bellary Solar Farm A — 24h Forecast",
                               "solar", baseline_df=bl)
    print(f"Forecast chart traces: {len(fig.data)}")

    hourly  = fc[["hour", "GHI", "cloud_cover",
                  "wind_speed", "temperature", "P50"]].to_dict("records")
    drivers = identify_key_drivers("Bellary Solar Farm A", "solar", hourly)
    fig2    = build_drivers_chart(drivers, "Key Drivers — Bellary Solar")
    print(f"Drivers chart traces: {len(fig2.data)}")

    fc2  = plant_forecasts["Bellary Solar Farm B"]
    fig3 = build_comparison_chart(fc, fc2, "Yesterday vs Actual", "solar")
    print(f"Comparison chart traces: {len(fig3.data)}")

    fig4 = build_region_summary_chart(cluster_forecasts)
    print(f"Region summary chart traces: {len(fig4.data)}")

    print("charts.py OK")