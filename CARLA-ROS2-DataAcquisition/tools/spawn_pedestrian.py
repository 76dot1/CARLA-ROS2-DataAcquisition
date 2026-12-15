import sys, time, carla

TRIGGER = float(sys.argv[1]) if len(sys.argv) > 1 else 40.0  # ego가 이 거리(m) 안에 오면 건너기 시작
AHEAD = float(sys.argv[2]) if len(sys.argv) > 2 else 60.0    # ego 앞 몇 m에 세울지

client = carla.Client('localhost', 2000)
client.set_timeout(10.0)
world = client.get_world()
world.wait_for_tick()
cmap = world.get_map()

ego = None
for v in world.get_actors().filter('vehicle.*'):
    role = v.attributes.get('role_name', '')
    if 'ego' in role or role == 'hero':
        ego = v
        break
if ego is None:
    for s_ in world.get_actors().filter('sensor.*'):
        if s_.parent and s_.parent.type_id.startswith('vehicle'):
            ego = s_.parent
            break
if ego is None:
    print('ego 차량을 못 찾음. role_name 목록:',
          [v.attributes.get('role_name') for v in world.get_actors().filter('vehicle.*')])
    sys.exit(1)

nxt = cmap.get_waypoint(ego.get_location()).next(AHEAD)
if not nxt:
    print('앞쪽 도로를 못 찾음'); sys.exit(1)
tf = nxt[0].transform
right = tf.get_right_vector()
offset = nxt[0].lane_width * 0.5 + 2.0

bp = world.get_blueprint_library().filter('walker.pedestrian.*')[0]
if bp.has_attribute('is_invincible'):
    bp.set_attribute('is_invincible', 'false')

walker = None
for extra in [0.0, 0.5, 1.0, 1.5]:
    loc = tf.location + right * (offset + extra)
    loc.z += 1.0
    walker = world.try_spawn_actor(bp, carla.Transform(loc, tf.rotation))
    if walker:
        break
if walker is None:
    print('보행자 스폰 실패. 두 번째 숫자(AHEAD)를 바꿔서 다시 시도'); sys.exit(1)
print(f'보행자 스폰: ego 앞 {AHEAD:.0f}m, ego가 {TRIGGER:.0f}m 안에 오면 건너기 시작')

direction = carla.Vector3D(-right.x, -right.y, 0.0)
walking = False
try:
    while True:
        d = ego.get_location().distance(walker.get_location())
        if not walking and d < TRIGGER:
            walking = True
            print('\n건너기 시작')
        if walking:
            walker.apply_control(carla.WalkerControl(direction=direction, speed=1.4))
        print(f'\r거리 {d:5.1f}m  ego 속도 {ego.get_velocity().length()*3.6:4.1f}km/h', end='')
        time.sleep(0.05)
except KeyboardInterrupt:
    pass
finally:
    walker.destroy()
    print('\n보행자 삭제')
