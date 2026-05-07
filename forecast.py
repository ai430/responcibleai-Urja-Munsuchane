

import numpy as np
import pandas as pd

from config import (
    KARNATAKA_GRID,
    SOLAR_PANEL_EFFICIENCY,
    SOLAR_INVERTER_EFFICIENCY,
    SOLAR_SYSTEM_LOSSES,
    WIND_CUT_IN_SPEED,
    WIND_RATED_SPEED,
    WIND_CUT_OUT_SPEED,
    SOLAR_UNCERTAINTY,
    WIND_UNCERTAINTY,
    get_all_plants,
    get_cluster_capacity,
)


def calc_solar_output(ghi, cloud_cover, capacity_mw):
    """
    Estimates solar power output in MW.
    GHI in W/m², cloud_cover in %, capacity_mw in MW.
    """

    effective_ghi = ghi * (1 - cloud_cover / 100 * 0.7)

    capacity_factor = (effective_ghi / 1000) * \
                      SOLAR_PANEL_EFFICIENCY / 0.18 * \
                      SOLAR_INVERTER_EFFICIENCY * \
                      SOLAR_SYSTEM_LOSSES
    capacity_factor = np.clip(capacity_factor, 0, 1)

    capacity_factor = np.where(ghi <= 0, 0, capacity_factor)
    return capacity_factor * capacity_mw


def get_solar_uncertainty(cloud_cover):
    """Returns uncertainty band fraction based on cloud cover."""
    if cloud_cover < 30:
        return 0.15, "High"
    elif cloud_cover < 60:
        return 0.25, "Medium"
    else:
        return 0.35, "Low"



def calc_wind_output(wind_speed, capacity_mw):
    """
    Estimates wind power output in MW using simplified power curve.
    wind_speed in m/s, capacity_mw in MW.
    """
    wind_speed = np.atleast_1d(np.array(wind_speed, dtype=float))
    output = np.zeros_like(wind_speed)

    mask_ramp = (wind_speed >= WIND_CUT_IN_SPEED) & \
                (wind_speed < WIND_RATED_SPEED)
    mask_full = (wind_speed >= WIND_RATED_SPEED) & \
                (wind_speed <= WIND_CUT_OUT_SPEED)

    output[mask_ramp] = capacity_mw * (
        (wind_speed[mask_ramp] - WIND_CUT_IN_SPEED) /
        (WIND_RATED_SPEED - WIND_CUT_IN_SPEED)
    ) ** 3
    output[mask_full] = capacity_mw

    return np.clip(output, 0, capacity_mw)


def get_wind_uncertainty(wind_speed):
    """Returns uncertainty band fraction based on wind speed."""
    if wind_speed < 8:
        return 0.15, "High"
    elif wind_speed < 15:
        return 0.25, "Medium"
    else:
        return 0.40, "Low"

def forecast_plant(plant_name, weather_df, capacity_mw, plant_type):
    """
    Given weather data for a plant, returns hourly P10/P50/P90 forecast DataFrame.
    """
    df = weather_df.copy()

    p50_list, p10_list, p90_list, conf_list = [], [], [], []

    for _, row in df.iterrows():
        if plant_type == "solar":
            p50 = calc_solar_output(
                row["GHI"], row["cloud_cover"], capacity_mw
            )
            if hasattr(p50, '__len__'):
                p50 = float(p50[0])
            band, conf = get_solar_uncertainty(row["cloud_cover"])

        else:  # wind
            p50_arr = calc_wind_output(row["wind_speed"], capacity_mw)
            p50 = float(p50_arr[0]) if hasattr(p50_arr, '__len__') \
                  else float(p50_arr)
            band, conf = get_wind_uncertainty(row["wind_speed"])

        p10 = max(0, p50 * (1 - band))
        p90 = min(capacity_mw, p50 * (1 + band))

        p50_list.append(round(p50, 2))
        p10_list.append(round(p10, 2))
        p90_list.append(round(p90, 2))
        conf_list.append(conf)

    result = df[["time", "hour", "date", "GHI", "cloud_cover",
                 "wind_speed", "temperature"]].copy()
    result["plant_name"]   = plant_name
    result["plant_type"]   = plant_type
    result["capacity_MW"]  = capacity_mw
    result["P50"]          = p50_list
    result["P10"]          = p10_list
    result["P90"]          = p90_list
    result["confidence"]   = conf_list
    result["capacity_factor"] = (result["P50"] / capacity_mw).round(3)

    return result

