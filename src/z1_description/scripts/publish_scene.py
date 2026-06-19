#!/usr/bin/env python3
"""
Publish Gazebo world objects (table + blocks) to MoveIt via the
/apply_planning_scene service.  This is the most reliable way to get
collision objects into RViz because move_group directly processes them.

Also keeps republishing in case RViz restarts.

Usage:
  ros2 run z1_description publish_scene.py
"""

import sys

import rclpy
from rclpy.node import Node
from rclpy.parameter import Parameter

from moveit_msgs.srv import ApplyPlanningScene
from moveit_msgs.msg import PlanningScene, PlanningSceneWorld, CollisionObject, ObjectColor
from shape_msgs.msg import SolidPrimitive
from geometry_msgs.msg import Pose
from std_msgs.msg import ColorRGBA


def _box_object(name, sx, sy, sz, x, y, z, r, g, b, a=1.0):
    """Create a (CollisionObject, ObjectColor) pair for a box."""
    obj = CollisionObject()
    obj.id = name
    obj.header.frame_id = 'world'
    obj.operation = CollisionObject.ADD

    prim = SolidPrimitive()
    prim.type = SolidPrimitive.BOX
    prim.dimensions = [sx, sy, sz]
    obj.primitives = [prim]

    pose = Pose()
    pose.position.x = x
    pose.position.y = y
    pose.position.z = z
    obj.primitive_poses = [pose]

    color = ObjectColor()
    color.id = name
    color.color = ColorRGBA(r=r, g=g, b=b, a=a)

    return obj, color


# ---------------------------------------------------------------------------
# Scene definition — exact coordinates from z1_world.sdf
# ---------------------------------------------------------------------------
SCENE_OBJECTS = [
    # Work table — model origin (0.45, 0, 0)
    # Tabletop at z=0.465, size (0.5, 0.7, 0.03) → top at z=0.48
    # Legs at z=0.225, size (0.03, 0.03, 0.45) → bottom at z=0
    _box_object('table_top',   0.5,  0.7,  0.03,  0.45,  0.0, 0.465,  0.55, 0.35, 0.2),
    _box_object('table_leg_fl', 0.03, 0.03, 0.45, 0.25,  0.3, 0.225,  0.4,  0.25, 0.15),
    _box_object('table_leg_fr', 0.03, 0.03, 0.45, 0.65,  0.3, 0.225,  0.4,  0.25, 0.15),
    _box_object('table_leg_bl', 0.03, 0.03, 0.45, 0.25, -0.3, 0.225,  0.4,  0.25, 0.15),
    _box_object('table_leg_br', 0.03, 0.03, 0.45, 0.65, -0.3, 0.225,  0.4,  0.25, 0.15),

    # Blocks on tabletop (z = 0.465 + 0.015 + 0.0175 = 0.4975 ≈ 0.498)
    _box_object('block_red',    0.035, 0.035, 0.035, 0.45,  0.15, 0.498, 1.0, 0.1,  0.1),
    _box_object('block_blue',   0.035, 0.035, 0.035, 0.45, -0.15, 0.498, 0.1, 0.1,  1.0),
    _box_object('block_yellow', 0.035, 0.035, 0.035, 0.55,  0.0,  0.498, 1.0, 1.0,  0.1),
]


class ScenePublisher(Node):
    def __init__(self):
        super().__init__(
            'publish_scene',
            parameter_overrides=[Parameter('use_sim_time', value=True)],
        )

        # Service client for the most reliable approach
        self._srv_cli = self.create_client(
            ApplyPlanningScene, 'apply_planning_scene'
        )

        # Also publish collision objects for robustness
        self._co_pub = self.create_publisher(
            CollisionObject, 'collision_object', 10
        )

        self._scene_world = PlanningSceneWorld()
        self._scene_world.collision_objects = [o for o, _ in SCENE_OBJECTS]

        self._colors = [c for _, c in SCENE_OBJECTS]

        self._timer = self.create_timer(3.0, self._try_publish)
        self._tries = 0
        self._done = False

    # ------------------------------------------------------------------
    def _try_publish(self):
        self._tries += 1

        # Method 1: publish collision objects
        for obj, _ in SCENE_OBJECTS:
            self._co_pub.publish(obj)

        # Method 2: apply_planning_scene service (once available)
        if not self._done and self._srv_cli.wait_for_service(timeout_sec=0.1):
            req = ApplyPlanningScene.Request()
            req.scene = PlanningScene()
            req.scene.is_diff = True
            req.scene.world = self._scene_world
            req.scene.object_colors = self._colors

            future = self._srv_cli.call_async(req)

            def _cb(fut):
                try:
                    resp = fut.result()
                    if resp.success:
                        self.get_logger().info(
                            'Scene applied successfully via service!'
                        )
                        self._done = True
                    else:
                        self.get_logger().warn(
                            f'ApplyPlanningScene failed: {resp.status}'
                        )
                except Exception as e:
                    self.get_logger().error(str(e))

            future.add_done_callback(_cb)

        if self._tries == 1:
            self.get_logger().info('Publishing scene (will retry every 3s)')
        elif self._tries > 20 and not self._done:
            self.get_logger().warn(
                'move_group /apply_planning_scene still not available. '
                'Is move_group running?'
            )


def main():
    rclpy.init(args=sys.argv)
    node = ScenePublisher()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        rclpy.shutdown()


if __name__ == '__main__':
    main()
