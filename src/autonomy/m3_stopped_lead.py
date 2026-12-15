"""D2 fixed scenario schedule only. Never an ego Behavior or estimator input."""
CRUISE_MPS = 15/3.6
DECEL_START_S = 7.
DECEL_MPS2 = 1.
STOP_S = DECEL_START_S + CRUISE_MPS/DECEL_MPS2
WINDOW_S = 18.


def lead_request(elapsed_s):
    return max(0., CRUISE_MPS-DECEL_MPS2*max(0.,elapsed_s-DECEL_START_S))


def lead_travel_m():
    return CRUISE_MPS*DECEL_START_S+CRUISE_MPS**2/(2*DECEL_MPS2)
