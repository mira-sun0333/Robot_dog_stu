# Z1 Arm — Ignition Gazebo + MoveIt 仿真

Unitree Z1 六轴机械臂的 Ignition Gazebo (Fortress) 仿真与 MoveIt 运动规划。

## 依赖

```bash
# MoveIt
sudo apt install -y ros-humble-moveit ros-humble-moveit-setup-assistant
```

## 构建

```bash
colcon build --packages-select z1_description moveit_config
source install/setup.bash
```

## 启动

### 仅仿真（Gazebo + 控制器）

```bash
source install/setup.bash
ros2 launch z1_description z1_ign_gazebo.launch.py
```

### 仿真 + MoveIt 运动规划

```bash
source install/setup.bash
ros2 launch z1_description ign_gazebo_moveit.launch.py
```

等待 ~17 秒后 RViz 打开，选择 `z1_arm` 规划组，拖动末端球体，点击 **Plan & Execute**。

