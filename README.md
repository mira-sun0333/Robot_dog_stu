使用champ开源算法,实现宇树机器狗go2的ign-gazebo仿真和导航
===
分支 ign_robot_dog_Agibot 为智元机器狗仿真

已修改launch文件按照依赖顺序启动，支持headless无头模式
## 版本说明
- Ubuntu 22.04
- ROS2 Humble
- Ignition Gazebo (Fortress)
- rviz2
## 仿真参数说明
若ign卡顿,请降低雷达参数
- 多线雷达
```
64线 水平采样点2048
垂直采样点64
水平视场角360度
```
- 深度相机
## 使用方式
### 1. 安装依赖
```bash
# 基础依赖
sudo apt install ros-humble-ros2-control ros-humble-ros2-controllers ros-humble-gz-ros2-control
sudo apt install ros-humble-xacro ros-humble-robot-localization
sudo apt install ros-humble-velodyne ros-humble-velodyne-gazebo-plugins ros-humble-velodyne-description
# SLAM依赖
sudo apt install ros-humble-cartographer ros-humble-cartographer-ros
# 如果缺少 gazebo_ros2_control (Classic Gazebo) 不影响，本项目使用 Ignition Gazebo
```
> 注意：`ros-humble-gazebo-ros2-control` 是 Classic Gazebo 的依赖，本项目不需要，跳过即可。

### 2. 编译工作空间
```bash
cd /home/iammira/ign_robot_dog
colcon build --symlink-install --packages-skip champ_gazebo
```
> 跳过 `champ_gazebo`（Classic Gazebo 包，本项目使用 Ignition Gazebo）
> `--symlink-install` 使 Python/launch 文件修改后无需重新编译

### 3. 加载环境
```bash
source install/setup.zsh   # zsh 用户
# source install/setup.bash  # bash 用户
```
> 每次新终端都需要先执行此命令

### 4. 启动仿真

**GUI 模式（需要显示器或 XLaunch）：**
```bash
export DISPLAY=192.168.159.1:0.0   # XLaunch 远程显示
ros2 launch sim_ign_dog gazebo_sim_dog.launch.py
```

**无头模式（服务器/无显示器）：**
```bash
ros2 launch sim_ign_dog gazebo_sim_dog.launch.py headless:=true
```
> headless 模式下 Ignition Gazebo 以 server-only 模式运行，自动跳过 rviz2

### 5. 键盘控制（可选）
```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```
> 发布 `/cmd_vel` 话题控制机器狗移动

## 常见问题
### rviz2 / Ignition Gazebo 崩溃 `could not connect to display`
终端未设置 `DISPLAY` 环境变量。解决方法：
- 方案一：`export DISPLAY=<你的XLaunch IP>:0.0` 后重新启动
- 方案二：使用 `headless:=true` 跳过 GUI

### 编译时 `champ_gazebo` 报错 `gazebo_ros2_control` not found
正常现象，`champ_gazebo` 是 Classic Gazebo 的包，本项目不需要。使用 `--packages-skip champ_gazebo` 跳过即可。

### 启动时报 `package 'cartographer_ros' not found`
未安装 Cartographer，执行：`sudo apt install ros-humble-cartographer-ros`

### 启动时报 `package 'sim_ign_dog' not found`
未加载工作空间环境，先执行 `source install/setup.zsh`

## 参考仓库
- [anujjain-dev/unitree-go2-ros2](https://github.com/anujjain-dev/unitree-go2-ros2.git)
- [chvmp/champ](https://github.com/chvmp/champ.git)

## 开发提示
- 基坐标系为 `base`
- 多线雷达话题 `/scan/points`
- 里程计话题 `/odom/ign`

## 节点列表
| 节点 | 说明 |
|------|------|
| IGN_GAZEBO_RESOURCE_PATH | 环境变量，设置ign模型搜索路径 |
| ign_gazebo | 仿真引擎节点 |
| robot_state_publisher | 模型描述节点，发布 /robot_description |
| ros_gz_sim_create | 在仿真世界中生成机器狗模型 |
| ros_gz_bridge | Gazebo ↔ ROS2 桥接（传感器/时钟/里程计） |
| jsb_spawner | joint_state_broadcaster 控制器 |
| legs_spawner | legs_controller 关节控制器 |
| champ_bringup | CHAMP 运动控制算法（含 EKF 里程计） |
| sim_navigation2 | Nav2 导航 + Cartographer SLAM |
| rviz2 | 可视化（headless 模式下跳过） |

### 启动顺序（事件驱动）
```
SetEnvironmentVariable (IGN模型路径)
    ├── ign_gazebo (仿真引擎)
    ├── description (robot_state_publisher)
    ├── rviz2 (headless=false 时启动)
    └── [延时2s] → ros_gz_sim_create (生成模型)
            └── [模型生成完毕] → ros_gz_bridge + jsb_spawner
                    └── [JSB就绪] → legs_spawner
                            ├── [延时1s] → champ_bringup (CHAMP运动控制)
                            └── [延时5s] → sim_navigation2 (Nav2 + SLAM)
静态TF变换 (始终发布):
  - front_camera → go2_dog/base/depth_camera
  - base_footprint → base (z=0.25)
  - odom → go2_dog/odom
  - go2_dog/base_footprint → base_footprint
```

![](.docs/image.png)
## 该代码参考https://github.com/chiway-luo/ign_robot_dog
