import carla


def adjacent_driving(lane, direction):
    neighbor = lane.get_left_lane() if direction == 'left' else lane.get_right_lane()
    return neighbor and neighbor.lane_type == carla.LaneType.Driving and neighbor.lane_id * lane.lane_id > 0


def valid_entry(lane, angle):
    if angle < -45:
        return not adjacent_driving(lane, 'left')
    if angle > 45:
        return not adjacent_driving(lane, 'right')
    return True
