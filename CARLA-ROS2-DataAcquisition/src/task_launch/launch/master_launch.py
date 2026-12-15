from launch import LaunchDescription
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch_ros.actions import Node
from launch.actions import DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription
from launch.substitutions import LaunchConfiguration, ThisLaunchFileDir
from ament_index_python.packages import get_package_share_directory
import os

def generate_launch_description():

    rob_pkg_launch_dir = os.path.join(get_package_share_directory('carla_ros_bridge'))
    wp_pkg_launch_dir = os.path.join(get_package_share_directory('carla_waypoint_publisher'))
    master_launch_dir =  os.path.join(get_package_share_directory('task_launch'), 'launch')
    
    # Get the HOME directory
    home_dir = os.environ["HOME"]

    # find the repo from this file itself (works with --symlink-install),
    # fall back to CARLA_PROJECT_ROOT if that fails
    detected_repo = os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.dirname(os.path.realpath(__file__)))))
    fallback_repo = os.path.join(
        os.environ.get("CARLA_PROJECT_ROOT",
                       os.path.join(home_dir, "carla_project")),
        "carla_ros2_ws/src/CARLA-ROS2-DataAcquisition")
    repo_root = detected_repo if os.path.exists(
        os.path.join(detected_repo, "car_definition_file.json")) else fallback_repo

    # CARLA_OBJECTS_FILE=car_definition_file_full.json spawns all 24 NPCs (needs >4GB VRAM)
    # kept as the *default*, still overridable per-run with:
    #   ros2 launch task_launch master_launch.py objects_definition_file:=/path/to/file.json
    default_objects_file_name = os.environ.get("CARLA_OBJECTS_FILE", "car_definition_file.json")
    default_vehicle_def_file_path = os.path.join(repo_root, default_objects_file_name)

    # town default also still overridable via CARLA_TOWN, or per-run with town:=TownXX
    default_town = os.environ.get("CARLA_TOWN", "Town01")

    declare_objects_file_arg = DeclareLaunchArgument(
        name='objects_definition_file',
        default_value=default_vehicle_def_file_path,
        description='Full path to the CARLA objects/vehicle definition JSON'
    )

    declare_town_arg = DeclareLaunchArgument(
        name='town',
        default_value=default_town,
        description='CARLA town to load (short name, bridge suffix-matches so no useless reload)'
    )

    # this bridge defaults to role 'ego_vehicle', our json uses 'hero'
    ego_vehicle_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
             os.path.join(rob_pkg_launch_dir,'carla_ros_bridge_with_example_ego_vehicle.launch.py')
        ),
        launch_arguments={
            'objects_definition_file': LaunchConfiguration('objects_definition_file'),
            'role_name': 'hero',
            'town': LaunchConfiguration('town'),
            'timeout': '120',
            'register_all_sensors': LaunchConfiguration('register_all_sensors'),
            'fixed_delta_seconds': os.environ.get('CARLA_FIXED_DELTA', '0.05'),
        }.items()
    )

    way_point_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
             os.path.join(wp_pkg_launch_dir,'carla_waypoint_publisher.launch.py')
        ),
        condition=IfCondition(LaunchConfiguration('use_bridge_route')),
        launch_arguments={
            'role_name': 'hero',
        }.items()
    )

    control_navig_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
             os.path.join(master_launch_dir,'multi_node_launch.py')
        )
    )

    actions = [
        declare_objects_file_arg,
        declare_town_arg,
        DeclareLaunchArgument(
            'register_all_sensors', default_value='false',
            description='Also bridge sensors spawned outside the ROS actor service'
        ),
        DeclareLaunchArgument(
            'use_bridge_route', default_value='true',
            description='Publish the bridge route. Disable when a driving tool supplies the path.'
        ),
        ego_vehicle_launch,
        way_point_launch,
        control_navig_launch
    ]

    # npc traffic, TRAFFIC_LIMIT=N cars (0 = all, off = disabled)
    traffic_limit = os.environ.get("TRAFFIC_LIMIT", "5")
    if traffic_limit != "off":
        actions.append(ExecuteProcess(
            cmd=['python3',
                 os.path.join(repo_root, 'scripts/traffic_autopilot.py'),
                 '--limit', traffic_limit],
            output='screen'))

    return LaunchDescription(actions)



