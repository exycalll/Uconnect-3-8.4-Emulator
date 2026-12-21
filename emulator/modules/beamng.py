"""BeamNG UDP telemetry listener for Uconnect emulator.

Listens on 127.0.0.1:4446 for JSON packets forwarded by beamng_bridge.py,
syncs Camera.prndstatus, updates XMFuel Travel Link prices, and overrides
/api/perf while BeamNG is live.
"""
import json
import math
import socket
import sys
import threading
import time

LISTEN_HOST = "127.0.0.1"
LISTEN_PORT = 4446
TIMEOUT_SEC = 1.5
FUEL_PUSH_INTERVAL = 2.0

B = None
LIVE = {}
LAST_RX = 0.0
_last_gear = None
_orig_api_perf = None
_last_fuel_push = 0.0
_last_fuel_sig = None


def _f_to_c(f):
    return (float(f) - 32.0) * 5.0 / 9.0


def _map_gear_prnd(gear_val):
    g = str(gear_val).upper()
    if g in ("R", "-1"):
        return "R"
    if g in ("N", "0"):
        return "N"
    if g == "P":
        return "P"
    return "D"


def _map_gear_num(data):
    g = data.get("gear_index")
    if isinstance(g, (int, float)):
        return int(g)
    raw = str(data.get("gear", "1")).upper()
    if raw in ("R", "-1"):
        return -1
    if raw in ("N", "P", "0"):
        return 0
    try:
        return int(raw)
    except ValueError:
        return 1


def _is_connected():
    return bool(LAST_RX) and (time.monotonic() - LAST_RX) < TIMEOUT_SEC


def _get_sxm_module():
    return sys.modules.get("modules.sxm") or sys.modules.get("sxm")


def _sync_fuel_list(fuel_list, now):
    global _last_fuel_push, _last_fuel_sig
    if not isinstance(fuel_list, list) or not fuel_list:
        return

    sig = tuple(
        (s.get("stationID"), s.get("name"), s.get("distance"), s.get("regular"))
        for s in fuel_list
    )
    if sig == _last_fuel_sig and (now - _last_fuel_push) < FUEL_PUSH_INTERVAL:
        return

    _last_fuel_sig = sig
    _last_fuel_push = now

    sxm_mod = _get_sxm_module()
    if sxm_mod is not None:
        sxm_mod.FUEL_DATA = fuel_list

    B.mod("XMFuel")["fuelList"] = fuel_list
    B.send("XMFuel", {"fuelList": fuel_list})


def _on_packet(data):
    global LAST_RX, _last_gear
    now = time.monotonic()
    LIVE.update(data)
    LAST_RX = now

    gear_prnd = _map_gear_prnd(data.get("gear", "N"))
    if gear_prnd != _last_gear:
        _last_gear = gear_prnd
        B.mod("Camera")["prndstatus"] = {"prndstatus": gear_prnd}
        B.send("Camera", {"prndstatus": {"prndstatus": gear_prnd}})

    if "fuel_list" in data:
        _sync_fuel_list(data["fuel_list"], now)


def _build_timers(d):
    cur, best = {}, {}
    if d.get("t_0_60") is not None:
        cur["et60"] = d["t_0_60"]
    if d.get("t_0_100") is not None:
        cur["et100"] = d["t_0_100"]
    if d.get("t_eighth") is not None:
        cur["eighth"] = d["t_eighth"]
    if d.get("eighth_trap_mph") is not None:
        cur["eighth_mph"] = d["eighth_trap_mph"]
    if d.get("t_quarter") is not None:
        cur["quarter"] = d["t_quarter"]
    if d.get("quarter_trap_mph") is not None:
        cur["quarter_mph"] = d["quarter_trap_mph"]

    if d.get("best_0_60") is not None:
        best["et60"] = d["best_0_60"]
    if d.get("best_quarter") is not None:
        best["quarter"] = d["best_quarter"]

    return {"current": cur, "last": dict(cur), "best": best}


def _api_perf_beamng():
    # Start from perfpages' own dict so visible, trim, line, units, trans, and theme match.
    base = _orig_api_perf() if _orig_api_perf else {}
    if not _is_connected():
        return base

    d = LIVE
    rpm = float(d.get("rpm", 0.0))
    throttle = float(d.get("throttle", 0.0)) / 100.0
    boost_psi = float(d.get("boost_psi", 0.0))
    g_lat = float(d.get("g_lat", 0.0))
    g_long = float(d.get("g_long", 0.0))

    # Convert BeamNG units to what perfpages.py expects (°C temps, absolute kPa boost).
    cool_t = _f_to_c(d.get("coolant_f", 190.0))
    oil_t = _f_to_c(d.get("oil_f", 200.0))
    # Absolute manifold pressure (kPa) matching the 0-250 kPa gauge (~101.3 kPa atmospheric).
    boost_kpa = max(0.0, 101.3 + boost_psi * 6.89476) if base.get("trim") == "hellcat" else 0.0

    base.update({
        "speed_mph": float(d.get("speed_mph", 0.0)),
        "rpm": rpm,
        "gear": _map_gear_num(d),
        "hp": float(d.get("hp", 0.0)),
        "tq": float(d.get("torque_ftlb", 0.0)),
        "oil_p_kpa": min(650.0, 120.0 + rpm * 0.075),
        "oil_t": oil_t,
        "cool_t": cool_t,
        "trans_t": base.get("trans_t", 80.0),
        "iat": base.get("iat", 28.0),
        "ic_t": base.get("ic_t", 32.0),
        "batt": 14.1 + 0.05 * math.sin(time.time()),
        "boost_kpa": boost_kpa,
        "afr": 14.7 - 3.2 * throttle,
        "long_g": g_long,
        "lat_g": g_lat,
        "steer_deg": float(d.get("steering", 0.0)),
        "peak": {
            "left": max(0.0, -float(d.get("peak_g_lat", 0.0))),
            "right": max(0.0, float(d.get("peak_g_lat", 0.0))),
            "accel": max(0.0, float(d.get("peak_g_long_accel", 0.0))),
            "brake": max(0.0, -float(d.get("peak_g_long_brake", 0.0))),
        },
        "timers": _build_timers(d),
        "mode": "beamng",
    })
    return base


def _install_perf_hook():
    global _orig_api_perf
    if "/api/perf" in B.API and B.API["/api/perf"] is not _api_perf_beamng:
        _orig_api_perf = B.API["/api/perf"]
        B.API["/api/perf"] = _api_perf_beamng
        B.log("--", "beamng: hooked /api/perf")


def _listen_loop():
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((LISTEN_HOST, LISTEN_PORT))
    sock.settimeout(1.0)
    B.log("--", f"beamng: listening on {LISTEN_HOST}:{LISTEN_PORT}")

    while True:
        try:
            raw, _ = sock.recvfrom(65535)
        except socket.timeout:
            continue
        except OSError:
            break
        try:
            data = json.loads(raw.decode("utf-8").strip())
            if isinstance(data, dict):
                _on_packet(data)
        except (UnicodeDecodeError, json.JSONDecodeError):
            continue


def init(backend):
    global B
    B = backend
    B.API["/api/beamng"] = lambda: {
        "connected": _is_connected(),
        "telemetry": LIVE,
    }
    # Defer briefly so modules/perfpages.py finishes registering /api/perf first
    # (pkgutil loads beamng.py alphabetically before perfpages.py).
    threading.Timer(0.5, _install_perf_hook).start()
    threading.Thread(target=_listen_loop, daemon=True).start()