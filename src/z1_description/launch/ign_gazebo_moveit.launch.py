"""
Launch file: Ignition Gazebo + MoveIt integration
Starts Gazebo simulation, loads controllers, then launches MoveIt move_group + RViz
"""
import os
import subprocess
import tempfile
from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    OpaqueFunction,
    TimerAction,
)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare
from ament_index_python.packages import get_package_share_directory
from moveit_configs_utils import MoveItConfigsBuilder


# ---------------------------------------------------------------------------
# Helper: generate SRDF content based on whether gripper is enabled
# ---------------------------------------------------------------------------
def _make_srdf_content(has_gripper):
    """Return SRDF XML string, optionally including z1_hand group."""
    hand = ""
    if has_gripper:
        hand = """\
    <group name="z1_hand">
        <link name="gripperStator"/>
        <link name="gripperMover"/>
    </group>
    <group_state name="open" group="z1_hand">
        <joint name="jointGripper" value="-1.5707"/>
    </group_state>
    <group_state name="close" group="z1_hand">
        <joint name="jointGripper" value="0"/>
    </group_state>
    <end_effector name="hand" parent_link="link06" group="z1_hand"/>
    <disable_collisions link1="gripperMover" link2="gripperStator" reason="Adjacent"/>
    <disable_collisions link1="gripperStator" link2="link06" reason="Adjacent"/>
"""
    return f"""<?xml version="1.0" encoding="UTF-8"?>
<robot name="z1_description">
    <group name="z1_arm">
        <joint name="virtual_joint"/>
        <joint name="base_static_joint"/>
        <joint name="joint1"/>
        <joint name="joint2"/>
        <joint name="joint3"/>
        <joint name="joint4"/>
        <joint name="joint5"/>
        <joint name="joint6"/>
    </group>
{hand}
    <group_state name="home" group="z1_arm">
        <joint name="joint1" value="0"/>
        <joint name="joint2" value="0.5"/>
        <joint name="joint3" value="-0.5"/>
        <joint name="joint4" value="0"/>
        <joint name="joint5" value="0"/>
        <joint name="joint6" value="0"/>
    </group_state>
    <virtual_joint name="virtual_joint" type="fixed" parent_frame="world" child_link="link00"/>
    <disable_collisions link1="link00" link2="link01" reason="Adjacent"/>
    <disable_collisions link1="link00" link2="link02" reason="Never"/>
    <disable_collisions link1="link01" link2="link02" reason="Adjacent"/>
    <disable_collisions link1="link02" link2="link03" reason="Adjacent"/>
    <disable_collisions link1="link03" link2="link04" reason="Adjacent"/>
    <disable_collisions link1="link04" link2="link05" reason="Adjacent"/>
    <disable_collisions link1="link05" link2="link06" reason="Adjacent"/>
</robot>
"""


# ---------------------------------------------------------------------------
# Helper: generate moveit_controllers.yaml content
# ---------------------------------------------------------------------------
def _make_controllers_yaml(has_gripper):
    """Return controllers YAML string, optionally including gripper_controller."""
    gripper_name = ""
    gripper_section = ""
    if has_gripper:
        gripper_name = "\n    - z1_arm/gripper_controller"
        gripper_section = """
  z1_arm/gripper_controller:
    type: FollowJointTrajectory
    joints:
      - jointGripper
    action_ns: follow_joint_trajectory
    default: true"""

    return f"""moveit_controller_manager: moveit_simple_controller_manager/MoveItSimpleControllerManager

moveit_simple_controller_manager:
  controller_names:
    - z1_arm/arm_controller{gripper_name}

  z1_arm/arm_controller:
    type: FollowJointTrajectory
    joints:
      - joint1
      - joint2
      - joint3
      - joint4
      - joint5
      - joint6
    action_ns: follow_joint_trajectory
    default: true{gripper_section}
"""


