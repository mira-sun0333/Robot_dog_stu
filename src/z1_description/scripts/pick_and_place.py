#!/usr/bin/env python3
"""
Z1 Pick-and-Place Demo
======================
Drives the Z1 arm and gripper via FollowJointTrajectory actions to perform a
pick-and-place task:

  1. Move to home
  2. Move to pre-grasp above the table
  3. Open gripper
  4. Descend to grasp
  5. Close gripper
  6. Lift object
  7. Move to place location
  8. Open gripper to release

Requirements:
  - ign_gazebo_moveit.launch.py must be running
  - arm_controller and gripper_controller must be active

Usage:
  source install/setup.zsh
  ros2 run z1_description pick_and_place.py
"""

import sys
import time

import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.action import ActionClient

from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

# ---------------------------------------------------------------------------
# Named joint positions (pre-tuned for the Z1 + work_table setup)
# ---------------------------------------------------------------------------
# Table: x=0.45, z=0.72, blocks at z=0.745
JOINT_NAMES = ['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6']

HOME      = [0.0,  0.5, -0.5,  0.0,  0.5,  0.0]
PRE_GRASP = [0.0,  0.8, -1.2,  0.0,  0.5,  0.0]
GRASP     = [0.0,  1.0, -1.5,  0.0,  0.5,  0.0]
LIFT      = [0.0,  0.6, -1.0,  0.0,  0.5,  0.0]
PLACE     = [0.8,  0.5, -0.8,  0.0,  0.5,  0.0]

GRIPPER_OPEN  = -1.57
GRIPPER_CLOSE = 0.0


def build_trajectory(joint_names, positions, duration_sec):
    """Build a JointTrajectory with a single waypoint."""
    jt = JointTrajectory()
    jt.joint_names = list(joint_names)
    pt = JointTrajectoryPoint()
    pt.positions = [float(p) for p in positions]
    s = int(duration_sec)
    ns = int((duration_sec - s) * 1e9)
    pt.time_from_start.sec = s
    pt.time_from_start.nanosec = ns
    jt.points = [pt]
    return jt


class Z1PickAndPlace(Node):
    def __init__(self):
        super().__init__(
            'z1_pick_and_place',
            parameter_overrides=[Parameter('use_sim_time', value=True)],
        )

        # Controllers are namespaced under z1_arm
        self._arm = ActionClient(
            self, FollowJointTrajectory,
            '/arm_controller/follow_joint_trajectory',
        )

        self._gripper = ActionClient(
            self, FollowJointTrajectory,
            '/gripper_controller/follow_joint_trajectory',
        )

        self.get_logger().info('Z1 Pick-and-Place node ready')

        # Wait for both action servers to become available
        self.get_logger().info('Waiting for arm_controller ...')
        if not self._arm.wait_for_server(timeout_sec=60.0):
            self.get_logger().error('arm_controller action server never appeared!')
            self._ready = False
            return
        self.get_logger().info('Waiting for gripper_controller ...')
        if not self._gripper.wait_for_server(timeout_sec=60.0):
            self.get_logger().error('gripper_controller action server never appeared!')
            self._ready = False
            return
        self._ready = True
        self.get_logger().info('All controllers ready. Starting sequence.')

    # ------------------------------------------------------------------
    #  Send trajectory and wait for completion
    # ------------------------------------------------------------------
    def _send_trajectory(self, client, joint_names, positions, duration_sec,
                         label='', timeout=30.0):
        if not client.wait_for_server(timeout_sec=5.0):
            self.get_logger().error(
                f'{label}: controller action server not available!'
            )
            return False

        goal = FollowJointTrajectory.Goal()
        goal.trajectory = build_trajectory(joint_names, positions, duration_sec)

        send_future = client.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, send_future, timeout_sec=5)
        if not send_future.done():
            self.get_logger().error(f'{label}: send_goal_async timed out')
            return False

        goal_handle = send_future.result()
        if not goal_handle or not goal_handle.accepted:
            self.get_logger().error(f'{label}: goal rejected')
            return False

        result_future = goal_handle.get_result_async()
        rclpy.spin_until_future_complete(self, result_future, timeout_sec=timeout)
        if not result_future.done():
            self.get_logger().error(f'{label}: execution timed out')
            return False

        result = result_future.result().result
        if result.error_code != 0:
            self.get_logger().error(
                f'{label}: failed, error_code={result.error_code}'
            )
            return False

        self.get_logger().info(f'{label}: done')
        return True

    def move_arm(self, positions, duration=3.0, label='arm'):
        return self._send_trajectory(
            self._arm, JOINT_NAMES, positions, duration, label=label,
        )

    def move_gripper(self, position, duration=1.0, label='gripper'):
        return self._send_trajectory(
            self._gripper, ['jointGripper'], [position],
            duration, label=label, timeout=10.0,
        )

    # ------------------------------------------------------------------
    #  Pick-and-place sequence
    # ------------------------------------------------------------------
    def run(self):
        log = self.get_logger()
        if not self._ready:
            log.error('Controllers not available, aborting.')
            return
        log.info('===== Z1 Pick-and-Place Demo =====')

        # ---- [0/7] Go home first ----
        log.info('[0/7] Moving to home ...')
        if not self.move_arm(HOME, duration=3.0, label='go home'):
            return

        # ---- [1/7] Pre-grasp (above table) ----
        log.info('[1/7] Moving to pre-grasp ...')
        if not self.move_arm(PRE_GRASP, duration=3.0, label='pre-grasp'):
            return

        # ---- [2/7] Open gripper ----
        log.info('[2/7] Opening gripper ...')
        self.move_gripper(GRIPPER_OPEN, label='open gripper')
        time.sleep(0.5)

        # ---- [3/7] Descend to grasp ----
        log.info('[3/7] Descending to grasp ...')
        if not self.move_arm(GRASP, duration=3.0, label='grasp'):
            return

        # ---- [4/7] Close gripper ----
        log.info('[4/7] Closing gripper (grasping) ...')
        self.move_gripper(GRIPPER_CLOSE, label='close gripper')
        time.sleep(0.8)

        # ---- [5/7] Lift ----
        log.info('[5/7] Lifting object ...')
        if not self.move_arm(LIFT, duration=3.0, label='lift'):
            return

        # ---- [6/7] Place ----
        log.info('[6/7] Moving to place location ...')
        if not self.move_arm(PLACE, duration=4.0, label='place'):
            return

        # ---- [7/7] Release ----
        log.info('[7/7] Releasing object ...')
        self.move_gripper(GRIPPER_OPEN, label='release')
        time.sleep(0.5)

        # ---- Return home ----
        log.info('Returning home ...')
        self.move_arm(HOME, duration=4.0, label='return home')

        log.info('===== Pick-and-Place Complete! =====')


def main():
    rclpy.init(args=sys.argv)
    node = Z1PickAndPlace()
    try:
        node.run()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
