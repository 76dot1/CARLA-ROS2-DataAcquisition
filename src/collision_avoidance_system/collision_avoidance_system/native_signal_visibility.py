"""Resolve packaged CARLA signal meshes without touching other street furniture."""

import carla


def native_signal_part_ids(world, lights):
    """Return the registered head and pole mesh IDs for these traffic-light actors.

    CARLA's RegisterTrafficLight records each part under the full actor transform
    and names it <parent actor name>_<semantic tag>_<part index>. Separate street
    furniture at the same location must not be hidden with the signal.
    """
    def anchor(transform):
        p, r = transform.location, transform.rotation
        return (p.x, p.y, p.z, r.pitch, r.yaw, r.roll)

    def assembly(part, tag):
        parent, separator, index = part.name.rpartition(f'_{tag}_')
        return (anchor(part.transform), parent) if separator and index.isdigit() else None

    anchors = {anchor(light.get_transform()) for light in lights}
    if not anchors:
        return frozenset()
    ids = set()
    assemblies = set()
    for head in world.get_environment_objects(carla.CityObjectLabel.TrafficLight):
        key = assembly(head, 'TrafficLight')
        if key and key[0] in anchors:
            assemblies.add(key)
            ids.add(head.id)
    for pole in world.get_environment_objects(carla.CityObjectLabel.Poles):
        if assembly(pole, 'Poles') in assemblies:
            ids.add(pole.id)
    return frozenset(ids)
