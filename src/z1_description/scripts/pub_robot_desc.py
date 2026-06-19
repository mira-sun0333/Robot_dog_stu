#!/usr/bin/env python3
"""Publish robot_description once, then exit. Used with -topic spawn approach."""
import sys
import rclpy
from rclpy.node import Node
from std_msgs.msg import String


class URDFPublisher(Node):
    def __init__(self):
        super().__init__('pub_robot_desc')
        self.declare_parameter('robot_description', '')
        urdf = self.get_parameter('robot_description').get_parameter_value().string_value
        # Must use TRANSIENT_LOCAL durability: ros_gz_sim create expects it
        from rclpy.qos import QoSProfile, DurabilityPolicy, ReliabilityPolicy
        qos = QoSProfile(
            depth=1,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
            reliability=ReliabilityPolicy.RELIABLE,
        )
        self.pub = self.create_publisher(String, 'robot_description', qos_profile=qos)
        self.timer = self.create_timer(0.2, lambda: self._pub_and_exit(urdf))

    def _pub_and_exit(self, urdf):
        msg = String()
        msg.data = urdf
        self.pub.publish(msg)
        self.get_logger().info('Published robot_description, exiting.')
        self.destroy_node()
        rclpy.shutdown()


def main():
    rclpy.init(args=sys.argv)
    node = URDFPublisher()
    rclpy.spin(node)


if __name__ == '__main__':
    main()
