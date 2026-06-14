# Kuavo ROS OpenSource

Kuavo 机器人 ROS 开源控制框架，基于 OCS2（Optimal Control for Switched Systems）提供 MPC（模型预测控制）与 WBC（全身控制）方案，支持人形机器人及轮臂机器人的运动控制、导航、操作等功能。

---

## 目录

- [环境要求](#环境要求)
- [快速开始（Docker）](#快速开始docker)
- [手动编译](#手动编译)
- [项目结构](#项目结构)
- [核心模块说明](#核心模块说明)
- [编译与运行](#编译与运行)
- [常用命令](#常用命令)
- [测试与调试](#测试与调试)

---

## 环境要求

| 依赖项 | 版本 / 说明 |
|--------|-------------|
| 操作系统 | Ubuntu 20.04 LTS |
| ROS | ROS Noetic（完整桌面版） |
| CMake | >= 3.16 |
| C++ 编译器 | GCC 9+ / Clang 10+，支持 C++17 |
| Python | 3.8+ |
| Docker | 20.10+（推荐方式） |

**系统依赖包**：

```bash
sudo apt update
sudo apt install -y \
  ros-noetic-apriltag-ros \
  ros-noetic-ros-control \
  ros-noetic-ros-controllers \
  ros-noetic-joy \
  ros-noetic-robot-localization \
  ros-noetic-moveit \
  ros-noetic-gazebo-ros-control \
  libglpk-dev \
  liburdfdom-dev \
  liboctomap-dev \
  libeigen3-dev \
  python3-catkin-tools \
  python3-rosdep
```

---

## 快速开始（Docker）

推荐使用 Docker 环境进行编译和运行，预置了所有依赖库和工具链。

### 1. 加载镜像

```bash
docker load -i kuavo_opensource_mpc_wbc_img_v1.3.0.tar.gz
```

### 2. 进入容器

```bash
# 进入仓库根目录
cd /path/to/kuavo-ros-opensource

# 运行容器（默认映射当前目录到 /root/kuavo_ws）
./docker/run.sh
```

### 3. 容器内编译

容器默认使用 zsh，进入后执行：

```bash
# 配置 catkin 编译环境
catkin config \
  -DCMAKE_ASM_COMPILER=/usr/bin/as \
  -DCMAKE_BUILD_TYPE=Release

# 加载预装依赖环境
source installed/setup.zsh

# 编译 humanoid_controllers 及其所有依赖
catkin build humanoid_controllers
```

---

## 手动编译

如果不在 Docker 中编译，可按以下步骤手动操作：

### 1. 创建 catkin workspace

```bash
mkdir -p ~/kuavo_ws/src
cd ~/kuavo_ws/src
ln -s /path/to/kuavo-ros-opensource/src/* ./
```

### 2. 初始化 rosdep

```bash
cd ~/kuavo_ws
sudo rosdep init
rosdep update
rosdep install --from-paths src --ignore-src -r -y
```

### 3. 编译

```bash
cd ~/kuavo_ws
catkin config \
  -DCMAKE_BUILD_TYPE=Release \
  --extend /opt/ros/noetic

# 使用 isolated 模式编译（workspace 包含非 catkin 包）
catkin build --force-cmake
```

> **注意**：若遇到 `unknown build type` 错误，需确认所有 `package.xml` 中已添加
> `<build_type condition="$ROS_VERSION == 1">catkin</build_type>`。

### 4. 加载环境

```bash
source devel/setup.bash
```

---

## 项目结构

```
kuavo-ros-opensource/
├── src/
│   ├── ocs2/                            # OCS2 最优控制框架（核心）
│   │   ├── ocs2_core/                   #   核心算法库
│   │   ├── ocs2_mpc/                    #   MPC 模块
│   │   ├── ocs2_sqp/                    #   SQP 求解器
│   │   ├── ocs2_robotic_assets/         #   机器人模型资产
│   │   └── ocs2_pinocchio_interface/    #   Pinocchio 动力学接口
│   │
│   ├── humanoid-control/                # 人形机器人控制
│   │   ├── humanoid_controllers/        #   全身控制器（MPC+WBC）
│   │   ├── humanoid_estimation/         #   状态估计
│   │   ├── humanoid_wbc/                #   全身阻抗控制
│   │   └── humanoid_mpc/                #   模型预测控制
│   │
│   ├── humanoid-wheel-control/          # 轮臂机器人控制
│   │   ├── humanoid_wheel_controllers/  #   轮臂全身控制器
│   │   └── humanoid_wheel_mpc/          #   轮臂 MPC
│   │
│   ├── kuavo_sdk/                       # Python SDK（用户接口）
│   ├── kuavo_humanoid_sdk/              # 人形机器人 SDK
│   ├── kuavo_humanoid_sdk_js/           # JavaScript SDK
│   ├── kuavo_humanoid_websocket_sdk/    # WebSocket 通信 SDK
│   │
│   ├── kuavo_msgs/                      # ROS 消息 & 服务定义
│   ├── kuavo_common/                    # 通用工具库
│   ├── kuavo_solver/                    # 运动学/动力学求解
│   ├── kuavo_assets/                    # 机器人 URDF 模型
│   │
│   ├── kuavo_mapping/                   # 建图与导航
│   ├── kuavo_monitor/                   # 监控面板
│   ├── kuavo_led/                       # LED 控制
│   ├── kuavo_arm_collision_check/       # 手臂碰撞检测
│   ├── kuavo-isaac-sim/                 # Isaac Sim 仿真接口
│   ├── kuavo_wheel/                     # 轮式底盘控制
│   │
│   ├── manipulation_nodes/              # 操作节点（抓取/放置）
│   ├── hand_eye_calibration/            # 手眼标定
│   ├── demo/                            # 示例与演示
│   ├── automatic_test/                  # 自动化测试脚本
│   │
│   ├── elevation_mapping/               # 高程建图
│   ├── robot_localization/              # 机器人定位
│   ├── ros_audio/                       # 语音交互
│   ├── leju_utils/                      # 乐聚工具库
│   ├── lcm_msg/                         # LCM 消息定义
│   ├── gazebo/                          # Gazebo 仿真
│   └── mujoco/                          # MuJoCo 仿真
│
├── docker/                              # Docker 脚本
├── .gitignore
└── README.md
```

---

## 核心模块说明

### 1. OCS2 最优控制框架（`src/ocs2/`）

基于 ETH Zurich 的 OCS2 框架，提供：

- **ocs2_core**：核心类型定义、约束、代价函数接口
- **ocs2_mpc**：MPC 滚动时域优化求解
- **ocs2_sqp**：序列二次规划求解器
- **ocs2_pinocchio_interface**：基于 Pinocchio 的刚体动力学接口

### 2. 控制器模块（`src/humanoid-control/`）

| 模块 | 说明 |
|------|------|
| `humanoid_controllers` | 全身控制器入口，整合 MPC + WBC |
| `humanoid_mpc` | 模型预测控制，计算最优足底力与质心轨迹 |
| `humanoid_wbc` | 全身阻抗控制，将 MPC 输出分配为关节力矩 |
| `humanoid_estimation` | 基于 IMU+关节编码器的状态估计（BKF/线性卡尔曼） |

### 3. SDK 接口（`src/kuavo_sdk/`）

提供 Python 层面的机器人控制 API，支持：

- 关节位置/速度/力矩控制
- 手部抓取控制（`controlLejuClaw`）
- 手臂轨迹规划（贝塞尔曲线 / 三次样条）
- 语音合成（`SpeechSynthesis`）
- LED 灯效控制
- 步态切换与模式调度

### 4. 消息定义（`src/kuavo_msgs/`）

定义了所有 ROS 消息和服务接口，包括：

- **消息**：机器人状态 (`robotState`)、关节数据 (`jointData`)、MPC 状态 (`mpc_state`)、足端轨迹 (`footPoseTargetTrajectories`) 等
- **服务**：步态切换 (`switchController`)、手臂控制 (`changeArmCtrlMode`)、轨迹规划 (`planArmTrajectoryBezierCurve`) 等

---

## 编译与运行

### 编译指定模块

```bash
# 编译全部
catkin build

# 仅编译控制器
catkin build humanoid_controllers

# 编译特定包（不含依赖）
catkin build --no-deps kuavo_sdk

# 清理并重新编译
catkin clean humanoid_controllers
catkin build humanoid_controllers
```

### 运行 Gazebo 仿真

```bash
source devel/setup.bash

# 启动 Gazebo 仿真环境
roslaunch kuavo_gazebo kuavo_gazebo.launch

# 启动控制器
roslaunch humanoid_controllers load_controller.launch
```

### 运行 MuJoCo 仿真

```bash
source devel/setup.bash

# 启动 MuJoCo 仿真
roslaunch mujoco_ros mujoco_sim.launch
```

---

## 常用命令

### 机器人模式切换

```bash
# 获取可用控制器列表
rosservice call /getControllerList

# 切换到指定控制器
rosservice call /switchController "name: 'walking'"

# 切换到下一个控制器
rosservice call /switchToNextController
```

### 手臂控制

```bash
# 切换手臂控制模式
rosservice call /changeArmCtrlMode "mode: 1"

# 执行手臂动作
rosservice call /ExecuteArmAction "{action_name: 'grasp'}"

# 手臂轨迹规划（贝塞尔曲线）
rosservice call /planArmTrajectoryBezierCurve "..."
```

### 手部控制

```bash
# 控制灵巧手
rostopic pub /dexhand_command kuavo_msgs/dexhandCommand "..."

# 控制夹爪
rosservice call /controlLejuClaw "{position: 100, speed: 50}"
```

### 建图导航

```bash
# 开始建图
rosservice call /StartMapping

# 保存地图
rosservice call /SaveMap "{map_name: 'my_map'}"

# 加载已有地图
rosservice call /LoadMap "{map_name: 'my_map'}"

# 导航到任务点
rosservice call /NavigateToTaskPoint "{task_point_id: 1}"
```

### 语音交互

```bash
# 语音合成
rosservice call /SpeechSynthesis "{text: '你好，我是Kuavo机器人'}"
```

---

## 测试与调试

### 自动化测试

```bash
# 运行走路测试
roslaunch automatic_test test_robot_walk.launch

# 运行半步测试（上身 API 测试）
roslaunch automatic_test test_half_body.launch

# 手臂轨迹测试
roslaunch automatic_test half_body_arm_traj_control.launch

# 运行 VR 测试套装
cd src/automatic_test/automatic_test/scripts/automatic_VR_test/
bash start_VR_test.sh
```

### 常见问题排查

| 问题 | 解决方案 |
|------|----------|
| `unknown build type` | 在 `package.xml` 添加 `<build_type condition="$ROS_VERSION == 1">catkin</build_type>` |
| 找不到 `apriltag_ros` | `sudo apt install ros-noetic-apriltag-ros` |
| LCM 找不到 | 创建 `CATKIN_IGNORE` 或硬编码 LCM 路径至 `CMakeLists.txt` |
| Drake 依赖失败 | Drake 非必须，可在对应包添加 `CATKIN_IGNORE` 跳过 |
| 找不到 `as` 编译器 | 添加 `-DCMAKE_ASM_COMPILER=/usr/bin/as` |
| Docker 权限拒绝 | `sudo usermod -aG docker $USER` 后重新登录 |

---

> 更多技术细节请参阅各模块目录下的文档或联系乐聚机器人技术支持。
