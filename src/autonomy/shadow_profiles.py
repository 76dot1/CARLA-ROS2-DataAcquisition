"""Predeclared synthetic noise experiments, NOT models of real GNSS/IMU accuracy."""
import math
from .sensor_coordinates import EARTH_RADIUS_M, SCALE


PROFILES = {
    'N0': dict(label='deterministic / no-noise integration condition',angular_std_deg=0.,altitude_std_m=0.,accel_std_mps2=0.,gyro_std_radps=0.),
    'N1': dict(label='low synthetic noise',angular_std_deg=2e-8,altitude_std_m=.02,accel_std_mps2=.01,gyro_std_radps=.001),
    'N2': dict(label='stress synthetic noise',angular_std_deg=2e-7,altitude_std_m=.2,accel_std_mps2=.1,gyro_std_radps=.01),
}


def attributes(profile,kind,seed):
    if profile not in PROFILES or kind not in ('gnss','imu') or type(seed) is not int or not 0<=seed<2**31:
        raise ValueError('Explicit supported profile/kind/nonnegative seed required')
    p=PROFILES[profile]
    result={'sensor_tick':'0.0','noise_seed':str(seed)}
    if kind=='gnss':
        for axis in ('lat','lon','alt'):
            result['noise_'+axis+'_bias']='0.0'
            result['noise_'+axis+'_stddev']=str(p['altitude_std_m'] if axis=='alt' else p['angular_std_deg'])
    else:
        for axis in 'xyz':
            result['noise_accel_stddev_'+axis]=str(p['accel_std_mps2'])
            result['noise_gyro_stddev_'+axis]=str(p['gyro_std_radps'])
            result['noise_gyro_bias_'+axis]='0.0'
    return result


def specification(profile,seed):
    p=PROFILES[profile]
    return dict(profile=profile,seed=seed,**p,
        local_axis_std_approx_m=EARTH_RADIUS_M*SCALE*math.radians(p['angular_std_deg']),
        local_conversion_scope='near Town02 lat0=0, lon0=0; per-axis first-order conversion',
        units=dict(noise_lat_stddev='degree',noise_lon_stddev='degree',noise_alt_stddev='m',
                   noise_lat_bias='degree',noise_lon_bias='degree',noise_alt_bias='m',
                   noise_accel_stddev_xyz='m/s^2',noise_gyro_stddev_xyz='rad/s',noise_gyro_bias_xyz='rad/s',sensor_tick='simulation seconds'),
        raw={k:attributes(profile,k,seed) for k in ('gnss','imu')},
        compass_noise='NOT AFFECTED by accel/gyro noise in CARLA0.9.16 ComputeCompass; heading-noise robustness NOT_TESTED')
