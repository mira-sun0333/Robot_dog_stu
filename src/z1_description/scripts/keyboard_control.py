#!/usr/bin/env python3
"""
Z1 Keyboard Teleoperation
=========================
Keyboard control for the Z1 arm and gripper in simulation.

  Keys:
    1-6     select joint axis (joint1 ~ joint6)
    W / S   selected joint  +/-  (big step: 0.10 rad)
    A / D   selected joint  +/-  (fine step: 0.02 rad)
    O       open gripper
    C       close gripper
    P       run full pick-and-place sequence
    H       show help
    Ctrl+C  quit

Usage:
  source install/setup.zsh
  ros2 run z1_description keyboard_control.py
"""

import sys
import termios
import tty
import select
import time
import threading

import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter
from rclpy.action import ActionClient

from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectory, JointTrajectoryPoint

# ---------------------------------------------------------------------------
JOINT_NAMES = ['joint1', 'joint2', 'joint3', 'joint4', 'joint5', 'joint6']
STEP_BIG   = 0.10
STEP_FINE  = 0.02

GRIPPER_OPEN  = -1.57
GRIPPER_CLOSE = 0.0

PRESETS = {
    'home':       [0.0,  0.5, -0.5,  0.0,  0.5,  0.0],
    'pre_grasp':  [0.0,  0.8, -1.2,  0.0,  0.5,  0.0],
    'grasp':      [0.0,  1.0, -1.5,  0.0,  0.5,  0.0],
    'lift':       [0.0,  0.6, -1.0,  0.0,  0.5,  0.0],
    'place':      [0.8,  0.5, -0.8,  0.0,  0.5,  0.0],
}

HELP_TEXT = """
╔══════════════════════════════════════════════════════════════╗
║              Z1 Keyboard Teleoperation                       ║
╠══════════════════════════════════════════════════════════════╣
║  1-6    select joint (joint1 ~ joint6)                      ║
║  W / S  selected joint  + / -   (big: 0.10 rad)            ║
║  A / D  selected joint  + / -   (fine: 0.02 rad)           ║
╠══════════════════════════════════════════════════════════════╣
║  O      open gripper                                        ║
║  C      close gripper                                       ║
╠══════════════════════════════════════════════════════════════╣
║  P      full pick-and-place sequence                        ║
║  H      show this help                                      ║
║  Ctrl+C quit                                                ║
╚══════════════════════════════════════════════════════════════╝
"""


def build_trajectory(joint_names, positions, duration_sec):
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


