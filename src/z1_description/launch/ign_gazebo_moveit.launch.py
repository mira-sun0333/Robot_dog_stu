"""
Launch file: Ignition Gazebo + MoveIt integration
Starts Gazebo simulation, loads controllers, then launches MoveIt move_group + RViz
"""
import os
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    TimerAction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory
from moveit_configs_utils import MoveItConfigsBuilder


def generate_launch_description():

    # ========== Paths ==========
    moveit_config_share = get_package_share_directory('moveit_config')

    # ========== Launch Arguments ==========
    use_gripper_arg = DeclareLaunchArgument(
        'use_gripper',
        default_value='true',
        description='Whether to include UnitreeGripper'
    )

    # ========== Phase 1: Start Gazebo + robot + controllers ==========
    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([
                FindPackageShare('z1_description'), 'launch', 'z1_ign_gazebo.launch.py'
            ])
        ]),
        launch_arguments={
            'use_gripper': LaunchConfiguration('use_gripper'),
        }.items(),
    )

    # ========== Phase 2: MoveIt config (no fake hardware) ==========
    moveit_config = (
        MoveItConfigsBuilder("z1_description", package_name="moveit_config")
        .robot_description(
            file_path=os.path.join(
                moveit_config_share, 'config', 'z1_description.urdf.xacro'
            ),
            mappings={'use_fake_controller': 'false'},
        )
        .robot_description_semantic(
            file_path=os.path.join(
                moveit_config_share, 'config', 'z1_description.srdf'
            )
        )
        .robot_description_kinematics(
            file_path=os.path.join(
                moveit_config_share, 'config', 'kinematics.yaml'
            )
        )
        .trajectory_execution(
            file_path=os.path.join(
                moveit_config_share, 'config', 'moveit_controllers.yaml'
            )
        )
        .planning_pipelines(pipelines=['ompl'])
        .to_moveit_configs()
    )

    # ========== Phase 3: move_group node (delayed for Gazebo readiness) ==========
    move_group_params = moveit_config.to_dict()
    move_group_params['use_sim_time'] = True

    move_group_node = Node(
        package='moveit_ros_move_group',
        executable='move_group',
        output='screen',
        parameters=[move_group_params],
    )

    # ========== Phase 4: RViz (delayed) ==========
    rviz_config = os.path.join(moveit_config_share, 'config', 'moveit.rviz')

    rviz_params = moveit_config.to_dict()
    rviz_params['use_sim_time'] = True

    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', rviz_config],
        parameters=[rviz_params],
    )

    return LaunchDescription([
        use_gripper_arg,

        # Phase 1: Gazebo starts immediately
        gazebo_launch,

        # Phase 2: move_group starts after Gazebo + controllers are ready (~15s)
        TimerAction(period=15.0, actions=[move_group_node]),

        # Phase 3: RViz starts after move_group (~17s)
        TimerAction(period=17.0, actions=[rviz_node]),
    ])
