# mujoco_ros2_control的使用指南

## 编译
```bash
cd ~/mujoco_ros2_control
colcon build --symlink-install --packages-select mujoco_ros2_control* \
  --cmake-args -DCMAKE_BUILD_TYPE=Release
```

## URDF->MJCF转换(基础转换无额外inputs)
```bash
ros2 run mujoco_ros2_control make_mjcf_from_robot_description.py \
  -u /home/iammira/mujoco_ros2_control/mujoco_ros2_control_demos/demo_resources/robot/test_robot.urdf \
  -s
```

## 完整转换(包含 mujoco inputs)
```bash
export PATH="$HOME/.local/bin:$PATH"
ros2 run mujoco_ros2_control make_mjcf_from_robot_description.py \
  -u /home/iammira/mujoco_ros2_control/mujoco_ros2_control_demos/demo_resources/robot/test_robot.urdf \
  -m /home/iammira/mujoco_ros2_control/mujoco_ros2_control_demos/demo_resources/mjcf_generation/test_inputs.xml \
  -o /tmp/output/ \
  -s
```

## MuJoCo仿真预览(验证MJCF输出)
```bash
ros2 run mujoco_vendor simulate /tmp/output/mujoco_description_formatted.xml
```

## Demo Launch(完整仿真+ros2_control)
```bash
source /opt/ros/humble/setup.zsh
source ~/mujoco_ros2_control/install/setup.zsh
ros2 launch mujoco_ros2_control_demos demo.launch.py
```
## 实时监控日志(新开一个终端1,要在demo执行后使用)
```bash
# 启动 demo 后，另开终端查看实时日志（需要先 source 环境）
rqt_console
```
## 查看正在运行的日志(新开一个终端2,要在demo执行后使用)
```bash
# 用 --log-level 调高日志级别
ros2 launch mujoco_ros2_control_demos demo.launch.py --ros-args --log-level debug
```
## 查看传感器数据(新开一个终端3,要在demo执行后使用)
```bash
# 查看传感器数据
# 终端2：查看传感器数据
source /opt/ros/humble/setup.zsh
source ~/mujoco_ros2_control/install/setup.zsh
ros2 topic echo /force_torque_sensor_broadcaster/wrench
# 或
ros2 topic echo /imu_sensor_broadcaster/imu
```
## 以下五条命令(要在demo执行后使用)

# 查看 MuJoCo 内部关节状态
```bash
ros2 topic echo /mujoco_actuators_states
```

# 暂停仿真
```bash
ros2 service call /ros2_control_node/set_pause mujoco_ros2_control_msgs/srv/SetPause "{paused: true}"
```

# 恢复仿真
```bash
ros2 service call /ros2_control_node/set_pause mujoco_ros2_control_msgs/srv/SetPause "{paused: false}"
```

# 重置到初始状态
```bash
ros2 service call /ros2_control_node/reset_world mujoco_ros2_control_msgs/srv/ResetWorld "{}"
```

# 单步推进（需先暂停）
```bash
ros2 service call /ros2_control_node/step_simulation mujoco_ros2_control_msgs/srv/StepSimulation "{steps: 100}"
```

## Headless模式(无显示器)
```bash
ros2 launch mujoco_ros2_control_demos demo.launch.py headless:=true
```

## 控制机器人
>启动demo后,另开终端
```bash
# 控制关节位置
ros2 topic pub /position_controller/commands std_msgs/msg/Float64MultiArray "data: [0.5, -0.5]"
# 控制夹爪
ros2 topic pub /gripper_controller/commands std_msgs/msg/Float64MultiArray "data: [0.02]"
```

## 环境变量备忘
```bash
export DISPLAY=:0                          # 使用虚拟机本地显示器 这个其实没必要使用
export PATH="$HOME/.local/bin:$PATH"       # 确保 obj2mjcf 等工具在 PATH 中
```









# 仿真调试控制命令
## ===== 暂停/恢复 =====
## 方法1：鼠标点击 MuJoCo 窗口的暂停按钮（或按空格键）
## 方法2：ROS 服务调用

## 暂停
```bash
ros2 service call /ros2_control_node/set_pause mujoco_ros2_control_msgs/srv/SetPause "{paused: true}"
```

## 恢复
```bash
ros2 service call /ros2_control_node/set_pause mujoco_ros2_control_msgs/srv/SetPause "{paused: false}"
```

## ===== 单步推演（需先暂停）=====
## 方法1：窗口聚焦时按键盘 → 键

## 方法2：ROS 服务调用，推进 N 步
```bash
ros2 service call /ros2_control_node/step_simulation mujoco_ros2_control_msgs/srv/StepSimulation "{steps: 1}"
ros2 service call /ros2_control_node/step_simulation mujoco_ros2_control_msgs/srv/StepSimulation "{steps: 100}"
ros2 service call /ros2_control_node/step_simulation mujoco_ros2_control_msgs/srv/StepSimulation "{steps: 500}"
```

## ===== 重置仿真 =====
## 重置到启动状态
```bash
ros2 service call /ros2_control_node/reset_world mujoco_ros2_control_msgs/srv/ResetWorld "{}"
```

## 重置到指定的关键帧
```bash
ros2 service call /ros2_control_node/reset_world mujoco_ros2_control_msgs/srv/ResetWorld "{keyframe: 'home'}"
```

## ===== 查看 MuJoCo 关节状态 =====
```bash
ros2 topic echo /mujoco_actuators_states
```