class Z1KeyboardControl(Node):
    def __init__(self):
        super().__init__(
            'z1_keyboard_control',
            parameter_overrides=[Parameter('use_sim_time', value=True)],
        )

        self._arm = ActionClient(
            self, FollowJointTrajectory,
            '/arm_controller/follow_joint_trajectory',
        )
        self._gripper = ActionClient(
            self, FollowJointTrajectory,
            '/gripper_controller/follow_joint_trajectory',
        )

        self._joints = [0.0] * 6    # current commanded positions
        self._selected = 0          # 0-based: 0=joint1 ... 5=joint6
        self._busy = False
        self._arm_ready = False
        self._gripper_ready = False

        self.get_logger().info(
            'Checking controllers ... (simulation must be running!)'
        )
        self._check_controllers()
        self._show_status()

    # ------------------------------------------------------------------
    def _check_controllers(self):
        """Non-blocking controller check. Returns True if state changed."""
        old_arm = self._arm_ready
        old_gripper = self._gripper_ready
        self._arm_ready = self._arm.server_is_ready()
        self._gripper_ready = self._gripper.server_is_ready()
        changed = (old_arm != self._arm_ready or old_gripper != self._gripper_ready)
        return changed

    def _show_status(self):
        log = self.get_logger()
        s = f'Selected: joint{self._selected + 1} | '
        s += f'Arm: {"READY" if self._arm_ready else "NOT AVAILABLE"} | '
        s += f'Gripper: {"READY" if self._gripper_ready else "NOT AVAILABLE"}'
        log.info(s)

    # ------------------------------------------------------------------
    def _send(self, client, joint_names, positions, duration, label):
        goal = FollowJointTrajectory.Goal()
        goal.trajectory = build_trajectory(joint_names, positions, duration)

        send_future = client.send_goal_async(goal)
        rclpy.spin_until_future_complete(self, send_future, timeout_sec=2)

        if not send_future.done():
            self.get_logger().warn(f'{label}: send timed out')
            return
        gh = send_future.result()
        if not gh or not gh.accepted:
            self.get_logger().warn(f'{label}: rejected')
            return
        self._busy = True

        def _wait():
            result_future = gh.get_result_async()
            rclpy.spin_until_future_complete(self, result_future, timeout_sec=30)
            self._busy = False

        threading.Thread(target=_wait, daemon=True).start()

    def move_arm(self, positions, duration=1.0):
        self._joints = list(positions)
        if not self._arm_ready:
            self.get_logger().error('arm_controller not available!')
            return
        self._send(self._arm, JOINT_NAMES, positions, duration, 'arm')

    def move_gripper(self, position, duration=0.8):
        if not self._gripper_ready:
            self.get_logger().error('gripper_controller not available!')
            return
        self._send(self._gripper, ['jointGripper'], [position], duration, 'gripper')

    # ------------------------------------------------------------------
    def inc_joint(self, dval):
        if self._busy:
            return
        if not self._arm_ready:
            if self._check_controllers():
                self._show_status()
            return
        self._joints[self._selected] += dval
        self.get_logger().info(
            f'joint{self._selected + 1}: {self._joints[self._selected]:.3f}'
        )
        self.move_arm(self._joints, 0.8)

    def select_joint(self, n):
        if 1 <= n <= 6:
            self._selected = n - 1
            self.get_logger().info(f'Selected joint {n}')
        else:
            self.get_logger().warn(f'Invalid joint: {n} (use 1-6)')

    # ------------------------------------------------------------------
    def pick_and_place(self):
        if not self._arm_ready:
            self.get_logger().error('arm_controller not ready!')
            return

        log = self.get_logger()
        log.info('===== Pick-and-Place =====')

        steps = [
            ('Home',      PRESETS['home'],      3.0),
            ('Pre-grasp', PRESETS['pre_grasp'], 3.0),
            ('Grasp',     PRESETS['grasp'],     3.0),
            ('Lift',      PRESETS['lift'],      3.0),
            ('Place',     PRESETS['place'],     4.0),
        ]
        for label, pos, dur in steps:
            log.info(f'  {label} ...')
            self.move_arm(pos, dur)
            time.sleep(dur + 0.5)

        if self._gripper_ready:
            self.move_gripper(GRIPPER_OPEN, 1.0);  time.sleep(0.5)
            self.move_gripper(GRIPPER_CLOSE, 1.0); time.sleep(0.5)
            self.move_gripper(GRIPPER_OPEN, 1.0);  time.sleep(0.5)

        log.info('Returning home ...')
        self.move_arm(PRESETS['home'], 4.0)
        log.info('===== Complete! =====')


# ---------------------------------------------------------------------------
def get_key(timeout=0.05):
    if select.select([sys.stdin], [], [], timeout) == ([sys.stdin], [], []):
        return sys.stdin.read(1)
    return None


def main():
    rclpy.init(args=sys.argv)
    node = Z1KeyboardControl()

    fd = sys.stdin.fileno()
    old_settings = termios.tcgetattr(fd)
    print(HELP_TEXT)

    try:
        tty.setraw(fd)
        tick = 0

        while rclpy.ok():
            key = get_key(timeout=0.08)

            # Periodic controller re-check
            tick += 1
            if tick % 200 == 0:   # ~every 16 seconds
                if node._check_controllers():
                    node._show_status()

            rclpy.spin_once(node, timeout_sec=0.01)

            if key is None:
                continue

            if key == '\x03':   # Ctrl+C
                break

            # ---- Joint selection: 1-6 ----
            if key in '123456':
                node.select_joint(int(key))
                continue

            # ---- Joint movement: WASD ----
            if key == 'w' or key == 'W':
                node.inc_joint(+STEP_BIG)
            elif key == 's' or key == 'S':
                node.inc_joint(-STEP_BIG)
            elif key == 'a' or key == 'A':
                node.inc_joint(+STEP_FINE)
            elif key == 'd' or key == 'D':
                node.inc_joint(-STEP_FINE)

            # ---- Gripper ----
            elif key in 'oO':
                node.get_logger().info('Open gripper')
                node.move_gripper(GRIPPER_OPEN)
            elif key in 'cC':
                node.get_logger().info('Close gripper')
                node.move_gripper(GRIPPER_CLOSE)

            # ---- Pick-and-place ----
            elif key in 'pP':
                node.pick_and_place()

            # ---- Help ----
            elif key in 'hH':
                print(HELP_TEXT)
                node._check_controllers()
                node._show_status()

    except Exception as e:
        node.get_logger().error(str(e))
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, old_settings)
        node.destroy_node()
        rclpy.shutdown()
        print('\nQuit.')


if __name__ == '__main__':
    main()
