

import requests
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import time

from config import (
    KARNATAKA_GRID,
    OPEN_METEO_URL,
    OPEN_METEO_HOURLY_VARS,
    OPEN_METEO_TIMEZONE,
    OPEN_METEO_FORECAST_DAYS,
    OPEN_METEO_HISTORICAL_URL,
    get_all_plants,
)


def fetch_weather_for_plant(plant_name, lat, lon):
    """
    Fetches hourly weather forecast from Open-Meteo for a single plant.
    Returns a cleaned DataFrame with 48 rows (next 48 hours).
    """
    params = {
        "latitude": lat,
        "longitude": lon,
        "hourly": ",".join(OPEN_METEO_HOURLY_VARS),
        "timezone": OPEN_METEO_TIMEZONE,
        "forecast_days": OPEN_METEO_FORECAST_DAYS,
    }

    try:
        response = requests.get(OPEN_METEO_URL, params=params, timeout=10)
        response.raise_for_status()
        data = response.json()

        hourly = data["hourly"]
        df = pd.DataFrame({
            "time":               pd.to_datetime(hourly["time"]),
            "GHI":                hourly["shortwave_radiation"],
            "cloud_cover":        hourly["cloud_cover"],
            "wind_speed":         hourly["wind_speed_10m"],
            "wind_direction":     hourly["wind_direction_10m"],
            "temperature":        hourly["temperature_2m"],
            "direct_radiation":   hourly["direct_radiation"],
            "diffuse_radiation":  hourly["diffuse_radiation"],
        })


        df["plant_name"] = plant_name
        df["lat"] = lat
        df["lon"] = lon

        df["hour"]        = df["time"].dt.hour
        df["month"]       = df["time"].dt.month
        df["day_of_year"] = df["time"].dt.dayofyear
        df["date"]        = df["time"].dt.date


        df = df.ffill().fillna(0)


        df["GHI"]         = df["GHI"].clip(lower=0)
        df["cloud_cover"] = df["cloud_cover"].clip(0, 100)
        df["wind_speed"]  = df["wind_speed"].clip(lower=0)
        df["temperature"] = df["temperature"].clip(-10, 55)

        return df

    except requests.exceptions.RequestException as e:
        print(f"  Warning: Could not fetch weather for {plant_name}: {e}")
        return _empty_weather_df(plant_name, lat, lon)


def fetch_all_plants_weather():
    """
    Fetches weather for all 8 plants across all clusters.
    Returns a dict: { plant_name: DataFrame }
    Small delay between calls to be polite to the API.
    """
    all_plants = get_all_plants()
    weather_data = {}

    print(f"Fetching weather for {len(all_plants)} plants...")

    for plant_name, plant_info in all_plants.items():
        print(f"  Fetching: {plant_name}")
        df = fetch_weather_for_plant(
            plant_name,
            plant_info["lat"],
            plant_info["lon"]
        )
        weather_data[plant_name] = df
        time.sleep(0.3)  

    print(f"Done. Weather fetched for {len(weather_data)} plants.\n")
    return weather_data


