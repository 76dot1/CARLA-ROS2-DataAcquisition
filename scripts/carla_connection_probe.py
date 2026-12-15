"""One-vehicle CARLA connection diagnostic; not the project's M1 controller.
All CARLA objects stay within the diagnostic adapter. Public output is JSON data.
"""
from __future__ import annotations
import argparse
import datetime
import json
import math
import sys
import time
from pathlib import Path


class CarlaConnectionProbeAdapter:
    def run(self, host: str, port: int) -> dict:
        result = {"status": "FAIL", "source": "CARLA_GROUND_TRUTH",
                  "host": host, "port": port, "python": sys.version,
                  "started_at": datetime.datetime.now().astimezone().isoformat(),
                  "scope": "1A Windows same-host diagnostic, not M1",
                  "samples": [], "cleanup": {}, "seed": None,
                  "seed_note": "No random selection: spawn points in map order"}
        world = vehicle = original = None
        deadline = time.monotonic() + 120
        try:
            import carla
            client = carla.Client(host, port)
            client.set_timeout(10.0)
            result["client_version"] = client.get_client_version()
            result["server_version"] = client.get_server_version()
            if result["client_version"] != result["server_version"]:
                raise RuntimeError("Server/client versions differ")
            if result["client_version"] != "0.9.16":
                raise RuntimeError("Unexpected CARLA version")
            world = client.get_world()
            result["map"] = world.get_map().name
            result["weather"] = str(world.get_weather())
            result["initial_frame"] = world.get_snapshot().frame
            if world.get_actors().filter("vehicle.*"):
                raise RuntimeError("Existing vehicles found; refusing to alter shared scene")
            original = world.get_settings()
            result["original_settings"] = str(original)
            settings = world.get_settings()
            settings.synchronous_mode = True
            settings.fixed_delta_seconds = 0.05
            settings.substepping = True
            settings.max_substep_delta_time = 0.01
            settings.max_substeps = 10
            world.apply_settings(settings)
            result["test_settings"] = str(world.get_settings())
            blueprint = world.get_blueprint_library().find("vehicle.lincoln.mkz_2020")
            blueprint.set_attribute("role_name", "codex_1a_connection_probe")
            for index, transform in enumerate(world.get_map().get_spawn_points()[:20]):
                vehicle = world.try_spawn_actor(blueprint, transform)
                if vehicle is not None:
                    result["spawn_index"] = index
                    result["spawn_transform"] = str(transform)
                    break
            if vehicle is None:
                raise RuntimeError("No free spawn within first 20 map points")
            result["actor_id"] = vehicle.id
            result["blueprint"] = vehicle.type_id
            previous_frame = None
            for step in range(140):
                if time.monotonic() > deadline:
                    raise TimeoutError("Probe wall-clock budget exceeded")
                phase = "settle" if step < 20 else "accelerate" if step < 60 else "brake"
                command = carla.VehicleControl(throttle=0.3 if phase == "accelerate" else 0.0,
                                              brake=0.0 if phase == "accelerate" else 1.0)
                vehicle.apply_control(command)
                frame = world.tick(10.0)
                snapshot = world.get_snapshot()
                actor_snapshot = snapshot.find(vehicle.id)
                if actor_snapshot is None:
                    raise RuntimeError("Actor observation missing")
                if frame != snapshot.frame or (previous_frame is not None and frame != previous_frame + 1):
                    raise RuntimeError("Nonconsecutive frame or another tick owner")
                previous_frame = frame
                position = actor_snapshot.get_transform().location
                velocity = actor_snapshot.get_velocity()
                sample = {"step": step, "phase": phase, "frame": frame,
                          "simulation_seconds": snapshot.timestamp.elapsed_seconds,
                          "validity": True, "x_m": position.x, "y_m": position.y, "z_m": position.z,
                          "speed_mps": math.sqrt(velocity.x**2+velocity.y**2+velocity.z**2),
                          "throttle": command.throttle, "brake": command.brake}
                if abs(snapshot.timestamp.delta_seconds - 0.05) > 1e-5:
                    raise RuntimeError("Unexpected simulation timestep")
                result["samples"].append(sample)
            samples = result["samples"]
            start, end = samples[19], samples[59]
            distance = math.hypot(end["x_m"] - start["x_m"], end["y_m"] - start["y_m"])
            peak = max(s["speed_mps"] for s in samples if s["phase"] == "accelerate")
            final_speed = samples[-1]["speed_mps"]
            result["checks"] = {"consecutive_frames": True, "sample_count": len(samples),
                                "acceleration_displacement_m": distance,
                                "peak_acceleration_speed_mps": peak, "final_speed_mps": final_speed,
                                "movement_observed": distance > 0.2 and peak > 0.3,
                                "stop_observed": final_speed < 0.2}
            if not (result["checks"]["movement_observed"] and result["checks"]["stop_observed"]):
                raise RuntimeError("Motion/stop checks did not pass")
            result["status"] = "PASS"
        except (Exception, KeyboardInterrupt) as exc:
            result["error"] = f"{type(exc).__name__}: {exc}"
        finally:
            if vehicle is not None:
                try:
                    actor_id = vehicle.id
                    result["cleanup"]["destroy_return"] = vehicle.destroy()
                    # Destruction and streamed snapshots can become visible later.
                    # Bound the observation window and verify both snapshot and registry.
                    result["cleanup"]["actor_absent"] = False
                    result["cleanup"]["confirmation_frames"] = []
                    for _ in range(20):
                        frame = world.tick(10.0)
                        time.sleep(0.02)
                        snapshot = world.get_snapshot()
                        result["cleanup"]["confirmation_frames"].append(snapshot.frame)
                        if (snapshot.frame >= frame and snapshot.find(actor_id) is None
                                and actor_id not in {a.id for a in world.get_actors()}):
                            result["cleanup"]["actor_absent"] = True
                            break
                except Exception as exc:
                    result["cleanup"]["actor_error"] = str(exc)
            if original is not None:
                try:
                    world.apply_settings(original)
                    result["cleanup"]["settings_restored"] = str(world.get_settings()) == str(original)
                except Exception as exc:
                    result["cleanup"]["settings_error"] = str(exc)
            if vehicle is not None and not result["cleanup"].get("actor_absent"):
                result["status"] = "FAIL"
            if original is not None and not result["cleanup"].get("settings_restored"):
                result["status"] = "FAIL"
            result["finished_at"] = datetime.datetime.now().astimezone().isoformat()
        return result


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=2000)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        parser.error("Output already exists; choose a new evidence file")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    result = CarlaConnectionProbeAdapter().run(args.host, args.port)
    args.output.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: v for k, v in result.items() if k != "samples"}, ensure_ascii=False))
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