def forecast_all_plants(weather_data):
    """
    Runs forecast for all 8 plants.
    weather_data: dict { plant_name: DataFrame }
    Returns: dict { plant_name: forecast_DataFrame }
    """
    all_plants = get_all_plants()
    forecasts = {}

    for plant_name, plant_info in all_plants.items():
        if plant_name not in weather_data:
            continue
        weather_df = weather_data[plant_name]
        fc = forecast_plant(
            plant_name,
            weather_df,
            plant_info["capacity_MW"],
            plant_info["cluster_type"]
        )
        forecasts[plant_name] = fc

    return forecasts

def aggregate_cluster_forecast(cluster_name, plant_forecasts):
    """
    Aggregates individual plant forecasts into a cluster-level forecast.
    Uses statistically correct uncertainty aggregation.
    """
    cluster = KARNATAKA_GRID["clusters"][cluster_name]
    plant_names = list(cluster["plants"].keys())

    available = [p for p in plant_names if p in plant_forecasts]
    if not available:
        return None

    base_df = plant_forecasts[available[0]][
        ["time", "hour", "date"]
    ].copy()

    p50_sum = np.zeros(len(base_df))
    p10_sum = np.zeros(len(base_df))
    p90_sum = np.zeros(len(base_df))
    variance_sum = np.zeros(len(base_df))
    total_capacity = 0

    for plant_name in available:
        fc = plant_forecasts[plant_name]
        p50_sum += fc["P50"].values
        half_band = (fc["P90"].values - fc["P10"].values) / 2
        variance_sum += half_band ** 2
        total_capacity += fc["capacity_MW"].iloc[0]

    cluster_uncertainty = np.sqrt(variance_sum) * 1.5

    cluster_df = base_df.copy()
    cluster_df["cluster_name"]  = cluster_name
    cluster_df["cluster_type"]  = cluster["type"]
    cluster_df["capacity_MW"]   = total_capacity
    cluster_df["P50"]           = p50_sum.round(2)
    cluster_df["P10"]           = np.maximum(0,
                                    p50_sum - cluster_uncertainty
                                  ).round(2)
    cluster_df["P90"]           = np.minimum(
                                    total_capacity,
                                    p50_sum + cluster_uncertainty
                                  ).round(2)
    cluster_df["capacity_factor"] = (
        cluster_df["P50"] / total_capacity
    ).round(3)

    conf_arrays = [
        plant_forecasts[p]["confidence"].values for p in available
    ]
    conf_priority = {"Low": 0, "Medium": 1, "High": 2}
    conf_reverse  = {0: "Low", 1: "Medium", 2: "High"}
    min_conf = np.array([
        min(conf_priority[c] for c in hour_confs)
        for hour_confs in zip(*conf_arrays)
    ])
    cluster_df["confidence"] = [conf_reverse[c] for c in min_conf]

    weather_cols = ["GHI", "cloud_cover", "wind_speed", "temperature"]
    for col in weather_cols:
        arrays = [plant_forecasts[p][col].values for p in available
                  if col in plant_forecasts[p].columns]
        if arrays:
            cluster_df[col] = np.mean(arrays, axis=0).round(1)

    return cluster_df


def aggregate_all_clusters(plant_forecasts):
    """
    Aggregates all plants into cluster-level forecasts.
    Returns: dict { cluster_name: cluster_forecast_DataFrame }
    """
    cluster_forecasts = {}
    for cluster_name in KARNATAKA_GRID["clusters"]:
        cf = aggregate_cluster_forecast(cluster_name, plant_forecasts)
        if cf is not None:
            cluster_forecasts[cluster_name] = cf
    return cluster_forecasts

