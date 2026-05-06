import os

from ament_index_python.packages import get_package_share_directory

from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, RegisterEventHandler, TimerAction
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():

    this_pkg = get_package_share_directory("demo_gazebo_sim")
    go2_desc_pkg = get_package_share_directory("go2_description")
    go2_config_pkg = get_package_share_directory("go2_config")
    pkg_ros_gz_sim = get_package_share_directory("ros_gz_sim")
    world_file = os.path.join(this_pkg, "world", "house.sdf")

    world_name = "empty"
    model_name = "go2"

    # ====== CHAMP 配置路径 ======
    default_model_path = os.path.join(go2_desc_pkg, "xacro", "robot.xacro")
    joints_config = os.path.join(go2_config_pkg, "config", "joints", "joints.yaml")
    links_config = os.path.join(go2_config_pkg, "config", "links", "links.yaml")
    gait_config = os.path.join(go2_config_pkg, "config", "gait", "gait.yaml")

    # ====== 1. Ignition Gazebo 仿真世界 ======
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_gz_sim, "launch", "gz_sim.launch.py")),
        launch_arguments={
            "gz_args": "-r " + world_file
        }.items(),
    )

    # ====== 2. 机器人描述 (robot_state_publisher) ======
    go2_desc = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(go2_desc_pkg, "launch", "description.launch.py")
        ),
        launch_arguments={
            "use_sim_time": "true",
        }.items(),
    )

    # ====== 3. 在 Gazebo 中生成机器人 ======
    spawn = Node(
        package="ros_gz_sim",
        executable="create",
        arguments=[
            "-name", model_name,
            "-x", "0",
            "-y", "0",
            "-z", "0.5",
            "-topic", "/robot_description",
        ],
        output="screen",
    )

    # ====== 4. ros_gz_bridge: 桥接 Gazebo 数据到 ROS 2 ======
    bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        arguments=[
            f"/model/{model_name}/odometry@nav_msgs/msg/Odometry@ignition.msgs.Odometry",
            f"/world/{world_name}/model/{model_name}/link/imu_link/sensor/imu_sensor/imu@sensor_msgs/msg/Imu@ignition.msgs.IMU",
            f"/world/{world_name}/clock@rosgraph_msgs/msg/Clock@ignition.msgs.Clock",
        ],
        remappings=[
            (f"/model/{model_name}/odometry", "/odom/ground_truth"),
            (f"/world/{world_name}/model/{model_name}/link/imu_link/sensor/imu_sensor/imu", "/imu/data"),
            (f"/world/{world_name}/clock", "/clock"),
        ],
        output="screen",
    )

    # ====== 5. CHAMP 步态控制器 ======
    quadruped_controller = Node(
        package="champ_base",
        executable="quadruped_controller_node",
        output="screen",
        parameters=[
            {"use_sim_time": True},
            {"gazebo": True},
            {"publish_joint_states": True},
            {"publish_joint_control": True},
            {"publish_foot_contacts": False},
            {"joint_controller_topic": "joint_group_effort_controller/joint_trajectory"},
            {"urdf": ParameterValue(
                Command(["xacro ", default_model_path]),
                value_type=str
            )},
            joints_config,
            links_config,
            gait_config,
        ],
        remappings=[("/cmd_vel/smooth", "/cmd_vel")],
    )

    # ====== 6. CHAMP 状态估计 ======
    state_estimator = Node(
        package="champ_base",
        executable="state_estimation_node",
        output="screen",
        parameters=[
            {"use_sim_time": True},
            {"orientation_from_imu": False},
            {"use_foot_contacts": False},
            {"urdf": ParameterValue(
                Command(["xacro ", default_model_path]),
                value_type=str
            )},
            joints_config,
            links_config,
            gait_config,
        ],
    )

    # ====== 7. 加载 ROS 2 控制器 ======
    # 先加载 joint_state_broadcaster，再加载 joint_trajectory_controller
    joint_state_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "joint_states_controller",
            "--controller-manager", "/controller_manager",
        ],
        parameters=[{"use_sim_time": True}],
        output="screen",
    )

    trajectory_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "joint_group_effort_controller",
            "--controller-manager", "/controller_manager",
        ],
        parameters=[{"use_sim_time": True}],
        output="screen",
    )

    # 等机器人 spawn 后延迟 5 秒，确保 controller_manager 就绪
    delay_spawners = RegisterEventHandler(
        OnProcessExit(
            target_action=spawn,
            on_exit=[
                TimerAction(
                    period=5.0,
                    actions=[joint_state_spawner],
                ),
                TimerAction(
                    period=6.0,
                    actions=[trajectory_spawner],
                ),
            ],
        )
    )

    # ====== 8. 键盘遥控 (在新终端手动运行) ======
    # ros2 run teleop_twist_keyboard teleop_twist_keyboard

    return LaunchDescription([
        gz_sim,
        go2_desc,
        spawn,
        bridge,
        quadruped_controller,
        state_estimator,
        delay_spawners,
    ])