# ---------------------------------------------------------------------------
# OpaqueFunction: evaluated at runtime so we can read use_gripper
# ---------------------------------------------------------------------------
def _launch_moveit_and_rviz(context, *args, **kwargs):
    """Build MoveIt configs and return move_group + RViz nodes with delays."""
    use_gripper = context.launch_configurations['use_gripper'].lower() == 'true'
    moveit_config_share = get_package_share_directory('moveit_config')

    # Write temporary gripper-aware SRDF and controllers YAML
    srdf_tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.srdf', delete=False)
    srdf_tmp.write(_make_srdf_content(use_gripper))
    srdf_tmp.close()

    yaml_tmp = tempfile.NamedTemporaryFile(mode='w', suffix='.yaml', delete=False)
    yaml_tmp.write(_make_controllers_yaml(use_gripper))
    yaml_tmp.close()

    # Build MoveIt configuration
    moveit_config = (
        MoveItConfigsBuilder("z1_description", package_name="moveit_config")
        .robot_description(
            file_path=os.path.join(moveit_config_share, 'config', 'z1_description.urdf.xacro'),
            mappings={
                'use_fake_controller': 'false',
                'UnitreeGripper': str(use_gripper).lower(),
            },
        )
        .robot_description_semantic(file_path=srdf_tmp.name)
        .robot_description_kinematics(
            file_path=os.path.join(moveit_config_share, 'config', 'kinematics.yaml')
        )
        .trajectory_execution(file_path=yaml_tmp.name)
        .planning_pipelines(pipelines=['ompl'])
        .to_moveit_configs()
    )

    # Run xacro manually so we can wrap result with ParameterValue.
    # ROS 2 Humble launch_ros forces yaml.safe_load() on raw strings;
    # ParameterValue(value_type=str) bypasses that.
    xacro_file = os.path.join(moveit_config_share, 'config', 'z1_description.urdf.xacro')
    xacro_result = subprocess.run(
        ['xacro', xacro_file,
         'use_fake_controller:=false',
         'UnitreeGripper:=' + str(use_gripper).lower()],
        capture_output=True, text=True, check=True,
    )

    moveit_params = moveit_config.to_dict()
    del moveit_params['robot_description']
    moveit_params['use_sim_time'] = True
    moveit_params['robot_description'] = ParameterValue(xacro_result.stdout, value_type=str)

    rviz_config = os.path.join(moveit_config_share, 'config', 'moveit.rviz')

    move_group_node = Node(
        package='moveit_ros_move_group',
        executable='move_group',
        output='screen',
        parameters=[moveit_params],
    )

    rviz_node = Node(
        package='rviz2',
        executable='rviz2',
        name='rviz2',
        output='screen',
        arguments=['-d', rviz_config],
        parameters=[moveit_params],
    )

    # Start move_group 30s after Gazebo launch (enough time for controller loading).
    # RViz starts 4s after move_group.
    # Scene publisher publishes table + blocks as collision objects so they appear in RViz.
    scene_publisher_node = Node(
        package='z1_description',
        executable='publish_scene.py',
        name='publish_scene',
        output='screen',
    )

    return [
        TimerAction(period=30.0, actions=[move_group_node]),
        TimerAction(period=34.0, actions=[rviz_node]),
        TimerAction(period=38.0, actions=[scene_publisher_node]),
    ]


# ---------------------------------------------------------------------------
# generate_launch_description
# ---------------------------------------------------------------------------
def generate_launch_description():

    use_gripper_arg = DeclareLaunchArgument(
        'use_gripper',
        default_value='true',
        description='Whether to include UnitreeGripper'
    )

    # Phase 1: Gazebo + robot + controllers (from z1_ign_gazebo.launch.py)
    gazebo_launch = IncludeLaunchDescription(
        PythonLaunchDescriptionSource([
            PathJoinSubstitution([
                FindPackageShare('z1_description'), 'launch', 'z1_ign_gazebo.launch.py',
            ])
        ]),
        launch_arguments={
            'use_gripper': LaunchConfiguration('use_gripper'),
        }.items(),
    )

    return LaunchDescription([
        use_gripper_arg,
        gazebo_launch,
        OpaqueFunction(function=_launch_moveit_and_rviz),
    ])
