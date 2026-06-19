#!/usr/bin/env python3
"""
Reliable controller loader using controller_manager services directly.
Polls for the controller_manager, then loads and activates all controllers.

Usage:
  ros2 run z1_description load_controllers.py
"""

import sys
import time

import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter

from controller_manager_msgs.srv import (
    ListControllers,
    LoadController,
    SwitchController,
)

CONTROLLERS = [
    'joint_state_broadcaster',
    'arm_controller',
    'gripper_controller',
]


class ControllerLoader(Node):
    def __init__(self):
        super().__init__(
            'load_controllers',
            parameter_overrides=[Parameter('use_sim_time', value=True)],
        )

        self._ns = 'controller_manager'
        self._done = False

        # Services
        self._load_cli = self.create_client(
            LoadController, f'/{self._ns}/load_controller'
        )
        self._switch_cli = self.create_client(
            SwitchController, f'/{self._ns}/switch_controller'
        )

        self.get_logger().info(f'Waiting for /{self._ns} services ...')
        self._timer = self.create_timer(2.0, self._poll)

    # ------------------------------------------------------------------
    def _poll(self):
        if self._done:
            return

        # Check if load_controller service is available
        if not self._load_cli.wait_for_service(timeout_sec=0.2):
            return

        # Services are up! Load all controllers
        self.get_logger().info('controller_manager ready! Loading controllers...')
        self._timer.cancel()

        loaded = False
        for name in CONTROLLERS:
            req = LoadController.Request()
            req.name = name
            try:
                future = self._load_cli.call_async(req)
                # Spin until the future completes or timeout
                rclpy.spin_until_future_complete(self, future, timeout_sec=30.0)
                if not future.done():
                    self.get_logger().error(f'  [TIMEOUT] Load {name}')
                    continue
                resp = future.result()
                if resp is not None and resp.ok:
                    self.get_logger().info(f'  [OK] Loaded: {name}')
                    loaded = True
                elif resp is not None:
                    self.get_logger().error(f'  [FAIL] Load {name} returned false')
                else:
                    self.get_logger().error(f'  [NULL] Load {name} returned None')
            except Exception as e:
                self.get_logger().error(f'  [ERR] Load {name} exception: {e}')
            time.sleep(0.3)

        if not loaded:
            self.get_logger().error('No controllers loaded — aborting.')
            self._done = True
            return

        # Activate all loaded controllers
        self.get_logger().info('Activating controllers...')
        req = SwitchController.Request()
        req.activate_controllers = list(CONTROLLERS)
        req.strictness = SwitchController.Request.BEST_EFFORT

        try:
            future = self._switch_cli.call_async(req)
            rclpy.spin_until_future_complete(self, future, timeout_sec=5.0)
            resp = future.result()
            if resp.ok:
                self.get_logger().info(
                    f'Controllers activated: {CONTROLLERS}'
                )
            else:
                self.get_logger().error('SwitchController returned false')
        except Exception as e:
            self.get_logger().error(f'SwitchController exception: {e}')

        self.get_logger().info('===== Controller loading complete! =====')
        self._done = True
        self.destroy_node()
        rclpy.shutdown()


def main():
    rclpy.init(args=sys.argv)
    node = ControllerLoader()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        rclpy.shutdown()

    # Small delay to let the shutdown propagate
    time.sleep(0.5)


if __name__ == '__main__':
    main()
