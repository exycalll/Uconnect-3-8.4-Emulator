import json
import math
import socket
import threading
import time
import handlers as H

HOST = "127.0.0.1"
PERF_PORT = 4446  # Uconnect Performance Pages telemetry
NAV_PORT = 4447   # Travel Link gas stations + vehicle position/heading
# Port 4445 is reserved for parksense.lua (cluster)

MAP_PROFILES = {
    "west_coast_usa": {
        "lat": 37.7749, "lon": -122.4194,
        "country": "USA", "state": "CA", "city": "Belasco City",
        "zip": "94102", "area": "415",
    },
    "east_coast_usa": {
        "lat": 44.4288, "lon": -69.0260,
        "country": "USA", "state": "ME", "city": "Firwood",
        "zip": "04915", "area": "207",
    },
    "utah": {
        "lat": 39.4998, "lon": -111.5470,
        "country": "USA", "state": "UT", "city": "Moab",
        "zip": "84532", "area": "435",
    },
    "johnson_valley": {
        "lat": 34.4500, "lon": -116.6388,
        "country": "USA", "state": "CA", "city": "Johnson Valley",
        "zip": "92285", "area": "760",
    },
    "jungle_rock_island": {
        "lat": 22.0826, "lon": -159.4955,
        "country": "USA", "state": "HI", "city": "Jungle Rock",
        "zip": "96746", "area": "808",
    },
    "small_island": {
        "lat": 34.0400, "lon": -120.3802,
        "country": "USA", "state": "CA", "city": "Small Island",
        "zip": "93101", "area": "805",
    },
    "hirochi_raceway": {
        "lat": 44.0595, "lon": -70.3875,
        "country": "USA", "state": "ME", "city": "Poland",
        "zip": "04274", "area": "207",
    },
    "industrial": {
        "lat": 29.7764, "lon": -93.9039,
        "country": "USA", "state": "TX", "city": "Port Arthur",
        "zip": "77640", "area": "409",
    },
    "derby": {
        "lat": 32.0910, "lon": -98.9338,
        "country": "USA", "state": "TX", "city": "Stephenville",
        "zip": "76401", "area": "254",
    },
    "cliff": {
        "lat": 29.5876, "lon": -94.5377,
        "country": "USA", "state": "TX", "city": "High Island",
        "zip": "77623", "area": "409",
    },
    "italy": {
        "lat": 40.9797, "lon": 14.8700,
        "country": "ITA", "state": "AV", "city": "Norte",
        "zip": "83100", "area": "0825",
    },
    "driver_training": {
        "lat": 50.3329, "lon": 6.9348,
        "country": "DEU", "state": "RP", "city": "Nürburg",
        "zip": "53520", "area": "02691",
    },
    "north_cascades": {
        "lat": 48.2554, "lon": -121.6015,
        "country": "USA", "state": "WA", "city": "Darrington",
        "zip": "98241", "area": "360",
    },
    "snowy_mountain": {
        "lat": 48.2554, "lon": -121.6015,
        "country": "USA", "state": "WA", "city": "Darrington",
        "zip": "98241", "area": "360",
    },
    "automation_test_track": {
        "lat": -44.0000, "lon": 170.0000,
        "country": "NZL", "state": "NZ", "city": "Test Track",
        "zip": "7999", "area": "03",
    },
    "gridmap_v2": {
        "lat": 39.4998, "lon": -111.5470,
        "country": "USA", "state": "UT", "city": "Test Grounds",
        "zip": "84532", "area": "435",
    },
    "smallgrid": {
        "lat": 39.4998, "lon": -111.5470,
        "country": "USA", "state": "UT", "city": "Test Grounds",
        "zip": "84532", "area": "435",
    },
}

DEFAULT_PROFILE = MAP_PROFILES["utah"]

STATE = {
    "connected": False,
    "last_seen": 0.0,
    "map_name": "",
    "pos_x": 0.0,
    "pos_y": 0.0,
    "pos_z": 0.0,
    "dir_x": 0.0,
    "dir_y": 1.0,
    "speed_ms": 0.0,
    "speed_mph": 0.0,
    "gas_stations": [],
}


def get_map_profile(map_name=None):
    key = (map_name if map_name is not None else STATE.get("map_name", "")).lower().strip()
    return MAP_PROFILES.get(key, DEFAULT_PROFILE)


def world_to_latlon(x, y, map_name=None):
    prof = get_map_profile(map_name)
    origin_lat = prof["lat"]
    origin_lon = prof["lon"]
    meters_per_deg_lat = 111320.0
    meters_per_deg_lon = max(111320.0 * math.cos(math.radians(origin_lat)), 1.0)
    lat = origin_lat + (float(y) / meters_per_deg_lat)
    lon = origin_lon + (float(x) / meters_per_deg_lon)
    return lat, lon


def heading_deg():
    return (math.degrees(math.atan2(STATE["dir_x"], STATE["dir_y"])) + 360.0) % 360.0


def _to_dir_byte(deg):
    return int(round((deg % 360.0) / 360.0 * 255.0)) & 0xFF


def publish_nav_position():
    prof = get_map_profile()
    lat, lon = world_to_latlon(STATE["pos_x"], STATE["pos_y"])
    dir_byte = _to_dir_byte(heading_deg())
    pos_eis = (
        f"<GEO>{lon:.6f} {lat:.6f}<*>"
        f"<DIR>{dir_byte}<*>"
        f"<CTR>{prof['country']}<*>"
        f"<STA>{prof['state']}<*>"
        f"<CTY>{prof['city']}<*>"
    )
    H.B.send("Navigation", {"POS_PositionInformation": {"posInfo": pos_eis}})


def _perf_listener():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((HOST, PERF_PORT))
    sock.settimeout(1.0)
    while True:
        try:
            data, _ = sock.recvfrom(8192)
            pkt = json.loads(data.decode("utf-8", errors="ignore").strip())
            if not isinstance(pkt, dict):
                continue
            STATE.update(pkt)
            STATE["connected"] = True
            STATE["last_seen"] = time.time()
        except socket.timeout:
            if time.time() - STATE["last_seen"] > 3.0:
                STATE["connected"] = False
        except Exception:
            continue


def _nav_listener():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((HOST, NAV_PORT))
    sock.settimeout(1.0)
    last_pub = 0.0
    while True:
        try:
            data, _ = sock.recvfrom(8192)
            pkt = json.loads(data.decode("utf-8", errors="ignore").strip())
            if not isinstance(pkt, dict):
                continue
            ptype = pkt.get("type")
            if ptype == "map_pois":
                STATE["map_name"] = pkt.get("map_name", STATE["map_name"])
                STATE["gas_stations"] = pkt.get("gas_stations", [])
            elif ptype == "pos":
                for k in ("map_name", "pos_x", "pos_y", "pos_z", "dir_x", "dir_y"):
                    if k in pkt:
                        STATE[k] = pkt[k]
                now = time.time()
                if now - last_pub >= 0.5:
                    last_pub = now
                    try:
                        publish_nav_position()
                    except Exception:
                        pass
            STATE["connected"] = True
            STATE["last_seen"] = time.time()
        except socket.timeout:
            if time.time() - STATE["last_seen"] > 3.0:
                STATE["connected"] = False
        except Exception:
            continue


_started = False


def init(B=None):
    global _started
    if _started:
        return
    _started = True
    threading.Thread(target=_perf_listener, daemon=True).start()
    threading.Thread(target=_nav_listener, daemon=True).start()