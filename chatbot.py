
import json
import os
import datetime
import streamlit as st


def build_dashboard_context(
    plant_forecasts=None,
    cluster_forecasts=None,
    region_forecast=None,
    weather_data=None,
    all_plants_info=None,
    karnataka_grid=None,
):
    ctx = {
        "time": datetime.datetime.now().strftime("%d %b %Y, %H:%M IST"),
        "grid": "Karnataka Grid — 6 clusters, 18 plants, 580 MW",
        "region": {},
        "clusters": {},
        "plants": {},
        "weather": {},
    }

    if region_forecast is not None:
        r = region_forecast
        r_use = r[r["hour"].between(6, 18)]
        if r_use.empty:
            r_use = r
        try:
            peak_idx = r_use["P50"].idxmax()
            ctx["region"] = {
                "p50": round(float(r_use["P50"].mean()), 1),
                "p10": round(float(r_use["P10"].mean()), 1),
                "p90": round(float(r_use["P90"].mean()), 1),
                "conf": r_use["confidence"].mode()[0],
                "peak_mw": round(float(r_use.loc[peak_idx, "P50"]), 1),
                "peak_hr": int(r_use.loc[peak_idx, "hour"]),
            }
        except Exception:
            pass

    if cluster_forecasts and karnataka_grid:
        for cname, cf in cluster_forecasts.items():
            c_use = cf[cf["hour"].between(6, 20)]
            if c_use.empty:
                c_use = cf
            try:
                ctype = karnataka_grid["clusters"][cname]["type"]
                cap = float(cf["capacity_MW"].iloc[0])
                p50 = round(float(c_use["P50"].mean()), 1)
                peak_idx = c_use["P50"].idxmax()
                ctx["clusters"][cname] = {
                    "type": ctype,
                    "cap": cap,
                    "p50": p50,
                    "p10": round(float(c_use["P10"].mean()), 1),
                    "p90": round(float(c_use["P90"].mean()), 1),
                    "cf_pct": round(p50 / cap * 100, 1),
                    "conf": c_use["confidence"].mode()[0],
                    "peak_mw": round(float(c_use.loc[peak_idx, "P50"]), 1),
                    "peak_hr": int(c_use.loc[peak_idx, "hour"]),
                }
            except Exception:
                pass

    if plant_forecasts and all_plants_info:
        for pname, pfc in plant_forecasts.items():
            pinfo = all_plants_info.get(pname, {})
            ptype = pinfo.get("cluster_type", "unknown")
            try:
                cap = float(pfc["capacity_MW"].iloc[0])
                p_use = pfc[pfc["hour"].between(6, 20)] if ptype == "solar" else pfc
                if p_use.empty:
                    p_use = pfc
                p50 = round(float(p_use["P50"].mean()), 1)
                ctx["plants"][pname] = {
                    "type": ptype,
                    "cluster": pinfo.get("cluster", ""),
                    "cap": cap,
                    "p50": p50,
                    "p10": round(float(p_use["P10"].mean()), 1),
                    "p90": round(float(p_use["P90"].mean()), 1),
                    "cf_pct": round(p50 / cap * 100, 1),
                    "conf": p_use["confidence"].mode()[0],
                }
            except Exception:
                pass

    if weather_data:
        for pname, wdf in list(weather_data.items())[:6]:
            try:
                w24 = wdf.head(24)
                ctx["weather"][pname] = {
                    "cloud": round(float(w24["cloud_cover"].mean()), 0),
                    "wind_avg": round(float(w24["wind_speed"].mean()), 1),
                    "wind_max": round(float(w24["wind_speed"].max()), 1),
                    "temp": round(float(w24["temperature"].mean()), 1),
                    "ghi_avg": round(float(w24["GHI"].mean()), 0),
                    "ghi_peak": round(float(w24["GHI"].max()), 0),
                }
            except Exception:
                pass

    return ctx


