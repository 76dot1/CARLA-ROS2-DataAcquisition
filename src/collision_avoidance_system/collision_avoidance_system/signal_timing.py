"""Short phase timings for CARLA's sequential traffic-light groups."""


def configure_signal_timing(lights):
    scheduled = set()
    for light in lights:
        if light.id in scheduled:
            continue
        group = light.get_group_traffic_lights() or [light]
        # CARLA gives each controller its complete green/yellow/red slot in turn.
        # Actor count is an upper bound on the number of controllers in the group.
        slot = min(12.0, 40.0 / len(group))
        for signal in group:
            signal.set_green_time(0.75 * slot)
            signal.set_yellow_time(0.15 * slot)
            signal.set_red_time(0.10 * slot)
            scheduled.add(signal.id)
