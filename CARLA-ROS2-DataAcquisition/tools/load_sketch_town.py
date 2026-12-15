"""Load the project OpenDRIVE map on a dedicated local CARLA server."""
import argparse
from pathlib import Path

import carla


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reset", action="store_true", required=True,
                        help="Replace the current world and remove its actors on localhost:2000")
    parser.parse_args()
    path = Path(__file__).resolve().parents[1] / "maps" / "sketch_town_wide.xodr"
    client = carla.Client("localhost", 2000)
    client.set_timeout(120.0)
    params = carla.OpendriveGenerationParameters(
        vertex_distance=1.0, wall_height=0.0, additional_width=0.0, smooth_junctions=True
    )
    world = client.generate_opendrive_world(path.read_text(encoding="utf-8"), params)
    print(f"Loaded {path.name} on {world.get_map().name}")


if __name__ == "__main__":
    main()
