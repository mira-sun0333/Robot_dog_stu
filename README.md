# Unitree Go2 ROS2 — CHAMP 配置

> 本仓库包含基于 CHAMP 控制器配置的 Unitree Go2 机器人的 ROS 2 (Humble) 配置文件，包括配置包的开发以及机器人描述模型在 ROS 2 Humble 发行版上的升级。

## Unitree Go2：
<div style="display: flex; gap: 50px;">
  <img src="https://oss-global-cdn.unitree.com/static/c487f93e06954100a44fac4442b94d94_288x238.png" width="250" />
  <img src=".docs/gazebo_launch.png" width="350" /> 
</div>

> 宇树科技（Unitree Robotics）专注于消费级和工业级高性能通用四足机器人与人形机器人、六轴机械臂等的研发、生产和销售。公司高度重视自主研发和技术创新，完全自主研发电机、减速器、控制器、激光雷达以及高性能感知和运动控制算法等机器人核心部件，整合了整个机器人产业链。

## CHAMP 控制器：
![champ](https://raw.githubusercontent.com/chvmp/champ/master/docs/images/robots.gif)

> CHAMP 是一个开源开发框架，用于构建新型四足机器人和开发新的控制算法。该控制框架基于[*"基于模式调制与阻抗控制的层级式高动态运动控制器：在 MIT Cheetah 机器人上的实现"*](https://dspace.mit.edu/handle/1721.1/85490) 。

## 相关资源：
- [Go2 描述文件 (URDF 模型)](https://github.com/unitreerobotics/unitree_ros/tree/master/robots/go2_description) 
- [CHAMP 机器人配置](https://github.com/chvmp/robots)
- [CHAMP 控制器](https://github.com/chvmp/champ)
- [本仓库地址](https://github.com/mira-sun0333/Robot_dog_stu)

## 测试环境：
- Ubuntu 22.04 (ROS2 Humble)

## 当前开发进度：

- ✅ 使用 CHAMP 配置完成 Go2 机器人配置
- ✅ 机器人配置
    - ✅ 移植机器人描述包至 ROS 2
    - ✅ 移植机器人 URDF 至 ROS2（添加新的 ros2_control 标签）
    - ✅ 移植机器人配置文件至 ROS2
    - ✅ 移植机器人启动文件至 ROS2
- ✅ 升级 Go2 描述模型以适配 ROS2 Humble
- ✅ 在 Gazebo 环境中生成 Go2 机器人
- ✅ 纯 RVIZ 演示可用
- ✅ Gazebo 遥控机器人可运行
- ✅ 添加 IMU 和 2D 激光雷达
- ✅ 添加 3D 激光雷达 (Velodyne)
- ❌ SLAM 功能集成
- ❌ Nav2 导航集成

## 1. 安装

### 1.0 安装 ROS 相关依赖：
```bash
sudo apt install ros-humble-gazebo-ros2-control
sudo apt install ros-humble-xacro
sudo apt install ros-humble-robot-localization
sudo apt install ros-humble-ros2-controllers
sudo apt install ros-humble-ros2-control
sudo apt install ros-humble-velodyne
sudo apt install ros-humble-velodyne-gazebo-plugins
sudo apt-get install ros-humble-velodyne-description
```

### 1.1 克隆仓库并安装所有依赖：
    
```bash
sudo apt install -y python3-rosdep
rosdep update

cd <your_ws>/src
git clone https://github.com/mira-sun0333/robot_dog_stu.git
cd <your_ws>
rosdep install --from-paths src --ignore-src -r -y
```

### 1.2 编译工作空间：
```bash
cd <your_ws>
colcon build
. <your_ws>/install/setup.bash
```

## 2. 快速开始

您无需实体机器人即可运行以下演示。请确保已在 ROS2 环境中安装了 ros2_control、Gazebo ROS 和 controller manager 相关包。

### 2.1 Gazebo 演示：启动 Gazebo 仿真环境
```bash
ros2 launch go2_config gazebo.launch.py
```
![Go2 Gazebo 启动](.docs/gazebo_launch.png)

### 2.2 RVIZ 行走演示：同时启动 Gazebo 和 RVIZ
```bash
ros2 launch go2_config gazebo.launch.py rviz:=true
```
![Go2 Gazebo RViz 启动](.docs/gazebo_rviz_launch.png)

### 2.3 运行遥控节点：
```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```
https://github.com/user-attachments/assets/bcfeec70-12c5-49b8-b7a7-da4fa9b6dea5

### 2.4 Go2 Velodyne 配置 Gazebo 演示：启动 Gazebo 仿真环境
```bash
ros2 launch go2_config gazebo_velodyne.launch.py 
```
![Go2 Velodyne Gazebo 启动](.docs/gazebo_velodyne_launch.png)

### 2.5 Go2 Velodyne 配置行走/点云演示 (RVIZ)：同时启动 Gazebo 和 RVIZ
```bash
ros2 launch go2_config gazebo_velodyne.launch.py rviz:=true
```

> 注意：将点云话题设置为 `/velodyne_points`

![Go2 Velodyne Gazebo RViz 启动](.docs/gazebo_velodyne_rviz_launch.png)

### 2.6 Go2 Hokuyo 2D 激光雷达配置 Gazebo 演示：启动 Gazebo 仿真环境

> 提示：如需使用 2D 激光雷达替代 3D Velodyne 激光雷达，请在 `robots/description/go2_description/xacro/robot_VLP.xacro` 文件中注释掉 `<xacro:include filename="$(find go2_description)/xacro/velodyne.xacro"/>` ，并取消注释 `<xacro:include filename="$(find go2_description)/xacro/laser.xacro"/>` 。

```bash
ros2 launch go2_config gazebo_velodyne.launch.py 
```

同时启动 Gazebo 和 RVIZ：
```bash
ros2 launch go2_config gazebo_velodyne.launch.py rviz:=true
```

## 3. 步态参数调节

机器人的步态配置文件位于 `<my_robot_config>/gait/gait.yaml` 中。

![CHAMP 配置助手](https://raw.githubusercontent.com/chvmp/champ_setup_assistant/master/docs/images/gait_parameters.png)

- **膝关节朝向** — 膝关节的弯曲方向。可以配置机器人采用以下朝向： `.>>` `.><` `.<<` `.<>` 其中点号表示机器人的前方。

- **最大 X 轴线速度** （米/秒）— 机器人前进/后退的最大速度。

- **最大 Y 轴线速度** （米/秒）— 机器人横向移动的最大速度。

- **最大 Z 轴角速度** （弧度/秒）— 机器人旋转的最大速度。

- **支撑相持续时间** （秒）— 每条腿在行走时在地面上停留的时间。如果不确定，可以设置为默认值 0.25。支撑相持续时间越长，位移偏离参考点的距离就越大。

- **腿部摆动高度** （米）— 摆动相的轨迹高度。

- **腿部支撑高度** （米）— 支撑相的轨迹深度。

- **机器人行走高度** （米）— 行走时髋关节到地面的距离。请注意，将此参数设置过高可能导致机器人不稳定。

- **质心 X 轴偏移** （米）— 使用此参数沿 X 轴移动参考点。当质心不在机器人中间（从前髋到后髋）时，可用于补偿重量分布。例如，如果发现机器人后部较重，可设置负值将参考点向后移动。

- **里程计缩放系数** — 可以将此参数作为乘数，用于修正开环系统中计算出的速度值，以补偿里程计误差。通常该值范围在 1.0 到 1.20 之间。

## 参与贡献

欢迎贡献！请随时提交 Pull Request。

1. Fork 本仓库
2. 创建您的功能分支 (`git checkout -b feature/AmazingFeature`)
3. 提交您的更改 (`git commit -m 'feat: 添加某某功能'`)
4. 推送到分支 (`git push origin feature/AmazingFeature`)
5. 创建 Pull Request

## 致谢

本项目基于以下开源项目构建并融入了它们的工作成果：

* [宇树科技 (Unitree Robotics)](https://github.com/unitreerobotics/unitree_ros) — 提供 Go2 机器人描述文件 (URDF 模型)。
* [CHAMP](https://github.com/chvmp/champ) — 提供四足机器人控制器框架。
* [CHAMP Robots](https://github.com/chvmp/robots) — 提供机器人配置和设置示例。

感谢以上项目的开发者和贡献者的宝贵工作。
