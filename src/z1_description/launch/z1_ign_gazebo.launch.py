import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    ExecuteProcess,
    TimerAction,
    SetEnvironmentVariable,
)
from launch.substitutions import LaunchConfiguration, Command, FindExecutable, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    # Ensure Gazebo can find gz_ros2_control plugin.  This must be set before
    # the included gz_sim.launch.py evaluates its OpaqueFunction (which reads
    # os.environ).  A plain SetEnvironmentVariable action runs too late.
    plugin_lib = '/opt/ros/humble/lib'
    if 'GZ_SIM_SYSTEM_PLUGIN_PATH' in os.environ:
        os.environ['GZ_SIM_SYSTEM_PLUGIN_PATH'] = (
            plugin_lib + os.pathsep + os.environ['GZ_SIM_SYSTEM_PLUGIN_PATH']
        )
    else:
        os.environ['GZ_SIM_SYSTEM_PLUGIN_PATH'] = plugin_lib

    # ========== Paths ==========
    # 路径配置获取z1_description包的共享目录路径 (第20-28行)
    pkg_share = get_package_share_directory('z1_description')

    # ========== Launch Arguments ==========
    # 声明启动参数 use_gripper ，默认 true ，控制是否包含 Unitree 夹爪
    use_gripper_arg = DeclareLaunchArgument(
        'use_gripper',
        default_value='true',
        description='Whether to include UnitreeGripper'
    )

    default_world = os.path.join(pkg_share, 'worlds', 'z1_world.sdf')
    # 声明仿真世界参数,默认使用z1_world.sdf文件
    world_arg = DeclareLaunchArgument(
        'world',
        default_value=default_world,
        description='Path to Ignition Gazebo world SDF file'
    )

    # ========== URDF Generation ==========
    robot_description_content = Command([
        FindExecutable(name='xacro'), ' ',
        PathJoinSubstitution([
            FindPackageShare('z1_description'), 'xacro', 'robot.xacro'
        ]),
        ' UnitreeGripper:=', LaunchConfiguration('use_gripper'),
    ])

    robot_description = {'robot_description': ParameterValue(
        robot_description_content, value_type=str
    )}

    # ========== Environment Variables ==========
    # GZ_SIM_RESOURCE_PATH: let Gazebo find mesh models
    set_gz_sim_resource_path = SetEnvironmentVariable(
        name='GZ_SIM_RESOURCE_PATH',
        value=pkg_share,
    )

    # ========== robot_state_publisher ==========
    # 发布机器人 TF 变换（由 URDF 中各 joint 定义）
    # NOTE: gz_ros2_control plugin calls robot_state_publisher service
    # to get the URDF. gz_ros2_control uses namespace "/" by default
    # (not the robot name), so robot_state_publisher must be at the
    # global level.
    # use_sim_time is OMITTED because it blocks parameter service
    # callbacks before /clock arrives, preventing gz_ros2_control
    # from initializing.
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[robot_description],
        output='screen',
    )

    # ========== Ignition Gazebo ==========
    # Run Gazebo server and GUI separately. 'ign gazebo' exits early
    # when launched via ExecuteProcess (non-interactive detection),
    # which kills the server.  Using -s (server mode) keeps it alive.
    ign_gazebo_server = ExecuteProcess(
        cmd=['ign', 'gazebo', '-s', LaunchConfiguration('world'), '-r'],
        output='screen',
    )
    ign_gazebo_gui = ExecuteProcess(
        cmd=['ign', 'gazebo', '-g'],
        output='screen',
    )

    # ========== Publish robot_description on topic ==========
    # ros_gz_sim create -topic subscribes to robot_description topic to get
    # the URDF.  This node publishes it once then exits.
    pub_robot_desc_node = Node(
        package='z1_description',
        executable='pub_robot_desc.py',
        parameters=[robot_description],
        output='screen',
    )

    # ========== Spawn Robot into Gazebo ==========
    spawn_entity_node = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-topic', 'robot_description',
            '-name', 'z1_arm',
            '-x', '0',
            '-y', '0',
            '-z', '0',
        ],
        output='screen',
    )

    # ========== Spawn Controllers ==========
    # Reliable Python loader that polls for the controller_manager service,
    # then calls load_controller/switch_controller services directly.
    load_controllers_node = Node(
        package='z1_description',
        executable='load_controllers.py',
        name='load_controllers',
        output='screen',
    )

    # ========== Initial Pose (avoid collision at zero position) ==========
    initial_pose_cmd = ExecuteProcess(
        cmd=['ros2', 'action', 'send_goal',
             '/arm_controller/follow_joint_trajectory',
             'control_msgs/action/FollowJointTrajectory',
             '{trajectory: {joint_names: [joint1, joint2, joint3, joint4, joint5, joint6], '
             'points: [{positions: [0.0, 0.5, -0.5, 0.0, 0.0, 0.0], '
             'time_from_start: {sec: 3, nanosec: 0}}]}}'],
        output='screen',
    )

    # ========== GZ Bridge ==========
    gz_bridge_node = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        arguments=['/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock'],
        output='screen',
    )

    # Camera bridge: wrist-mounted RGB camera on link06
    camera_bridge = Node(
        package='ros_gz_image',
        executable='image_bridge',
        arguments=['/rgb_camera'],
        output='screen',
    )

    return LaunchDescription([
        # Arguments
        use_gripper_arg,
        world_arg,

        # Environment
        set_gz_sim_resource_path,

        # GZ bridge for /clock and camera
        gz_bridge_node,
        camera_bridge,

        # Gazebo server + GUI + robot_state_publisher start first
        ign_gazebo_server,
        ign_gazebo_gui,
        robot_state_publisher_node,

        # Spawn robot after Gazebo is ready
        TimerAction(
            period=5.0,
            actions=[pub_robot_desc_node, spawn_entity_node],
        ),

        # Load controllers ~12s after entity spawn (gz_ros2_control needs time).
        # The Python script polls for the controller_manager service indefinitely.
        TimerAction(
            period=17.0,
            actions=[load_controllers_node],
        ),

        # Move to initial safe pose after controllers are loaded
        TimerAction(
            period=35.0,
            actions=[initial_pose_cmd],
        ),
    ])