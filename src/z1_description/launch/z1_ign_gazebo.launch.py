import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    ExecuteProcess,
    TimerAction,
    SetEnvironmentVariable,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, Command, FindExecutable, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    # ========== Paths ==========
    pkg_share = get_package_share_directory('z1_description')

    # ========== Launch Arguments ==========
    use_gripper_arg = DeclareLaunchArgument(
        'use_gripper',
        default_value='true',
        description='Whether to include UnitreeGripper'
    )

    default_world = os.path.join(pkg_share, 'worlds', 'z1_world.sdf')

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

    robot_description = {'robot_description': robot_description_content}

    # ========== Environment Variables ==========
    set_gz_sim_resource_path = SetEnvironmentVariable(
        name='GZ_SIM_RESOURCE_PATH',
        value=pkg_share,
    )

    # ========== robot_state_publisher ==========
    robot_state_publisher_node = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        parameters=[robot_description, {'use_sim_time': True}],
        output='screen',
    )

    # ========== Ignition Gazebo ==========
    ign_gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([
                FindPackageShare('ros_gz_sim'), 'launch', 'gz_sim.launch.py'
            ])
        ]),
        launch_arguments={
            'gz_args': [LaunchConfiguration('world'), ' -r'],
        }.items(),
    )

    # ========== Spawn Robot into Gazebo (delayed) ==========
    spawn_entity_node = Node(
        package='ros_gz_sim',
        executable='create',
        arguments=[
            '-topic', 'robot_description',
            '-name', 'z1_arm',
            '-x', '0',
            '-y', '0',
            '-z', '0.5',
        ],
        output='screen',
    )

    # ========== Spawn Controllers (delayed) ==========
    spawn_joint_state_broadcaster = ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller',
             '--set-state', 'active', 'joint_state_broadcaster'],
        output='screen',
    )

    spawn_arm_controller = ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller',
             '--set-state', 'active', 'arm_controller'],
        output='screen',
    )

    spawn_gripper_controller = ExecuteProcess(
        cmd=['ros2', 'control', 'load_controller',
             '--set-state', 'active', 'gripper_controller'],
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

    return LaunchDescription([
        # Arguments
        use_gripper_arg,
        world_arg,

        # Environment
        set_gz_sim_resource_path,

        # GZ bridge for /clock
        gz_bridge_node,

        # Gazebo + robot_state_publisher start first
        ign_gazebo_launch,
        robot_state_publisher_node,

        # Spawn robot after Gazebo is ready
        TimerAction(
            period=5.0,
            actions=[spawn_entity_node],
        ),

        # Load controllers after entity is spawned and gz_ros2_control is ready
        TimerAction(
            period=8.0,
            actions=[spawn_joint_state_broadcaster],
        ),
        TimerAction(
            period=9.0,
            actions=[spawn_arm_controller],
        ),
        TimerAction(
            period=9.5,
            actions=[spawn_gripper_controller],
        ),
        # Move to initial pose after controllers are ready
        TimerAction(
            period=11.0,
            actions=[initial_pose_cmd],
        ),
    ])