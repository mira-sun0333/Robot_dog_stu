# Z1 Arm — Ignition Gazebo + MoveIt 仿真

Unitree Z1 六轴机械臂在 Ignition Gazebo (Fortress) 中的仿真，集成 ros2_control 控制器与 MoveIt 运动规划。

---

## 依赖

```bash
# MoveIt
sudo apt install -y ros-humble-moveit ros-humble-moveit-setup-assistant
```

---

## 构建

```bash
colcon build --packages-select z1_description moveit_config
source install/setup.zsh
```

---

## 启动

### 仅仿真（Gazebo + 控制器）

```bash
source install/setup.zsh
ros2 launch z1_description z1_ign_gazebo.launch.py
```

### 2. 仿真 + MoveIt 运动规划

```bash
source install/setup.zsh
ros2 launch z1_description ign_gazebo_moveit.launch.py
```

# 带参数启动
## 不带夹爪
```bash
ros2 launch z1_description ign_gazebo_moveit.launch.py use_gripper:=false
```
## 指定仿真世界
```bash
ros2 launch z1_description z1_ign_gazebo.launch.py world:=/path/to/world.sdf
```

等待 ~17 秒后 RViz 打开，选择 `z1_arm` 规划组，拖动末端球体，点击 **Plan & Execute**。

---

## 实现思路

1. 将 [unitree_ros](https://github.com/unitreerobotics/unitree_ros.git) 克隆到本地。
2. 新建工作空间，在 `src` 里创建 `z1_description` 目录，将 unitree_ros 里面的 `z1_description` 目录下的 `meshs` 以及 `xacro` 目录复制到本工作空间的 `z1_description` 目录下。
3. 对 `gazebo.xacro` 文件进行修改以适配 igngazebo。
4. 新建 `config` 文件夹，写入机械臂的控制器参数文件，在 `gazebo.xacro` 文件中引入该文件。
5. 新建 `launch` 文件，实现加载世界文件和生成机械臂模型，以及启动控制器和仿真世界的 bridge 桥接，设置机械臂的初始位姿，不要发生碰撞。
6. 参考 `robot.xacro` 写一个专门用于 moveit 加载的 xacro 文件，需要删除插件。
7. 使用 moveit 助手进行配置，`moveit_controller` 里面创建的控制器名字一定要和机械臂的控制器参数文件里的控制器名称一样。
8. 写一个启动文件，启动机械臂的仿真以及 `move_grop.launch.py`。

---

## 注意

```bash
ros2 action send_goal /arm_controller/follow_joint_trajectory \
  control_msgs/action/FollowJointTrajectory "
trajectory:
  joint_names: [joint1, joint2, joint3, joint4, joint5, joint6]
  points:
  - positions: [0.0, 0.5, -0.5, 0.0, 0.0, 0.0]
    time_from_start: {sec: 2, nanosec: 0}
```

这个控制原理和 moveit 的控制原理一致，这个可以成功跑通而且仿真里机械臂执行了，那么 moveit 就可以控制了。





