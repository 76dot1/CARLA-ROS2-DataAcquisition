"""JSON 구조 검사와 실행 준비 검사를 분리한다. 서버 검증은 하지 않는다."""

import json
from pathlib import Path

from .types import finite


def load_json(path: Path) -> dict:
    def pairs(items):
        result = {}
        for key, value in items:
            if key in result:
                raise ValueError(f"duplicate key: {key}")
            result[key] = value
        return result

    def invalid_constant(value):
        raise ValueError(f"non-standard JSON number: {value}")

    with path.open(encoding="utf-8") as stream:
        return json.load(stream, object_pairs_hook=pairs, parse_constant=invalid_constant)


def _point(value) -> bool:
    return isinstance(value, list) and len(value) == 3 and all(finite(x) for x in value)


def _keys(data, keys: set[str]) -> list[str]:
    if not isinstance(data, dict):
        return ["JSON root must be an object"]
    errors = [f"missing key: {k}" for k in sorted(keys - data.keys())]
    errors += [f"unknown key: {k}" for k in sorted(data.keys() - keys)]
    return errors


def validate_project(data, runtime: bool = True) -> list[str]:
    keys = {"schema_version", "map", "route", "spawn", "map_route_verified", "weather",
            "initial_speed_kmh", "max_speed_kmh", "fixed_delta_seconds", "seed"}
    errors = _keys(data, keys)
    if errors:
        return errors
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        errors.append("schema_version must be 1")
    if data["map"] is not None and (not isinstance(data["map"], str) or not data["map"].strip()):
        errors.append("map must be a non-empty string or null")
    route = data["route"]
    if route is not None and (not isinstance(route, list) or len(route) < 2
                              or not all(_point(p) for p in route)):
        errors.append("route must contain at least two [x_m,y_m,z_m] points or be null")
    if data["spawn"] is not None and not _point(data["spawn"]):
        errors.append("spawn must be [x_m,y_m,z_m] or null")
    if type(data["map_route_verified"]) is not bool:
        errors.append("map_route_verified must be bool")
    if data["weather"] != "clear_noon_dry":
        errors.append("M0 scope permits clear_noon_dry only")
    speeds = (data["initial_speed_kmh"], data["max_speed_kmh"])
    if not all(finite(v) and 0 < v <= 30 for v in speeds):
        errors.append("speeds must be finite, positive and at most 30 km/h")
    elif speeds[0] > speeds[1]:
        errors.append("initial speed exceeds maximum")
    if not finite(data["fixed_delta_seconds"]) or not 0 < data["fixed_delta_seconds"] <= 0.1:
        errors.append("fixed_delta_seconds must be in (0,0.1]")
    if type(data["seed"]) is not int or data["seed"] < 0:
        errors.append("seed must be a nonnegative integer")
    if runtime:
        for key in ("map", "route", "spawn"):
            if data[key] is None:
                errors.append(f"runtime requires {key}; currently unset")
        if data["map_route_verified"] is not True:
            errors.append("runtime requires map_route_verified=true after actual verification")
    return errors


def validate_scenario(data, runtime: bool = True) -> list[str]:
    keys = {"schema_version", "id", "kind", "timeout_s", "stop_boundary",
            "signal_red_duration_s", "lead_spawn", "lead_speed_kmh"}
    errors = _keys(data, keys)
    if errors:
        return errors
    if type(data["schema_version"]) is not int or data["schema_version"] != 1:
        errors.append("schema_version must be 1")
    if not isinstance(data["id"], str) or not data["id"].strip():
        errors.append("id must be a non-empty string")
    if data["kind"] not in ("normal", "red_light", "lead_vehicle"):
        errors.append("unknown scenario kind")
        return errors
    if not finite(data["timeout_s"]) or data["timeout_s"] <= 0:
        errors.append("timeout_s must be positive and finite")
    boundary = data["stop_boundary"]
    if boundary is not None and (not isinstance(boundary, list) or len(boundary) != 2
                                 or not all(_point(p) for p in boundary) or boundary[0] == boundary[1]):
        errors.append("stop_boundary must be two distinct 3D endpoints or null")
    if data["lead_spawn"] is not None and not _point(data["lead_spawn"]):
        errors.append("lead_spawn must be a 3D point or null")
    for key in ("signal_red_duration_s", "lead_speed_kmh"):
        value = data[key]
        if value is not None and (not finite(value) or value < 0
                                  or (key == "signal_red_duration_s" and value == 0)
                                  or (key == "lead_speed_kmh" and value > 30)):
            errors.append(f"invalid {key}")
    relevant = {"normal": (), "red_light": ("stop_boundary", "signal_red_duration_s"),
                "lead_vehicle": ("lead_spawn", "lead_speed_kmh")}.get(data["kind"], ())
    for key in ("stop_boundary", "signal_red_duration_s", "lead_spawn", "lead_speed_kmh"):
        if key not in relevant and data[key] is not None:
            errors.append(f"{key} is not used by this scenario")
        if runtime and key in relevant and data[key] is None:
            errors.append(f"runtime requires {key}; currently unset")
    return errors