def rules(q: str, ctx: dict) -> str:
    q = q.lower()

    if any(w in q for w in ["karnataka", "total", "region", "overall", "grid"]):
        r = ctx.get("region", {})
        if r:
            return (
                f"**Karnataka Grid (24h)**\n\n"
                f"- P50: **{r['p50']} MW** | P10: {r['p10']} MW | P90: {r['p90']} MW\n"
                f"- Confidence: **{r['conf']}**\n"
                f"- Peak: **{r['peak_mw']} MW** at {r['peak_hr']}:00\n\n"
                f"Total capacity: 580 MW across 6 clusters."
            )

    if any(w in q for w in ["wind", "gadag", "hospet", "mangalore", "karwar", "coastal"]):
        wc = [(n, v) for n, v in ctx.get("clusters", {}).items() if v["type"] == "wind"]
        if wc:
            lines = "\n".join(
                f"- **{n.replace(' Karnataka Wind','').replace(' Karnataka','')}**: "
                f"P50={v['p50']} MW, CF={v['cf_pct']}%, Conf={v['conf']}, "
                f"Peak={v['peak_mw']} MW @ {v['peak_hr']}:00"
                for n, v in wc
            )
            return f"**Wind Forecasts (24h)**\n\n{lines}\n\n💨 Wind generates 24/7. Cut-in: 3 m/s | Cut-out: 25 m/s."

    if any(w in q for w in ["solar", "bellary", "bagalkot", "ramanagara", "mysuru", "chikmagalur", "south"]):
        sc = [(n, v) for n, v in ctx.get("clusters", {}).items() if v["type"] == "solar"]
        if sc:
            lines = "\n".join(
                f"- **{n.replace(' Solar','').replace(' Cluster','').replace(' Belt','')}**: "
                f"P50={v['p50']} MW, CF={v['cf_pct']}%, Conf={v['conf']}"
                for n, v in sc
            )
            return f"**Solar Forecasts (daytime avg)**\n\n{lines}\n\n☀ Solar generates 06:00–18:00 only."

    if any(w in q for w in ["weather", "cloud", "temp", "ghi", "radiation"]):
        w = ctx.get("weather", {})
        keys = list(w.keys())[:4]
        if keys:
            lines = "\n".join(
                f"- **{k.split(' ')[0]}**: ☁ {w[k]['cloud']}% | "
                f"💨 {w[k]['wind_avg']} m/s (max {w[k]['wind_max']}) | "
                f"🌡 {w[k]['temp']}°C | ☀ {w[k]['ghi_avg']} W/m²"
                for k in keys
            )
            return f"**Weather (next 24h)**\n\n{lines}"

    if any(w in q for w in ["confidence", "uncertain", "reliable"]):
        return (
            "**Forecast Confidence Bands**\n\n"
            "🟢 **High** — ±15% error (clear sky / steady wind)\n"
            "🟡 **Medium** — ±25% error (partial cloud cover)\n"
            "🔴 **Low** — ±40% error (heavy cloud / gusty wind)\n\n"
            "**P10** = pessimistic · **P50** = central · **P90** = optimistic"
        )

    if any(w in q for w in ["yesterday", "historical", "actual", "comparison"]):
        return (
            "Yesterday's data is in the **📊 Yesterday** tab inside each cluster or plant view. "
            "It compares the formula forecast against actual output and shows MAE (Mean Absolute Error) in MW."
        )

    if any(w in q for w in ["peak", "highest", "maximum", "best"]):
        clusters = ctx.get("clusters", {})
        sorted_c = sorted(clusters.items(), key=lambda x: x[1]["p50"], reverse=True)
        lines = "\n".join(
            f"{i+1}. **{n.split(' ')[0]}** ({v['type']}): {v['p50']} MW — "
            f"Peak {v['peak_mw']} MW @ {v['peak_hr']}:00"
            for i, (n, v) in enumerate(sorted_c[:4])
        )
        return f"**Top clusters by P50**\n\n{lines}"

    if any(w in q for w in ["capacity", "install", "mw", "megawatt"]):
        return (
            "**Karnataka Installed Capacity**\n\n"
            "- Total: **580 MW** (6 clusters, 18 plants)\n"
            "- ☀ Solar: Bellary 90 + S.Karnataka 55 + Bagalkot 185 + Ramanagara 120 MW\n"
            "- 💨 Wind: N.Karnataka 75 + Coastal 55 MW"
        )

    return (
        "I can help you with:\n\n"
        "- **Forecasts** — P10/P50/P90 for clusters & plants\n"
        "- **Wind** — North Karnataka & Coastal clusters\n"
        "- **Solar** — Bellary, Bagalkot, Ramanagara, South Karnataka\n"
        "- **Weather** — GHI, cloud cover, wind speed, temperature\n"
        "- **Yesterday** — comparison & MAE accuracy data\n"
        "- **Confidence** — uncertainty levels explained\n\n"
        "Try asking: *\"24h forecast for Karnataka?\"*"
    )