def fetch_historical_weather_for_plant(plant_name, lat, lon, days_back=1):
    """
    Fetches yesterday's actual weather from Open-Meteo historical archive.
    Used for baseline comparison (forecast vs actual).
    """
    end_date   = datetime.now().date() - timedelta(days=1)
    start_date = end_date - timedelta(days=days_back - 1)

    params = {
        "latitude":  lat,
        "longitude": lon,
        "start_date": str(start_date),
        "end_date":   str(end_date),
        "hourly": ",".join([
            "shortwave_radiation",
            "cloud_cover",
            "wind_speed_10m",
            "wind_direction_10m",
            "temperature_2m",
            "direct_radiation",
            "diffuse_radiation",
        ]),
        "timezone": OPEN_METEO_TIMEZONE,
    }

    try:
        response = requests.get(
            OPEN_METEO_HISTORICAL_URL, params=params, timeout=10
        )
        response.raise_for_status()
        data = response.json()

        hourly = data["hourly"]
        df = pd.DataFrame({
            "time":              pd.to_datetime(hourly["time"]),
            "GHI":               hourly["shortwave_radiation"],
            "cloud_cover":       hourly["cloud_cover"],
            "wind_speed":        hourly["wind_speed_10m"],
            "wind_direction":    hourly["wind_direction_10m"],
            "temperature":       hourly["temperature_2m"],
            "direct_radiation":  hourly["direct_radiation"],
            "diffuse_radiation": hourly["diffuse_radiation"],
        })

        df["plant_name"] = plant_name
        df["hour"]        = df["time"].dt.hour
        df["month"]       = df["time"].dt.month
        df["date"]        = df["time"].dt.date
        df = df.ffill().fillna(0)
        df["GHI"]         = df["GHI"].clip(lower=0)
        df["cloud_cover"] = df["cloud_cover"].clip(0, 100)
        df["wind_speed"]  = df["wind_speed"].clip(lower=0)

        return df

    except requests.exceptions.RequestException as e:
        print(f"  Warning: Could not fetch historical for {plant_name}: {e}")
        return _empty_weather_df(plant_name, lat, lon)


def fetch_all_plants_historical():
    """
    Fetches yesterday's weather for all 8 plants.
    Returns dict: { plant_name: DataFrame }
    """
    all_plants = get_all_plants()
    historical_data = {}

    print("Fetching historical weather for all plants...")
    for plant_name, plant_info in all_plants.items():
        print(f"  Fetching historical: {plant_name}")
        df = fetch_historical_weather_for_plant(
            plant_name,
            plant_info["lat"],
            plant_info["lon"]
        )
        historical_data[plant_name] = df
        time.sleep(0.3)

    print(f"Done. Historical data fetched for {len(historical_data)} plants.\n")
    return historical_data

def get_next_24h(weather_df):
    """
    Filters a weather DataFrame to only the next 24 hours from now.
    """
    now       = pd.Timestamp.now(tz=None).floor("h")
    end_time  = now + timedelta(hours=24)
    mask      = (weather_df["time"] >= now) & (weather_df["time"] < end_time)
    return weather_df[mask].reset_index(drop=True)


def get_tomorrow(weather_df):
    """
    Filters weather DataFrame to tomorrow's date only (full day).
    """
    tomorrow = (datetime.now() + timedelta(days=1)).date()
    return weather_df[weather_df["date"] == tomorrow].reset_index(drop=True)


def get_weather_summary(weather_df):
    """
    Creates a plain text weather summary for a plant's next 24h forecast.
    This gets passed to Claude API as context.
    """
    df = get_next_24h(weather_df)
    if df.empty:
        df = weather_df.head(24)

    avg_cloud   = df["cloud_cover"].mean()
    avg_ghi     = df["GHI"].mean()
    avg_wind    = df["wind_speed"].mean()
    max_wind    = df["wind_speed"].max()
    avg_temp    = df["temperature"].mean()
    peak_ghi    = df["GHI"].max()
    peak_hour   = df.loc[df["GHI"].idxmax(), "hour"] if not df.empty else 12

    summary = (
        f"Average cloud cover: {avg_cloud:.0f}%. "
        f"Average GHI: {avg_ghi:.0f} W/m². "
        f"Peak GHI: {peak_ghi:.0f} W/m² at {peak_hour}:00. "
        f"Average wind speed: {avg_wind:.1f} m/s, peak: {max_wind:.1f} m/s. "
        f"Average temperature: {avg_temp:.1f}°C."
    )
    return summary


def _empty_weather_df(plant_name, lat, lon):
    """
    Returns an empty but correctly structured DataFrame
    if the API call fails. Prevents crashes downstream.
    """
    times = pd.date_range(
        start=datetime.now().replace(minute=0, second=0, microsecond=0),
        periods=48,
        freq="h"
    )
    df = pd.DataFrame({
        "time":             times,
        "GHI":              np.zeros(48),
        "cloud_cover":      np.full(48, 50.0),
        "wind_speed":       np.full(48, 5.0),
        "wind_direction":   np.full(48, 180.0),
        "temperature":      np.full(48, 28.0),
        "direct_radiation": np.zeros(48),
        "diffuse_radiation":np.zeros(48),
        "plant_name":       plant_name,
        "lat":              lat,
        "lon":              lon,
        "hour":             times.hour,
        "month":            times.month,
        "day_of_year":      times.day_of_year,
        "date":             times.date,
    })
    return df


