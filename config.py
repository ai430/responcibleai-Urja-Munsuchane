

KARNATAKA_GRID = {
    "clusters": {

        "North Karnataka Wind": {
            "type": "wind",
            "region": "North",
            "color": "#3B82F6",
            "shade_color": "#DBEAFE",
            "plants": {
                "Gadag Wind Farm": {
                    "lat": 15.42,
                    "lon": 75.62,
                    "capacity_MW": 40,
                    "type": "wind"
                },
                "Hospet Wind Farm": {
                    "lat": 15.26,
                    "lon": 76.38,
                    "capacity_MW": 35,
                    "type": "wind"
                }
            }
        },

        "Coastal Karnataka Wind": {
            "type": "wind",
            "region": "Coastal",
            "color": "#0EA5E9",
            "shade_color": "#E0F2FE",
            "plants": {
                "Mangalore Wind Farm": {
                    "lat": 12.87,
                    "lon": 74.88,
                    "capacity_MW": 30,
                    "type": "wind"
                },
                "Karwar Wind Farm": {
                    "lat": 14.81,
                    "lon": 74.13,
                    "capacity_MW": 25,
                    "type": "wind"
                }
            }
        },

        "Bellary Solar Belt": {
            "type": "solar",
            "region": "North-East",
            "color": "#F59E0B",
            "shade_color": "#FEF3C7",
            "plants": {
                "Bellary Solar Farm A": {
                    "lat": 15.14,
                    "lon": 76.92,
                    "capacity_MW": 50,
                    "type": "solar"
                },
                "Bellary Solar Farm B": {
                    "lat": 15.30,
                    "lon": 76.65,
                    "capacity_MW": 40,
                    "type": "solar"
                }
            }
        },

        "South Karnataka Solar": {
            "type": "solar",
            "region": "South",
            "color": "#EF4444",
            "shade_color": "#FEE2E2",
            "plants": {
                "Chikmagalur Solar": {
                    "lat": 13.31,
                    "lon": 75.77,
                    "capacity_MW": 25,
                    "type": "solar"
                },
                "Mysuru Solar Farm": {
                    "lat": 12.29,
                    "lon": 76.63,
                    "capacity_MW": 30,
                    "type": "solar"
                }
            }
        },

        # ── NEW: Bagalkot Solar Cluster (real KREDL GHI data) ──
        "Bagalkot Solar Cluster": {
            "type": "solar",
            "region": "North-West",
            "color": "#8B5CF6",
            "shade_color": "#EDE9FE",
            "district": "Bagalkot",
            "plants": {
                "Bagalkot Solar Plant": {
                    "lat": 16.18, "lon": 75.70,
                    "capacity_MW": 40, "type": "solar",
                    "taluka": "Bagalkot",
                    "annual_ghi": 5.83
                },
                "Jamkhandi Solar Plant": {
                    "lat": 16.52, "lon": 75.30,
                    "capacity_MW": 35, "type": "solar",
                    "taluka": "Jamkhandi",
                    "annual_ghi": 5.88
                },
                "Mudhol Solar Plant": {
                    "lat": 16.35, "lon": 75.28,
                    "capacity_MW": 30, "type": "solar",
                    "taluka": "Mudhol",
                    "annual_ghi": 5.88
                },
                "Badami Solar Plant": {
                    "lat": 15.92, "lon": 75.68,
                    "capacity_MW": 30, "type": "solar",
                    "taluka": "Badami",
                    "annual_ghi": 5.91
                },
                "Bilgi Solar Plant": {
                    "lat": 16.35, "lon": 75.61,
                    "capacity_MW": 25, "type": "solar",
                    "taluka": "Bilgi",
                    "annual_ghi": 5.90
                },
                "Hungund Solar Plant": {
                    "lat": 16.06, "lon": 76.06,
                    "capacity_MW": 25, "type": "solar",
                    "taluka": "Hungund",
                    "annual_ghi": 5.83
                }
            }
        },

        # ── NEW: Ramanagara Solar Cluster (real KREDL GHI data) ──
        "Ramanagara Solar Cluster": {
            "type": "solar",
            "region": "South-East",
            "color": "#10B981",
            "shade_color": "#D1FAE5",
            "district": "Ramanagara",
            "plants": {
                "Ramanagara Solar Plant": {
                    "lat": 12.72, "lon": 77.28,
                    "capacity_MW": 35, "type": "solar",
                    "taluka": "Ramanagara",
                    "annual_ghi": 5.90
                },
                "Magadi Solar Plant": {
                    "lat": 12.96, "lon": 77.23,
                    "capacity_MW": 30, "type": "solar",
                    "taluka": "Magadi",
                    "annual_ghi": 5.87
                },
                "Kanakapura Solar Plant": {
                    "lat": 12.55, "lon": 77.42,
                    "capacity_MW": 30, "type": "solar",
                    "taluka": "Kanakapura",
                    "annual_ghi": 5.88
                },
                "Channapatna Solar Plant": {
                    "lat": 12.65, "lon": 77.21,
                    "capacity_MW": 25, "type": "solar",
                    "taluka": "Channapatna",
                    "annual_ghi": 5.90
                }
            }
        }
    }
}



OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"

OPEN_METEO_HOURLY_VARS = [
    "shortwave_radiation",
    "cloud_cover",
    "wind_speed_10m",
    "wind_direction_10m",
    "temperature_2m",
    "direct_radiation",
    "diffuse_radiation",
]

OPEN_METEO_TIMEZONE     = "Asia/Kolkata"
OPEN_METEO_FORECAST_DAYS = 2

OPEN_METEO_HISTORICAL_URL = "https://archive-api.open-meteo.com/v1/archive"



