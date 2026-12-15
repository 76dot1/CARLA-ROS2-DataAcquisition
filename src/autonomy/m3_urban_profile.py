"""Explicit urban-only intrinsics/extrinsics; no change to front_specs defaults."""
import json
import math
from pathlib import Path
from .m3_raw import RgbSpec, RadarSpec, SensorMount
from .m3_radar_camera import radar_to_camera, project_camera
from .m3_signal_shadow import sensor_roi


class UrbanProfile:
    def __init__(self, data):
        self.data=data
        self.camera=RgbSpec(**data['camera']);self.radar=RadarSpec(**data['radar'])
        rotation=tuple(data['mount_rotation_deg'])
        self.camera_mount=SensorMount(tuple(data['camera_mount_m']),rotation)
        self.radar_mount=SensorMount(tuple(data['radar_mount_m']),rotation)
        if rotation!=(0.,0.,0.):raise ValueError('Only fixed zero rotation candidate supported')
        if data['fixed_delta_s']!=.05:raise ValueError('Existing 20Hz step required')
        if self.radar.points_per_second*.05>data['history_max_detections']:
            raise ValueError('Radar exceeds current bounded history')
        if data['minimum_support']!=6:raise ValueError('Do not relax support')
        values=list(data['body_prior'].values())+list(data['doppler'].values())
        if any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in values):
            raise ValueError('Finite positive design bounds required')
        if not 0<data['doppler']['minimum_abs_los_tangent']<=1:
            raise ValueError('Invalid Doppler conditioning')

    @classmethod
    def load(cls,path):return cls(json.loads(Path(path).read_text(encoding='utf-8')))

    def project_radar(self,local_point):
        return project_camera(radar_to_camera(local_point,self.radar_mount,self.camera_mount),self.camera)

    def signal_roi(self,world_points,ego,frame,time):
        # Current signal helper supports this fixed camera mount. No fake lamp data.
        if self.camera_mount.translation_m!=(1.5,0.,2.):raise ValueError('Signal mount mismatch')
        return sensor_roi(world_points,ego,self.camera,frame,time)

    def attributes(self):
        return dict(rgb=dict(image_size_x=str(self.camera.width),image_size_y=str(self.camera.height),
            fov=str(self.camera.horizontal_fov_deg),lens_k='0',lens_kcube='0',sensor_tick='0'),
            radar=dict(horizontal_fov=str(self.radar.horizontal_fov_deg),
                vertical_fov=str(self.radar.vertical_fov_deg),range=str(self.radar.range_m),
                points_per_second=str(self.radar.points_per_second),sensor_tick='0'))

    def configure_blueprints(self,rgb,radar):
        """No spawn/listen: explicit future adapter seam, tested with strict doubles."""
        for blueprint,values in ((rgb,self.attributes()['rgb']),(radar,self.attributes()['radar'])):
            for key,value in values.items():blueprint.set_attribute(key,value)

    @property
    def focal_px(self):return self.camera.width/(2*math.tan(math.radians(self.camera.horizontal_fov_deg)/2))