if __name__ == "__main__":

    print("=== Testing single plant fetch ===")
    df = fetch_weather_for_plant("Bellary Solar Farm A", 15.14, 76.92)
    print(f"Rows fetched: {len(df)}")
    print(f"Columns: {list(df.columns)}")
    print(f"Time range: {df['time'].min()} → {df['time'].max()}")
    print()


    next24 = get_next_24h(df)
    print(f"Next 24h rows: {len(next24)}")
    print(next24[["time", "hour", "GHI", "cloud_cover",
                  "wind_speed", "temperature"]].head(6).to_string(index=False))
    print()

    summary = get_weather_summary(df)
    print(f"Weather summary for LLM:\n{summary}")
    print()

    print("=== Testing all plants fetch ===")
    all_weather = fetch_all_plants_weather()
    for name, data in all_weather.items():
        print(f"  {name}: {len(data)} rows, "
              f"avg GHI={data['GHI'].mean():.0f} W/m², "
              f"avg wind={data['wind_speed'].mean():.1f} m/s")


def generate_simulated_weather(plant_name, lat, lon, plant_type="solar"):
    """
    Generates realistic simulated weather for Karnataka.
    Use this for local testing if Open-Meteo is unavailable.
    Mimics real Karnataka May weather patterns.
    """
    times = pd.date_range(
        start=datetime.now().replace(minute=0, second=0, microsecond=0),
        periods=48, freq="h"
    )
    hours = times.hour.values

    if plant_type == "solar":
        ghi_base = np.maximum(0,
            800 * np.sin(np.pi * (hours - 6) / 12) *
            (hours >= 6) * (hours <= 18)
        )
        cloud = np.where(
            hours < 12,
            np.random.uniform(10, 30, 48),   
            np.random.uniform(30, 60, 48)    
        )
        ghi = ghi_base * (1 - cloud / 100) + np.random.normal(0, 20, 48)
        ghi = np.maximum(0, ghi)
        wind = np.random.uniform(2, 6, 48)

    else:  
    
        wind = np.where(
            hours < 10,
            np.random.uniform(3, 7, 48),
            np.random.uniform(8, 18, 48)
        )
        cloud = np.random.uniform(20, 50, 48)
        ghi   = np.maximum(0,
            500 * np.sin(np.pi * (hours - 6) / 12) *
            (hours >= 6) * (hours <= 18)
        )

    temp = 28 + 5 * np.sin(np.pi * (hours - 6) / 12) + np.random.normal(0, 1, 48)

    df = pd.DataFrame({
        "time":             times,
        "GHI":              np.maximum(0, ghi),
        "cloud_cover":      np.clip(cloud, 0, 100),
        "wind_speed":       np.maximum(0, wind),
        "wind_direction":   np.random.uniform(180, 270, 48),
        "temperature":      np.clip(temp, 20, 45),
        "direct_radiation": np.maximum(0, ghi * 0.7),
        "diffuse_radiation":np.maximum(0, ghi * 0.3),
        "plant_name":       plant_name,
        "lat":              lat,
        "lon":              lon,
        "hour":             hours,
        "month":            times.month,
        "day_of_year":      times.day_of_year,
        "date":             times.date,
    })
    return df


def fetch_all_plants_simulated():
    """
    Returns simulated weather for all 8 plants.
    Drop-in replacement for fetch_all_plants_weather() during development.
    """
    from config import get_all_plants, KARNATAKA_GRID
    all_plants = get_all_plants()
    weather_data = {}
    for plant_name, info in all_plants.items():
        cluster_type = info["cluster_type"]
        weather_data[plant_name] = generate_simulated_weather(
            plant_name, info["lat"], info["lon"], plant_type=cluster_type
        )
    print(f"Simulated weather generated for {len(weather_data)} plants.")
    return weather_data