SOLAR_PANEL_EFFICIENCY    = 0.18
SOLAR_INVERTER_EFFICIENCY = 0.96
SOLAR_SYSTEM_LOSSES       = 0.85

WIND_AIR_DENSITY    = 1.225
WIND_ROTOR_DIAMETER_M = 90
WIND_CP             = 0.40
WIND_CUT_IN_SPEED   = 3.0
WIND_RATED_SPEED    = 12.0
WIND_CUT_OUT_SPEED  = 25.0



SOLAR_UNCERTAINTY = {
    "high_confidence":   {"max_cloud": 30,  "band": 0.15, "label": "High"},
    "medium_confidence": {"max_cloud": 60,  "band": 0.25, "label": "Medium"},
    "low_confidence":    {"max_cloud": 100, "band": 0.35, "label": "Low"},
}

WIND_UNCERTAINTY = {
    "high_confidence":   {"max_speed": 8,   "band": 0.15, "label": "High"},
    "medium_confidence": {"max_speed": 15,  "band": 0.25, "label": "Medium"},
    "low_confidence":    {"max_speed": 25,  "band": 0.40, "label": "Low"},
}


CONFIDENCE_COLORS = {
    "High":   "#22C55E",
    "Medium": "#F59E0B",
    "Low":    "#EF4444",
}


DISTRICT_TALUKAS = {
    "Bagalkot": {
        "cluster": "Bagalkot Solar Cluster",
        "talukas": {
            "Bagalkot":  {"lat": 16.18, "lon": 75.70, "altitude_m": 770,  "annual_ghi": 5.83, "annual_dni": 5.31},
            "Jamkhandi": {"lat": 16.52, "lon": 75.30, "altitude_m": 543,  "annual_ghi": 5.88, "annual_dni": 5.30},
            "Mudhol":    {"lat": 16.35, "lon": 75.28, "altitude_m": 548,  "annual_ghi": 5.88, "annual_dni": 5.40},
            "Badami":    {"lat": 15.92, "lon": 75.68, "altitude_m": 586,  "annual_ghi": 5.91, "annual_dni": 5.52},
            "Bilgi":     {"lat": 16.35, "lon": 75.61, "altitude_m": 564,  "annual_ghi": 5.90, "annual_dni": 5.46},
            "Hungund":   {"lat": 16.06, "lon": 76.06, "altitude_m": 530,  "annual_ghi": 5.83, "annual_dni": 5.38},
        }
    },
    "Ramanagara": {
        "cluster": "Ramanagara Solar Cluster",
        "talukas": {
            "Ramanagara":  {"lat": 12.72, "lon": 77.28, "altitude_m": None, "annual_ghi": 5.90, "annual_dni": 5.40},
            "Magadi":      {"lat": 12.96, "lon": 77.23, "altitude_m": 926,  "annual_ghi": 5.87, "annual_dni": 5.39},
            "Kanakapura":  {"lat": 12.55, "lon": 77.42, "altitude_m": 637,  "annual_ghi": 5.88, "annual_dni": 5.40},
            "Channapatna": {"lat": 12.65, "lon": 77.21, "altitude_m": None, "annual_ghi": 5.90, "annual_dni": 5.40},
        }
    },
}


KARNATAKA_MAP_CENTER = {"lat": 14.5, "lon": 75.7}
KARNATAKA_MAP_ZOOM   = 6.5


def get_all_plants():
    """Returns flat dict of all plants across all clusters."""
    all_plants = {}
    for cluster_name, cluster in KARNATAKA_GRID["clusters"].items():
        for plant_name, plant in cluster["plants"].items():
            all_plants[plant_name] = {
                **plant,
                "cluster": cluster_name,
                "cluster_type": cluster["type"]
            }
    return all_plants


def get_cluster_capacity(cluster_name):
    """Returns total MW capacity of a cluster."""
    cluster = KARNATAKA_GRID["clusters"][cluster_name]
    return sum(p["capacity_MW"] for p in cluster["plants"].values())


def get_region_capacity():
    """Returns total MW capacity of entire Karnataka grid."""
    return sum(
        get_cluster_capacity(c) for c in KARNATAKA_GRID["clusters"]
    )


def get_plants_in_cluster(cluster_name):
    """Returns all plants belonging to a cluster."""
    return KARNATAKA_GRID["clusters"][cluster_name]["plants"]


def get_cluster_of_plant(plant_name):
    """Given a plant name, returns which cluster it belongs to."""
    for cluster_name, cluster in KARNATAKA_GRID["clusters"].items():
        if plant_name in cluster["plants"]:
            return cluster_name
    return None


def get_taluka_info(district, taluka):
    """Returns taluka data (lat, lon, GHI, DNI, altitude) from KREDL data."""
    d = DISTRICT_TALUKAS.get(district, {})
    return d.get("talukas", {}).get(taluka, None)


def get_district_cluster(district):
    """Returns the cluster name associated with a district."""
    return DISTRICT_TALUKAS.get(district, {}).get("cluster", None)


def get_all_districts():
    """Returns list of all districts with KREDL data."""
    return list(DISTRICT_TALUKAS.keys())


def get_talukas_in_district(district):
    """Returns all talukas for a given district."""
    return list(DISTRICT_TALUKAS.get(district, {}).get("talukas", {}).keys())


if __name__ == "__main__":
    all_plants = get_all_plants()
    print(f"Total plants: {len(all_plants)}")
    print(f"Total clusters: {len(KARNATAKA_GRID['clusters'])}")
    print(f"Total Karnataka capacity: {get_region_capacity()} MW")
    for cluster_name in KARNATAKA_GRID["clusters"]:
        cap = get_cluster_capacity(cluster_name)
        plants = get_plants_in_cluster(cluster_name)
        print(f"  {cluster_name}: {cap} MW | {len(plants)} plants")