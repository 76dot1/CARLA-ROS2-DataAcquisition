"""Geometry and rendering of the traffic infrastructure seen by RGB sensors."""
from math import sqrt

import carla


LENS_PITCH = .64
LENS_RADIUS = .20
HALF_HOUSING = 1.36


def lens_centers(line, head):
    right = line.get_right_vector()
    # Front surface of the housing, facing upstream.
    face = head - line.get_forward_vector() * .52
    return tuple(face + right * ((i - 1.5) * LENS_PITCH) for i in range(4))


def draw_signal(debug, line, mount, state, lifetime):
    pole, mast, head = mount
    right = line.get_right_vector()
    vertical = carla.Vector3D(z=1.)

    def rod(a, b, width, color):
        debug.draw_line(a, b, thickness=width, color=color, life_time=lifetime)

    if pole is not None:
        steel = carla.Color(1, 1, 1)
        rod(pole, mast, .08, steel)
        # Attach to the OUTSIDE edge of the shell. An arm ending in the
        # center appears as a bright horizontal stripe over two dark lenses.
        side = 1 if (mast - head).dot(right) > 0 else -1
        if abs((mast - head).dot(right)) > HALF_HOUSING:
            rod(mast, head + right * (side * HALF_HOUSING), .08, steel)
    rod(head - right * HALF_HOUSING, head + right * HALF_HOUSING, .80, carla.Color(0, 0, 0))
    # Debug solids use UE's linear HDR values. A unit channel is already
    # bright on the actual RGB sensor; display-space 0..255 values clip white.
    green = carla.Color(0, 1, 0)
    red = carla.Color(1, 0, 0)
    amber = carla.Color(4, 1, 0)
    # The metal rim makes the dark housing boundary visible against bridges
    # and other dark backgrounds in the actual camera image.
    front = head - line.get_forward_vector() * .51
    corners = [front + right * x + vertical * z for x, z in
               ((-1.73, -.44), (1.73, -.44), (1.73, .44), (-1.73, .44))]
    for first, second in zip(corners, corners[1:] + corners[:1]):
        rod(first, second, .13, carla.Color(1, 1, 1))
    centers = lens_centers(line, head)
    through, left, red_amber = state
    lamps = (through == carla.TrafficLightState.Red,
             through == carla.TrafficLightState.Yellow or red_amber,
             left, through == carla.TrafficLightState.Green)
    for i, color in enumerate((red, amber, green, green)):
        if not lamps[i]:
            continue
        center = centers[i]
        if i == 2:
            tip = center - right * .20
            rod(center + right * .20, tip, .095, color)
            for height in (-.13, .13):
                rod(tip, center + vertical * height, .095, color)
        else:
            # Draw in world units. CARLA draw_point uses a fixed pixel size,
            # causing distant lights to bleed across adjacent lenses.
            for j in range(-3, 4):
                height = j * .055
                half = sqrt(LENS_RADIUS ** 2 - height ** 2)
                row = center + vertical * height
                rod(row - right * half, row + right * half, .060, color)