def call_groq(user_msg: str, ctx: dict, history: list, api_key: str) -> str:
    import urllib.request

    system_prompt = (
        "You are an AI assistant for Urja-Munsuchane, a Karnataka solar and wind power forecast dashboard.\n"
        "Answer questions about forecasts, weather, clusters, plants, and confidence levels.\n"
        "Be concise (under 120 words). Use **bold** for key numbers.\n"
        "Solar = 06:00-18:00 only. Wind = 24/7.\n"
        "P10=low estimate, P50=central forecast, P90=high estimate.\n"
        "High confidence = ±15%, Medium = ±25%, Low = ±40%.\n"
        f"Current dashboard data:\n{json.dumps(ctx, ensure_ascii=False)}"
    )

    messages = [{"role": "system", "content": system_prompt}]

    for turn in history[-6:]:
        messages.append({"role": turn["role"], "content": turn["content"]})
    messages.append({"role": "user", "content": user_msg})

    payload = json.dumps({
        "model": "llama-3.3-70b-versatile",
        "max_tokens": 256,
        "temperature": 0.4,
        "messages": messages,
    }).encode()

    req = urllib.request.Request(
        "https://api.groq.com/openai/v1/chat/completions",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        data = json.loads(resp.read())
    return data["choices"][0]["message"]["content"].strip()



def render_chatbot(
    plant_forecasts=None,
    cluster_forecasts=None,
    region_forecast=None,
    weather_data=None,
    all_plants_info=None,
    karnataka_grid=None,
    groq_api_key: str = "",
):
    """
    Renders a simple inline Streamlit chatbot.
    Drop this anywhere in app.py — no iframes, no floating widgets.
    """
    st.subheader("⚡ Grid Forecast Assistant")
    st.caption("Ask about solar/wind forecasts, weather, clusters, confidence levels.")

    if "chatbot_ctx" not in st.session_state:
        st.session_state.chatbot_ctx = build_dashboard_context(
            plant_forecasts=plant_forecasts,
            cluster_forecasts=cluster_forecasts,
            region_forecast=region_forecast,
            weather_data=weather_data,
            all_plants_info=all_plants_info,
            karnataka_grid=karnataka_grid,
        )


    if "chatbot_history" not in st.session_state:
        st.session_state.chatbot_history = []
        st.session_state.chatbot_history.append({
            "role": "assistant",
            "content": (
                "Namaskara! 👋 I'm your Karnataka Grid AI assistant.\n\n"
                "Ask me about **solar & wind forecasts**, weather conditions, "
                "confidence levels, cluster performance, or plant data."
            ),
        })

    SUGGESTIONS = [
        "24h forecast for Karnataka?",
        "Wind generation today?",
        "Best solar cluster?",
        "Weather conditions?",
        "Low confidence plants?",
        "Peak solar hour today?",
    ]
    if len(st.session_state.chatbot_history) == 1:
        st.markdown("**Quick questions:**")
        cols = st.columns(3)
        for i, s in enumerate(SUGGESTIONS):
            if cols[i % 3].button(s, key=f"sug_{i}", use_container_width=True):
                st.session_state._chatbot_pending = s
                st.rerun()


    for turn in st.session_state.chatbot_history:
        with st.chat_message(turn["role"]):
            st.markdown(turn["content"])

    pending = st.session_state.pop("_chatbot_pending", None)

    user_input = st.chat_input("Ask about forecasts, weather, clusters...")

    query = pending or user_input
    if not query:
        return


    with st.chat_message("user"):
        st.markdown(query)
    st.session_state.chatbot_history.append({"role": "user", "content": query})


    with st.chat_message("assistant"):
        with st.spinner("Thinking..."):
            api_key = groq_api_key or os.environ.get("GROQ_API_KEY", "")
            reply = ""

            if api_key and len(api_key) > 10:
                try:
                    reply = call_groq(
                        query,
                        st.session_state.chatbot_ctx,
                        st.session_state.chatbot_history[:-1],  
                        api_key,
                    )
                except Exception as e:
                    st.warning(f"Groq unavailable ({e}), using built-in answers.")

            if not reply:
                reply = rules(query, st.session_state.chatbot_ctx)

        st.markdown(reply)

    st.session_state.chatbot_history.append({"role": "assistant", "content": reply})