def aggregate_region_forecast(cluster_forecasts):
    """
    Aggregates all clusters into a single Karnataka region forecast.
    Returns a single DataFrame.
    """
    if not cluster_forecasts:
        return None

    first = list(cluster_forecasts.values())[0]
    base_df = first[["time", "hour", "date"]].copy()

    p50_sum = np.zeros(len(base_df))
    p10_sum = np.zeros(len(base_df))
    p90_sum = np.zeros(len(base_df))
    total_capacity = 0

    for cf in cluster_forecasts.values():
        p50_sum += cf["P50"].values
        p10_sum += cf["P10"].values
        p90_sum += cf["P90"].values
        total_capacity += cf["capacity_MW"].iloc[0]

    region_df = base_df.copy()
    region_df["region"]         = "Karnataka"
    region_df["capacity_MW"]    = total_capacity
    region_df["P50"]            = p50_sum.round(2)
    region_df["P10"]            = p10_sum.round(2)
    region_df["P90"]            = p90_sum.round(2)
    region_df["capacity_factor"] = (p50_sum / total_capacity).round(3)

    conf_arrays = [cf["confidence"].values
                   for cf in cluster_forecasts.values()]
    conf_priority = {"Low": 0, "Medium": 1, "High": 2}
    conf_reverse  = {0: "Low", 1: "Medium", 2: "High"}
    min_conf = np.array([
        min(conf_priority[c] for c in hour_confs)
        for hour_confs in zip(*conf_arrays)
    ])
    region_df["confidence"] = [conf_reverse[c] for c in min_conf]

    return region_df

def compute_persistence_baseline(plant_forecasts):
    """
    Persistence baseline: tomorrow = today.
    Shifts today's P50 forward by 24 hours as a naive forecast.
    """
    baselines = {}
    for plant_name, fc in plant_forecasts.items():
        baseline = fc[["time", "hour", "P50"]].copy()
        # Shift values by 24 rows (24 hours back = persistence)
        baseline["persistence"] = baseline["P50"].shift(24).fillna(
            baseline["P50"].mean()
        ).round(2)
        baselines[plant_name] = baseline
    return baselines

def get_forecast_summary(forecast_df, level="plant"):
    """
    Returns a dict of key forecast stats for passing to Claude API.
    """
    next24 = forecast_df[forecast_df["hour"].between(6, 20)]
    if next24.empty:
        next24 = forecast_df

    peak_idx  = next24["P50"].idxmax()
    peak_hour = int(next24.loc[peak_idx, "hour"])
    peak_p50  = float(next24.loc[peak_idx, "P50"])

    return {
        "avg_p50":       round(float(forecast_df["P50"].mean()), 1),
        "avg_p10":       round(float(forecast_df["P10"].mean()), 1),
        "avg_p90":       round(float(forecast_df["P90"].mean()), 1),
        "peak_p50":      round(peak_p50, 1),
        "peak_hour":     peak_hour,
        "capacity_MW":   float(forecast_df["capacity_MW"].iloc[0]),
        "avg_cf":        round(float(forecast_df["capacity_factor"].mean()), 3),
        "dominant_conf": forecast_df["confidence"].mode()[0],
        "avg_cloud":     round(float(forecast_df["cloud_cover"].mean()), 1)
                         if "cloud_cover" in forecast_df.columns else None,
        "avg_wind":      round(float(forecast_df["wind_speed"].mean()), 1)
                         if "wind_speed" in forecast_df.columns else None,
    }

if __name__ == "__main__":
    from weather import fetch_all_plants_simulated

    print("=== Testing forecast.py ===\n")
    weather_data = fetch_all_plants_simulated()

  
    plant_forecasts = forecast_all_plants(weather_data)
    print("Plant forecasts:")
    for name, fc in plant_forecasts.items():
        s = get_forecast_summary(fc)
        print(f"  {name}: P50={s['avg_p50']}MW "
              f"| P10={s['avg_p10']} P90={s['avg_p90']} "
              f"| Peak={s['peak_p50']}MW at {s['peak_hour']}:00 "
              f"| Conf={s['dominant_conf']}")

  
    print("\nCluster forecasts:")
    cluster_forecasts = aggregate_all_clusters(plant_forecasts)
    for name, cf in cluster_forecasts.items():
        s = get_forecast_summary(cf, level="cluster")
        print(f"  {name}: P50={s['avg_p50']}MW "
              f"| Capacity={s['capacity_MW']}MW "
              f"| CF={s['avg_cf']} | Conf={s['dominant_conf']}")


    print("\nRegion forecast (Karnataka total):")
    region_fc = aggregate_region_forecast(cluster_forecasts)
    s = get_forecast_summary(region_fc, level="region")
    print(f"  Karnataka: P50={s['avg_p50']}MW "
          f"| P10={s['avg_p10']} P90={s['avg_p90']} "
          f"| Total Capacity={s['capacity_MW']}MW")