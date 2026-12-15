"""One static Town02 map/API cross-check. No vehicle or sensor creation."""
import argparse
import json
from pathlib import Path
import sys
import traceback

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'src'))
from autonomy.adapters.m2_map_adapter import static_map_crosscheck
from autonomy.adapters.m1_session_adapter import SessionObserver, validate_snapshot


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--host', required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    result = {'kind': 'M2-B STATIC MAP CHECK', 'status': 'FAIL', 'points': [], 'errors': []}
    try:
        observer = SessionObserver()
        result['before'] = observer.snapshot(args.host, prepare_town02=True)
        validate_snapshot(result['before'])
        route = json.loads((ROOT/'config/m1_route.json').read_text())['route']
        points = [(0., 0., 0.), (100., 0., 5.), (0., 100., 2.)]
        points += [(p['x_m'], -p['y_m'], p['z_m']) for p in (route[0], route[len(route)//2], route[-1])]
        checks,xodr=static_map_crosscheck(args.host,points)
        result.update(checks)
        (args.output/'Town02.xodr').write_text(xodr, encoding='utf-8')
        # Numeric coordinate roundtrip check, not a sensor performance threshold.
        result['numerical_roundtrip_tolerance_m'] = .001
        result['status'] = 'PASS' if max(p['roundtrip_error_m'] for p in result['points']) < .001 else 'PROFILE_MISMATCH'
    except (Exception, KeyboardInterrupt) as exc:
        result['errors'].append({'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()})
    (args.output/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print(json.dumps(result,allow_nan=False))
    return 0 if result['status']=='PASS' else 1


if __name__=='__main__':
    raise SystemExit(main())
