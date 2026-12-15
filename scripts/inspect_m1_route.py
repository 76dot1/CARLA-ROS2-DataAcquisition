"""Inspect an empty CARLA world and export plain route candidates, not driving."""
import json
import math
from pathlib import Path


def inspect_adapter():
    import carla
    client = carla.Client('127.0.0.1', 2000)
    client.set_timeout(30)
    world = client.get_world()
    if world.get_actors().filter('vehicle.*') or world.get_actors().filter('walker.*'):
        raise RuntimeError('Existing traffic; refusing map change')
    original_map = world.get_map().name
    original_weather = world.get_weather()
    original_view = world.get_spectator().get_transform()
    results = []
    try:
        if not original_map.endswith('Town02'):
            world = client.load_world('Town02')
        road_map = world.get_map()
        signals = []
        for actor in world.get_actors().filter('traffic.traffic_light*'):
            signals.extend(actor.get_stop_waypoints())
        for start in road_map.generate_waypoints(5):
            if start.is_junction or start.lane_type != carla.LaneType.Driving:
                continue
            points = [start]
            for _ in range(55):
                nxt = points[-1].next(2)
                if len(nxt) != 1 or nxt[0].is_junction:
                    break
                points.append(nxt[0])
            if len(points) < 46:
                continue
            points = points[:46]
            if any(p.transform.location.distance(s.transform.location) < 8 for p in points for s in signals):
                continue
            yaw_change = sum(abs((b.transform.rotation.yaw-a.transform.rotation.yaw+180)%360-180) for a,b in zip(points, points[1:]))
            max_step = max(abs((b.transform.rotation.yaw-a.transform.rotation.yaw+180)%360-180) for a,b in zip(points, points[1:]))
            if max_step > 5:
                continue
            data = [{'x_m': p.transform.location.x, 'y_m': -p.transform.location.y,
                     'z_m': p.transform.location.z, 'yaw_rad': -math.radians(p.transform.rotation.yaw),
                     'road_id': p.road_id, 'lane_id': p.lane_id, 'lane_width_m': p.lane_width,
                     's': p.s} for p in points]
            results.append({'heading_change_deg': yaw_change, 'points': data})
        results.sort(key=lambda x:x['heading_change_deg'], reverse=True)
        return {'map': road_map.name, 'original_map': original_map, 'candidate_count': len(results),
                'candidates': results[:5], 'source': 'CARLA_GROUND_TRUTH_MAP', 'step_m': 2}
    finally:
        # Keep the inspected map for the approved M1 work; do not reload mid-work.
        # Original map recorded in evidence; restore it at the end of the session.
        world.set_weather(original_weather)


if __name__ == '__main__':
    output = Path('results/m1-route-inspection-gentle.json')
    if output.exists():
        raise RuntimeError('Preserve existing inspection')
    result = inspect_adapter()
    output.write_text(json.dumps(result, indent=2), encoding='utf-8')
    print(json.dumps({'candidate_count': result['candidate_count'], 'heading_changes': [r['heading_change_deg'] for r in result['candidates']]}))
