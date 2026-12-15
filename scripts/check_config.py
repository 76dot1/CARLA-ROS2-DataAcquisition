"""기본은 실행 준비 검사(미설정이면 종료 2); --draft는 구조만 검사."""

import argparse
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from autonomy.config import load_json, validate_project, validate_scenario


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--draft", action="store_true")
    args = parser.parse_args()
    errors = []
    paths = [(ROOT / "config/project.json", validate_project)]
    paths += [(ROOT / f"config/scenarios/{name}.json", validate_scenario)
              for name in ("normal", "red_light", "lead_vehicle")]
    for path, validator in paths:
        try:
            errors.extend(f"{path.name}: {e}" for e in validator(load_json(path), runtime=not args.draft))
        except (OSError, ValueError) as exc:
            errors.append(f"{path.name}: {exc}")
    if errors:
        print("CONFIG NOT READY\n" + "\n".join(errors))
        return 2
    print("DRAFT VALID (not runnable)" if args.draft else "CONFIG FIELDS READY (CARLA integration unverified)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
