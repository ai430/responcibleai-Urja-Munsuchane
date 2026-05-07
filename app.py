

import os
import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go
import sys
sys.argv = ["streamlit", "run", __file__, "--server.port=3001"]

st.set_page_config(
    page_title="Urja-Munsuchane | Karnataka Grid Forecast",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

from config import (
    KARNATAKA_GRID, CONFIDENCE_COLORS, DISTRICT_TALUKAS,
    get_all_plants, get_cluster_capacity, get_region_capacity,
    get_all_districts, get_talukas_in_district, get_taluka_info,
)
from weather import (
    fetch_all_plants_weather, fetch_all_plants_simulated,
    fetch_all_plants_historical, get_weather_summary, get_next_24h,
)
from forecast import (
    forecast_all_plants, aggregate_all_clusters,
    aggregate_region_forecast, compute_persistence_baseline,
    get_forecast_summary,
)
from llm import (
    generate_forecast_explanation, identify_key_drivers, generate_update_alert,
)
from map import build_karnataka_map
from streamlit_folium import st_folium
from charts import (
    build_forecast_chart, build_drivers_chart,
    build_comparison_chart, build_region_summary_chart,
)
from chatbot import render_chatbot



from PIL import Image

_kredl_img = Image.open("Screenshot 2026-05-04 at 8.38.11 PM.png")
st.image(_kredl_img, use_container_width=True)
st.markdown(
    "<p style='text-align:center;font-size:0.98rem;color:#64748b;"
    "letter-spacing:0.04em;margin-top:-8px;margin-bottom:12px;'>"
    "Created by <strong>ResponCibleAI</strong></p>",
    unsafe_allow_html=True,
)



st.markdown("""
<style>
    .main-header { font-size:1.6rem; font-weight:700; color:#1e293b; margin-bottom:0; }
    .sub-header { font-size:0.9rem; color:#64748b; margin-top:0; margin-bottom:1rem; }
    .explanation-box {
        background:#f0f9ff; border-left:4px solid #0ea5e9;
        border-radius:0 8px 8px 0; padding:0.9rem 1.1rem;
        font-size:0.92rem; color:#1e293b; line-height:1.6; margin:0.5rem 0 1rem;
    }
    .weather-card {
        background:#f8fafc; border:1px solid #e2e8f0;
        border-radius:10px; padding:0.7rem 0.9rem; text-align:center;
    }
    .weather-val { font-size:1.4rem; font-weight:700; color:#1e293b; }
    .weather-label { font-size:0.72rem; color:#64748b; text-transform:uppercase; letter-spacing:0.05em; }
    .solar-note {
        background:#fffbeb; border-left:3px solid #f59e0b;
        border-radius:0 6px 6px 0; padding:6px 10px;
        font-size:0.82rem; color:#92400e; margin-bottom:8px;
    }
    .driver-row {
        display:flex; align-items:center; gap:8px;
        padding:6px 0; border-bottom:1px solid #f1f5f9; font-size:0.88rem;
    }
    div[data-testid="stMetricValue"] { font-size:1.3rem !important; }
</style>
""", unsafe_allow_html=True)



for key, val in {
    "weather_data": None, "plant_forecasts": None,
    "cluster_forecasts": None, "region_forecast": None,
    "baselines": None, "hist_forecasts": None,
    "explanations": {}, "drivers": {},
}.items():
    if key not in st.session_state:
        st.session_state[key] = val



@st.cache_data(ttl=1800, show_spinner=False)
def load_all_data(use_real_api=False):
    weather_data      = fetch_all_plants_weather() if use_real_api else fetch_all_plants_simulated()
    plant_forecasts   = forecast_all_plants(weather_data)
    cluster_forecasts = aggregate_all_clusters(plant_forecasts)
    region_forecast   = aggregate_region_forecast(cluster_forecasts)
    baselines         = compute_persistence_baseline(plant_forecasts)
    return weather_data, plant_forecasts, cluster_forecasts, region_forecast, baselines

@st.cache_data(ttl=3600, show_spinner=False)
def load_historical(use_real_api=False):
    hist_weather = fetch_all_plants_historical() if use_real_api else fetch_all_plants_simulated()
    return forecast_all_plants(hist_weather)


CONF_COLORS = {"High": "#22C55E", "Medium": "#F59E0B", "Low": "#EF4444"}

def get_daytime_avg(df, col="P50"):
    d = df[df["hour"].between(6, 18)]
    return round(float((d[col] if not d.empty else df[col]).mean()), 1)

def weather_card(label, value, unit=""):
    return (f"<div class='weather-card'><div class='weather-val'>{value}{unit}</div>"
            f"<div class='weather-label'>{label}</div></div>")

def build_weather_chart(weather_df, plant_type):
    df = weather_df.head(24)
    time = df["time"]
    fig = go.Figure()
    if plant_type == "solar":
        fig.add_trace(go.Scatter(x=time, y=df["GHI"], name="GHI (W/m²)",
            line=dict(color="#F59E0B", width=2), fill="tozeroy", fillcolor="rgba(245,158,11,0.1)"))
        fig.add_trace(go.Scatter(x=time, y=df["cloud_cover"], name="Cloud Cover (%)",
            line=dict(color="#6B7280", width=1.5, dash="dot"), yaxis="y2"))
        fig.add_trace(go.Scatter(x=time, y=df["temperature"], name="Temp (°C)",
            line=dict(color="#EF4444", width=1.5, dash="dash"), yaxis="y2"))
        for h in range(min(23, len(time)-1)):
            if time.iloc[h].hour < 6 or time.iloc[h].hour >= 18:
                fig.add_vrect(x0=time.iloc[h], x1=time.iloc[h+1],
                    fillcolor="rgba(30,41,59,0.08)", layer="below", line_width=0)
    else:
        fig.add_trace(go.Scatter(x=time, y=df["wind_speed"], name="Wind Speed (m/s)",
            line=dict(color="#3B82F6", width=2), fill="tozeroy", fillcolor="rgba(59,130,246,0.1)"))
        fig.add_trace(go.Scatter(x=time, y=df["wind_direction"]/36, name="Wind Dir (×36°)",
            line=dict(color="#8B5CF6", width=1.5, dash="dot"), yaxis="y2"))
        fig.add_trace(go.Scatter(x=time, y=df["temperature"], name="Temp (°C)",
            line=dict(color="#EF4444", width=1.5, dash="dash"), yaxis="y2"))
    fig.update_layout(
        title="24h Weather Forecast",
        xaxis=dict(tickformat="%H:%M", showgrid=True, gridcolor="#f0f0f0"),
        yaxis=dict(title="GHI / Wind Speed", showgrid=True, gridcolor="#f0f0f0", rangemode="tozero"),
        yaxis2=dict(title="Cloud % / Temp", overlaying="y", side="right", showgrid=False),
        legend=dict(orientation="h", y=1.08, x=0),
        height=300, margin=dict(l=50,r=50,t=50,b=40),
        plot_bgcolor="white", paper_bgcolor="rgba(0,0,0,0)", hovermode="x unified"
    )
    return fig

def build_radiation_chart(weather_df):
    df = weather_df.head(24)
    time = df["time"]
    fig = go.Figure()
    fig.add_trace(go.Bar(x=time, y=df["GHI"], name="GHI (Global)", marker_color="#F59E0B", opacity=0.85))
    fig.add_trace(go.Bar(x=time, y=df["direct_radiation"], name="Direct (DNI)", marker_color="#EF4444", opacity=0.85))
    fig.add_trace(go.Bar(x=time, y=df["diffuse_radiation"], name="Diffuse", marker_color="#8B5CF6", opacity=0.85))
    for h in range(min(23, len(time)-1)):
        if time.iloc[h].hour < 6 or time.iloc[h].hour >= 18:
            fig.add_vrect(x0=time.iloc[h], x1=time.iloc[h+1],
                fillcolor="rgba(30,41,59,0.10)", layer="below", line_width=0)
    fig.update_layout(
        title="Solar Radiation Breakdown (GHI / Direct / Diffuse)",
        barmode="group",
        xaxis=dict(tickformat="%H:%M", showgrid=True, gridcolor="#f0f0f0"),
        yaxis=dict(title="W/m²", showgrid=True, gridcolor="#f0f0f0", rangemode="tozero"),
        legend=dict(orientation="h", y=1.08, x=0),
        height=280, margin=dict(l=50,r=20,t=50,b=40),
        plot_bgcolor="white", paper_bgcolor="rgba(0,0,0,0)",
    )
    return fig

def show_weather_metrics(weather_df, plant_type):
    df  = weather_df.head(24)
    day = df[df["hour"].between(6, 18)]
    if plant_type == "solar":
        cols = st.columns(5)
        metrics = [
            ("Avg GHI", f"{day['GHI'].mean():.0f}", " W/m²"),
            ("Peak GHI", f"{day['GHI'].max():.0f}", " W/m²"),
            ("Avg Cloud", f"{day['cloud_cover'].mean():.0f}", "%"),
            ("Avg Temp", f"{df['temperature'].mean():.1f}", "°C"),
            ("Sunshine Hrs", f"{(day['GHI'] > 50).sum()}", "h"),
        ]
        for col, (label, val, unit) in zip(cols, metrics):
            col.metric(label, f"{val}{unit}")
        st.markdown("<div class='solar-note'>☀ Solar output is <b>daytime only</b> (06:00–18:00). "
                    "Night hours forced to zero. Shaded regions = nighttime.</div>", unsafe_allow_html=True)
    else:
        cols = st.columns(4)
        metrics = [
            ("Avg Wind", f"{df['wind_speed'].mean():.1f}", " m/s"),
            ("Peak Wind", f"{df['wind_speed'].max():.1f}", " m/s"),
            ("Avg Temp", f"{df['temperature'].mean():.1f}", "°C"),
            ("Avg Cloud", f"{df['cloud_cover'].mean():.0f}", "%"),
        ]
        for col, (label, val, unit) in zip(cols, metrics):
            col.metric(label, f"{val}{unit}")


with st.sidebar:
    st.markdown("### ⚡ Urja-Munsuchane")
    st.markdown("*Karnataka Grid Forecast*")
    st.divider()

    use_real = st.toggle("Use real Open-Meteo API", value=False,
                         help="Off = simulated. On = live weather.")
    st.divider()

    all_plants_info   = get_all_plants()
    all_cluster_names = list(KARNATAKA_GRID["clusters"].keys())
    all_plant_names   = list(all_plants_info.keys())

    st.markdown("**① Select Cluster**")
    selected_cluster = st.selectbox("Cluster", all_cluster_names,
                                    label_visibility="collapsed")

    st.markdown("**② Select Plant** *(optional)*")
    plants_in_cluster = ["— All plants in cluster —"] + [
        p for p, info in all_plants_info.items()
        if info["cluster"] == selected_cluster
    ]
    selected_plant_raw = st.selectbox("Plant", plants_in_cluster,
                                      label_visibility="collapsed")
    selected_plant = None if selected_plant_raw == "— All plants in cluster —" \
                          else selected_plant_raw

    if selected_plant:
        view_level = "Plant"
    else:
        view_level = "Cluster"

    st.caption(f"Viewing: {'🌿 ' + selected_plant if selected_plant else '📦 ' + selected_cluster}")

    st.divider()

    st.markdown("**📍 District / Taluka (KREDL)**")

    selected_district = st.selectbox("District",
                                     ["— Select —"] + get_all_districts(),
                                     label_visibility="collapsed")
    taluka_options = ["— Select —"]
    if selected_district != "— Select —":
        taluka_options += get_talukas_in_district(selected_district)

    selected_taluka = st.selectbox("Taluka", taluka_options,
                                   label_visibility="collapsed",
                                   disabled=(selected_district == "— Select —"))

    if selected_district != "— Select —" and selected_taluka != "— Select —":
        t_data = get_taluka_info(selected_district, selected_taluka)
        if t_data:
            alt_str = f"{t_data['altitude_m']} m" if t_data["altitude_m"] else "N/A"
            st.markdown(
                f"<div style='background:#f0fdf4;border-left:3px solid #22c55e;"
                f"border-radius:0 6px 6px 0;padding:8px 10px;font-size:0.82rem;"
                f"color:#166534;margin-top:4px'>"
                f"📍 <b>{selected_taluka}, {selected_district}</b><br>"
                f"Lat: {t_data['lat']}° N &nbsp;|&nbsp; Lon: {t_data['lon']}° E<br>"
                f"Altitude: {alt_str}<br>"
                f"Annual GHI: <b>{t_data['annual_ghi']} kWh/m²/day</b>"
                f" &nbsp;|&nbsp; DNI: <b>{t_data['annual_dni']} kWh/m²/day</b>"
                f"</div>", unsafe_allow_html=True)

    st.divider()
    if st.button("🔄 Refresh Forecast", use_container_width=True):
        load_all_data.clear(); load_historical.clear()
        st.session_state.explanations = {}; st.session_state.drivers = {}
        st.rerun()

    st.markdown("<p style='font-size:0.75rem;color:#94a3b8;margin-top:0.5rem;'>"
                "Data: Open-Meteo API<br>LLM: Groq API (free)<br>Formula: physics-based</p>",
                unsafe_allow_html=True)



with st.spinner("Fetching weather and computing forecasts..."):
    (weather_data, plant_forecasts, cluster_forecasts,
     region_forecast, baselines) = load_all_data(use_real)

with st.spinner("Loading historical data..."):
    hist_forecasts = load_historical(use_real)

solar_clusters = {k: v for k, v in cluster_forecasts.items()
                  if KARNATAKA_GRID["clusters"][k]["type"] == "solar"}
wind_clusters  = {k: v for k, v in cluster_forecasts.items()
                  if KARNATAKA_GRID["clusters"][k]["type"] == "wind"}
solar_plants   = {k: v for k, v in plant_forecasts.items()
                  if all_plants_info[k]["cluster_type"] == "solar"}
wind_plants    = {k: v for k, v in plant_forecasts.items()
                  if all_plants_info[k]["cluster_type"] == "wind"}


st.markdown('<p class="main-header">⚡ Urja-Munsuchane — Karnataka Grid Forecast</p>', unsafe_allow_html=True)
st.markdown('<p class="sub-header">AI-augmented solar & wind forecasting · 6 clusters · 18 plants · 580 MW</p>', unsafe_allow_html=True)
st.caption(("🌐 Live Open-Meteo" if use_real else "🔬 Simulated data") + " · Forecasts in IST")

total_cap = get_region_capacity()
if region_forecast is not None:
    r_df    = region_forecast[region_forecast["hour"].between(6, 18)]
    r_df    = r_df if not r_df.empty else region_forecast
    reg_p50 = round(float(r_df["P50"].mean()), 1)
    reg_p10 = round(float(r_df["P10"].mean()), 1)
    reg_p90 = round(float(r_df["P90"].mean()), 1)
    reg_cf  = round(reg_p50 / total_cap * 100, 1)
    reg_conf= r_df["confidence"].mode()[0]
else:
    reg_p50 = reg_p10 = reg_p90 = reg_cf = 0; reg_conf = "Low"

c1,c2,c3,c4,c5 = st.columns(5)
c1.metric("Karnataka Total (P50)", f"{reg_p50} MW")
c2.metric("Low Estimate (P10)",    f"{reg_p10} MW")
c3.metric("High Estimate (P90)",   f"{reg_p90} MW")
c4.metric("Capacity Factor",       f"{reg_cf}%")
cc = CONF_COLORS.get(reg_conf, "#888")
c5.markdown(f"<div style='text-align:center;padding-top:8px'>"
            f"<div style='font-size:0.75rem;color:#64748b;text-transform:uppercase'>Confidence</div>"
            f"<span style='background:{cc}22;color:{cc};border:1px solid {cc}44;"
            f"padding:3px 12px;border-radius:999px;font-weight:600;font-size:0.85rem'>{reg_conf}</span></div>",
            unsafe_allow_html=True)

st.divider()



solar_tab, wind_tab = st.tabs(["☀  Solar Generation", "💨  Wind Generation"])

def get_active(plant_forecasts_map, cluster_forecasts_map, ptype, tab_cluster_key=None):
    """Resolve active plant/cluster/weather based on sidebar selection."""

    if selected_plant and selected_plant in plant_forecasts_map:
        fc    = plant_forecasts_map[selected_plant]
        w_df  = weather_data.get(selected_plant, next(iter(weather_data.values())))
        bl    = baselines.get(selected_plant)
        title = selected_plant
        ap, ac = selected_plant, None

    elif selected_cluster and selected_cluster in cluster_forecasts_map:
        fp    = list(KARNATAKA_GRID["clusters"][selected_cluster]["plants"].keys())[0]
        fc    = cluster_forecasts_map[selected_cluster]
        w_df  = weather_data.get(fp, next(iter(weather_data.values())))
        bl    = None; title = selected_cluster; ap, ac = None, selected_cluster

    else:
        cluster_names = list(cluster_forecasts_map.keys())
        ac = st.selectbox(
            f"Select {ptype} Cluster to view",
            cluster_names,
            key=tab_cluster_key or f"{ptype}_picker"
        )
        fp    = list(KARNATAKA_GRID["clusters"][ac]["plants"].keys())[0] if ac else None
        fc    = cluster_forecasts_map.get(ac)
        w_df  = weather_data.get(fp, next(iter(weather_data.values()))) if fp else next(iter(weather_data.values()))
        bl    = None; title = ac; ap = None

    return fc, w_df, bl, title, ap, ac

with solar_tab:
    fc_s, w_df_s, bl_s, title_s, ap_s, ac_s = get_active(solar_plants, solar_clusters, "Solar", "solar_cluster_picker")

    map_col, info_col = st.columns([2, 1])
    with map_col:
        st.markdown("**☀ Solar Plants — Karnataka Map**")
        st_folium(
            build_karnataka_map(
                plant_forecasts=solar_plants,
                cluster_forecasts=solar_clusters,
                selected_plant=ap_s,
                selected_cluster=ac_s,
                filter_type="solar",
            ),
            use_container_width=True,
            height=480,
            returned_objects=[],
        )
    with info_col:
        st.markdown("**Solar Clusters**")
        for cname, cfc in solar_clusters.items():
            cap  = get_cluster_capacity(cname)
            p50  = get_daytime_avg(cfc)
            conf = cfc[cfc["hour"].between(6,18)]["confidence"].mode()[0] if not cfc[cfc["hour"].between(6,18)].empty else "Medium"
            cc   = CONF_COLORS.get(conf, "#888")
            npl  = len(KARNATAKA_GRID["clusters"][cname]["plants"])
            st.markdown(f"<div style='padding:7px 0;border-bottom:1px solid #f1f5f9'>"
                        f"<b>☀ {cname}</b><br>"
                        f"<span style='font-size:0.82rem;color:#475569'>{p50} MW daytime / {cap} MW cap · {npl} plants"
                        f" · <span style='color:{cc};font-weight:600'>{conf}</span></span></div>",
                        unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        st.markdown("<div class='solar-note'>☀ <b>Daytime only (06:00–18:00)</b><br>"
                    "Night output forced to zero.<br>Metrics = daytime averages.</div>",
                    unsafe_allow_html=True)

    st.divider()

    s1, s2, s3, s4, s5 = st.tabs(["📈 Forecast", "🌤 Weather", "☀ Radiation", "🔍 Key Drivers", "📊 Yesterday"])

    with s1:
        st.markdown(f"#### {title_s} — Solar Forecast")
        if fc_s is not None:
            nx = fc_s[fc_s["hour"].between(6, 18)]
            dfp = nx if not nx.empty else fc_s
            cap_s = float(fc_s["capacity_MW"].iloc[0])
            m1,m2,m3,m4 = st.columns(4)
            m1.metric("Daytime P50", f"{round(float(dfp['P50'].mean()),1)} MW")
            m2.metric("P10 (low)",   f"{round(float(dfp['P10'].mean()),1)} MW")
            m3.metric("P90 (high)",  f"{round(float(dfp['P90'].mean()),1)} MW")
            m4.metric("Capacity Factor", f"{round(float(dfp['P50'].mean())/cap_s*100,1)}%")
            st.plotly_chart(build_forecast_chart(fc_s, f"{title_s} — Solar Forecast", "solar", baseline_df=bl_s),
                            use_container_width=True)
        ekey = f"sol_{title_s}"
        if ekey not in st.session_state.explanations and fc_s is not None:
            with st.spinner("Generating AI summary..."):
                st.session_state.explanations[ekey] = generate_forecast_explanation(
                    title_s, "plant" if ap_s else "cluster", "solar",
                    get_weather_summary(w_df_s), get_forecast_summary(fc_s))
        if ekey in st.session_state.explanations:
            st.markdown("**Operator Summary**")
            st.markdown(f"<div class='explanation-box'>{st.session_state.explanations[ekey]}</div>",
                        unsafe_allow_html=True)

    with s2:
        st.markdown(f"#### Weather — {title_s}")
        show_weather_metrics(w_df_s, "solar")
        st.plotly_chart(build_weather_chart(w_df_s, "solar"), use_container_width=True)
        with st.expander("📋 Hourly weather data"):
            cols = [c for c in ["time","hour","GHI","cloud_cover","temperature",
                                "direct_radiation","diffuse_radiation","wind_speed"] if c in w_df_s.columns]
            st.dataframe(w_df_s[cols].head(24), use_container_width=True, hide_index=True)

    with s3:
        st.markdown(f"#### Solar Radiation — {title_s}")
        st.markdown("<div class='solar-note'>GHI = total radiation · Direct = beam radiation · "
                    "Diffuse = scattered by clouds. Clear days → Direct dominates. "
                    "Cloudy days → Diffuse dominates.</div>", unsafe_allow_html=True)
        st.plotly_chart(build_radiation_chart(w_df_s), use_container_width=True)
        day_s = w_df_s[w_df_s["hour"].between(6, 18)]
        r1,r2,r3,r4 = st.columns(4)
        r1.metric("Avg GHI",    f"{day_s['GHI'].mean():.0f} W/m²")
        r2.metric("Avg Direct", f"{day_s['direct_radiation'].mean():.0f} W/m²")
        r3.metric("Avg Diffuse",f"{day_s['diffuse_radiation'].mean():.0f} W/m²")
        r4.metric("Peak GHI",   f"{day_s['GHI'].max():.0f} W/m²")

    with s4:
        st.markdown(f"#### Key Drivers — {title_s}")
        dkey = f"sol_drv_{title_s}"
        if dkey not in st.session_state.drivers and fc_s is not None:
            with st.spinner("Identifying key drivers..."):
                hourly = fc_s[["hour","GHI","cloud_cover","wind_speed","temperature","P50"]].to_dict("records")
                st.session_state.drivers[dkey] = identify_key_drivers(title_s, "solar", hourly)
        drivers = st.session_state.drivers.get(dkey, [])
        if drivers:
            st.plotly_chart(build_drivers_chart(drivers, "Solar Key Drivers"), use_container_width=True)
            for d in drivers:
                flag = f"&nbsp;<span style='color:#EF4444'>⚠ {d['flag']}</span>" if d.get("flag") else ""
                st.markdown(f"<div class='driver-row'><b>{d['block']}</b>&nbsp;·&nbsp;"
                            f"<code>{d['driver']}</code>&nbsp;·&nbsp;{d['reason']}{flag}</div>",
                            unsafe_allow_html=True)

    with s5:
        st.markdown(f"#### Yesterday Comparison — {title_s}")
        hfc = hist_forecasts.get(ap_s) if ap_s else aggregate_all_clusters(hist_forecasts).get(ac_s)
        if hfc is not None and fc_s is not None:
            st.plotly_chart(build_comparison_chart(fc_s, hfc, f"{title_s} — Yesterday", "solar"),
                            use_container_width=True)
        else:
            st.info("Historical data not available.")

    st.divider()
    st.markdown("**All Solar Plants**")
    rows = []
    for pname, pinfo in all_plants_info.items():
        if pinfo["cluster_type"] != "solar" or pname not in plant_forecasts: continue
        pfc = plant_forecasts[pname]
        nx  = pfc[pfc["hour"].between(6,18)]
        dfp = nx if not nx.empty else pfc
        rows.append({"Plant": pname,
                     "District": KARNATAKA_GRID["clusters"][pinfo["cluster"]].get("district","—"),
                     "Taluka": pinfo.get("taluka","—"), "Cap (MW)": pinfo["capacity_MW"],
                     "P10": round(float(dfp["P10"].mean()),1), "P50": round(float(dfp["P50"].mean()),1),
                     "P90": round(float(dfp["P90"].mean()),1),
                     "CF (%)": round(float(dfp["P50"].mean())/pinfo["capacity_MW"]*100,1),
                     "GHI (ann.)": pinfo.get("annual_ghi","—"),
                     "Confidence": dfp["confidence"].mode()[0]})
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)


with wind_tab:
    fc_w, w_df_w, bl_w, title_w, ap_w, ac_w = get_active(wind_plants, wind_clusters, "Wind", "wind_cluster_picker")

    map_col_w, info_col_w = st.columns([2, 1])
    with map_col_w:
        st.markdown("**💨 Wind Plants — Karnataka Map**")
        st_folium(
            build_karnataka_map(
                plant_forecasts=wind_plants,
                cluster_forecasts=wind_clusters,
                selected_plant=ap_w,
                selected_cluster=ac_w,
                filter_type="wind",
            ),
            use_container_width=True,
            height=480,
            returned_objects=[],
        )
    with info_col_w:
        st.markdown("**Wind Clusters**")
        for cname, cfc in wind_clusters.items():
            cap  = get_cluster_capacity(cname)
            p50  = round(float(cfc["P50"].mean()),1)
            conf = cfc["confidence"].mode()[0]
            cc   = CONF_COLORS.get(conf,"#888")
            npl  = len(KARNATAKA_GRID["clusters"][cname]["plants"])
            st.markdown(f"<div style='padding:7px 0;border-bottom:1px solid #f1f5f9'>"
                        f"<b>💨 {cname}</b><br>"
                        f"<span style='font-size:0.82rem;color:#475569'>{p50} MW avg / {cap} MW cap · {npl} plants"
                        f" · <span style='color:{cc};font-weight:600'>{conf}</span></span></div>",
                        unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)
        st.info("💨 Wind generates 24/7. Output = 0 below 3 m/s (cut-in) or above 25 m/s (cut-out).")

    st.divider()

    w1, w2, w3, w4 = st.tabs(["📈 Forecast", "🌬 Weather", "🔍 Key Drivers", "📊 Yesterday"])

    with w1:
        st.markdown(f"#### {title_w} — Wind Forecast")
        if fc_w is not None:
            cap_w2 = float(fc_w["capacity_MW"].iloc[0])
            m1,m2,m3,m4 = st.columns(4)
            m1.metric("24h P50",         f"{round(float(fc_w['P50'].mean()),1)} MW")
            m2.metric("P10 (low)",       f"{round(float(fc_w['P10'].mean()),1)} MW")
            m3.metric("P90 (high)",      f"{round(float(fc_w['P90'].mean()),1)} MW")
            m4.metric("Capacity Factor", f"{round(float(fc_w['P50'].mean())/cap_w2*100,1)}%")
            st.plotly_chart(build_forecast_chart(fc_w, f"{title_w} — Wind Forecast", "wind", baseline_df=bl_w),
                            use_container_width=True)
        ekey_w = f"wind_{title_w}"
        if ekey_w not in st.session_state.explanations and fc_w is not None:
            with st.spinner("Generating AI summary..."):
                st.session_state.explanations[ekey_w] = generate_forecast_explanation(
                    title_w, "plant" if ap_w else "cluster", "wind",
                    get_weather_summary(w_df_w), get_forecast_summary(fc_w))
        if ekey_w in st.session_state.explanations:
            st.markdown("**Operator Summary**")
            st.markdown(f"<div class='explanation-box'>{st.session_state.explanations[ekey_w]}</div>",
                        unsafe_allow_html=True)

    with w2:
        st.markdown(f"#### Weather — {title_w}")
        show_weather_metrics(w_df_w, "wind")
        st.plotly_chart(build_weather_chart(w_df_w, "wind"), use_container_width=True)
        st.markdown("**Wind Speed Distribution (next 24h)**")
        ws_vals = w_df_w["wind_speed"].head(24)
        bins   = [0,3,8,12,18,25,50]; labels = ["<3 (no gen)","3–8","8–12","12–18","18–25",">25 (cutout)"]
        counts = pd.cut(ws_vals, bins=bins, labels=labels).value_counts()
        fig_ws = go.Figure(go.Bar(x=counts.index.tolist(), y=counts.values,
            marker_color=["#9CA3AF","#93C5FD","#3B82F6","#1D4ED8","#F59E0B","#EF4444"],
            text=counts.values, textposition="outside"))
        fig_ws.update_layout(title="Hours in each wind speed band", xaxis_title="Wind Speed (m/s)",
            yaxis_title="Hours", height=250, margin=dict(l=40,r=20,t=50,b=40),
            plot_bgcolor="white", paper_bgcolor="rgba(0,0,0,0)")
        st.plotly_chart(fig_ws, use_container_width=True)
        with st.expander("📋 Hourly weather data"):
            cols = [c for c in ["time","hour","wind_speed","wind_direction","temperature","cloud_cover"]
                    if c in w_df_w.columns]
            st.dataframe(w_df_w[cols].head(24), use_container_width=True, hide_index=True)

    with w3:
        st.markdown(f"#### Key Drivers — {title_w}")
        dkey_w = f"wind_drv_{title_w}"
        if dkey_w not in st.session_state.drivers and fc_w is not None:
            with st.spinner("Identifying key drivers..."):
                hourly_w = fc_w[["hour","GHI","cloud_cover","wind_speed","temperature","P50"]].to_dict("records")
                st.session_state.drivers[dkey_w] = identify_key_drivers(title_w, "wind", hourly_w)
        drivers_w = st.session_state.drivers.get(dkey_w, [])
        if drivers_w:
            st.plotly_chart(build_drivers_chart(drivers_w, "Wind Key Drivers"), use_container_width=True)
            for d in drivers_w:
                flag = f"&nbsp;<span style='color:#EF4444'>⚠ {d['flag']}</span>" if d.get("flag") else ""
                st.markdown(f"<div class='driver-row'><b>{d['block']}</b>&nbsp;·&nbsp;"
                            f"<code>{d['driver']}</code>&nbsp;·&nbsp;{d['reason']}{flag}</div>",
                            unsafe_allow_html=True)

    with w4:
        st.markdown(f"#### Yesterday Comparison — {title_w}")
        hfc_w = hist_forecasts.get(ap_w) if ap_w else aggregate_all_clusters(hist_forecasts).get(ac_w)
        if hfc_w is not None and fc_w is not None:
            st.plotly_chart(build_comparison_chart(fc_w, hfc_w, f"{title_w} — Yesterday", "wind"),
                            use_container_width=True)
        else:
            st.info("Historical data not available.")

    st.divider()
    st.markdown("**All Wind Plants**")
    rows_w = []
    for pname, pinfo in all_plants_info.items():
        if pinfo["cluster_type"] != "wind" or pname not in plant_forecasts: continue
        pfc_w = plant_forecasts[pname]
        rows_w.append({"Plant": pname, "Cluster": pinfo["cluster"],
                       "Cap (MW)": pinfo["capacity_MW"],
                       "P10": round(float(pfc_w["P10"].mean()),1),
                       "P50": round(float(pfc_w["P50"].mean()),1),
                       "P90": round(float(pfc_w["P90"].mean()),1),
                       "CF (%)": round(float(pfc_w["P50"].mean())/pinfo["capacity_MW"]*100,1),
                       "Confidence": pfc_w["confidence"].mode()[0]})
    st.dataframe(pd.DataFrame(rows_w), use_container_width=True, hide_index=True)



st.divider()
st.markdown("<p style='text-align:center;font-size:0.78rem;color:#94a3b8'>"
            "Urja-Munsuchane · ResponCibleAI · Physics-based forecasting + Groq LLM · "
            "Data: Open-Meteo · KREDL Karnataka</p>", unsafe_allow_html=True)


render_chatbot(
    plant_forecasts=plant_forecasts,
    cluster_forecasts=cluster_forecasts,
    region_forecast=region_forecast,
    weather_data=weather_data,
    all_plants_info=all_plants_info,
    karnataka_grid=KARNATAKA_GRID,
    groq_api_key=os.environ.get("GROQ_API_KEY", ""),
)