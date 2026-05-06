import os

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import Command, LaunchConfiguration
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():

    use_sim_time = LaunchConfiguration("use_sim_time")

    # 获取默认模型路径
    pkg_share = get_package_share_directory("go2_description")
    default_model_path = os.path.join(pkg_share, "xacro", "robot.xacro")

    # 声明模型参数（支持运行时传入自定义 xacro 路径）
    model = DeclareLaunchArgument(name="model", default_value=default_model_path)

    robot_state_publisher_node = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        parameters=[
            {"robot_description": ParameterValue(
                Command(["xacro ", LaunchConfiguration("model")]),
                value_type=str
            )},
            {"use_tf_static": False},
            {"publish_frequency": 200.0},
            {"ignore_timestamp": True},
            {"use_sim_time": use_sim_time},
        ],
    )

    declare_use_sim_time = DeclareLaunchArgument(
        "use_sim_time", default_value="false", description="Use simulation (Gazebo) clock if true"
    )

    return LaunchDescription(
        [
            model,
            declare_use_sim_time,
            robot_state_publisher_node,
        ]
    )
