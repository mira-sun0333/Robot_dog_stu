# ROS 2 + Ignition Gazebo + CHAMP 四足机器人仿真开发指南

> **用途**：未来用 AI 重新搭建类似项目时，参考本文档可以一次写成，避免反复踩坑。
>
> **适用场景**：ROS 2 Humble + Ignition Gazebo (Fortress) + CHAMP SDK + xacro/URDF 四足机器人仿真。

---

## 一、核心架构概览

```
┌─────────────────────────────────────────────────────────┐
│                     Launch File                         │
│  gazebo_sim_world.launch.py                            │
├─────────────────────────────────────────────────────────┤
│  1. gz_sim.launch.py      → 启动 Gazebo 仿真世界        │
│  2. description.launch.py  → robot_state_publisher      │
│  3. ros_gz_sim create     → 在 Gazebo 中 spawn 机器人   │
│  4. ros_gz_bridge          → 桥接 Gazebo↔ROS2 数据      │
│  5. quadruped_controller   → CHAMP 步态规划             │
│  6. state_estimation       → CHAMP 状态估计             │
│  7. controller_manager     → 加载 ros2_control 控制器   │
│  8. teleop_twist_keyboard  → 键盘遥控(手动新终端运行)    │
└─────────────────────────────────────────────────────────┘
```

### 关键依赖包

| 包名 | 作用 |
|------|------|
| `go2_description` | xacro/URDF 机器人模型 + robot_state_publisher |
| `go2_config` | CHAMP 配置 (joints.yaml, links.yaml, gait.yaml) + ros2_control 配置 |
| `demo_gazebo_sim` | 主 launch 文件 + world 文件 |
| `champ_base` | CHAMP 步态规划、状态估计核心节点 |
| `ros_gz_sim` | Gazebo 启动与模型 spawn |
| `ros_gz_bridge` | Gazebo ↔ ROS 2 数据桥接 |
| `gz_ros2_control` | Ignition Gazebo 的 ros2_control 插件 |

---

## 二、必须遵守的铁律（每次必犯的错误）

### 🔴 错误 1：Launch 文件中传递 XML/URDF 字符串时未用 `ParameterValue(value, value_type=str)`

**症状**：
```
[ERROR] [launch]: Caught exception ... Failed to convert '<?xml version="1.0" ?>'
```

**原因**：ROS 2 launch 默认尝试将参数值解析为 YAML。XML 内容以 `<` 开头，YAML 解析器无法处理。

**正确写法**：

```python
from launch.substitutions import Command
from launch_ros.parameter_descriptions import ParameterValue

# ❌ 错误
{"robot_description": Command(["xacro ", model_path])}

# ✅ 正确 —— 必须加 value_type=str
{"robot_description": ParameterValue(
    Command(["xacro ", model_path]),
    value_type=str
)}
```

**影响范围**：凡是参数值是 XML/URDF 字符串的地方都必须这样做：
- `robot_state_publisher` 的 `robot_description` 参数
- CHAMP `quadruped_controller_node` 的 `urdf` 参数
- CHAMP `state_estimation_node` 的 `urdf` 参数

---

### 🔴 错误 2：每个腿的 xacro macro 中放了独立的 `<ros2_control>` 标签

**症状**：Gazebo 崩溃 (SIGKILL)，无报错直接退出。

**原因**：`gz_ros2_control` 加载时发现 URDF 中有多个 `<ros2_control>` 系统，每个系统只有 3 个关节。而 `joint_trajectory_controller` 期望在一个系统中管理全部 12 个关节。多个独立系统导致控制器无法正常工作，甚至让 Gazebo 直接崩溃。

**正确做法**：

1. **`leg.xacro`** —— 只定义 link 和 joint，**不放 `<ros2_control>`**
2. **`robot.xacro`** —— 在所有腿实例化之后，放 **一个统一的** `<ros2_control>` 标签，包含全部 12 个关节：

```xml
<!-- leg.xacro —— 纯结构，没有 ros2_control -->
<xacro:macro name="leg" params="name ...">
    <joint name="${name}_hip_joint" type="revolute">...</joint>
    <link name="${name}_hip_link">...</link>
    <joint name="${name}_upper_leg_joint" type="revolute">...</joint>
    <link name="${name}_upper_leg_link">...</link>
    <joint name="${name}_lower_leg_joint" type="revolute">...</joint>
    <link name="${name}_lower_leg_link">...</link>
    <joint name="${name}_foot_joint" type="fixed">...</joint>
    <link name="${name}_foot_link">...</link>
</xacro:macro>
```

```xml
<!-- robot.xacro —— 所有腿实例化后，统一的 ros2_control -->
<xacro:leg name="rf" .../>
<xacro:leg name="lf" .../>
<xacro:leg name="rh" .../>
<xacro:leg name="lh" .../>

<ros2_control name="GazeboSimSystem" type="system">
    <hardware>
        <plugin>gz_ros2_control/GazeboSimSystem</plugin>
    </hardware>
    <!-- 全部 12 个可驱动关节 -->
    <joint name="lf_hip_joint">
        <command_interface name="effort"/>
        <state_interface name="position"/>
        <state_interface name="velocity"/>
    </joint>
    <!-- ... 其余 11 个关节 ... -->
</ros2_control>
```

**设计原则**：一个机器人 = 一个 `<ros2_control>` 系统。

---

### 🔴 错误 3：忘记配置 `ros_gz_bridge`

**症状**：Gazebo 在运行，但 `/imu/data`、`/odom`、`/clock` 等 ROS 2 topic 没有数据。

**原因**：Ignition Gazebo 的原生 topic 不会自动变成 ROS 2 topic，必须通过 `ros_gz_bridge` 显式桥接。

**正确写法**：

```python
bridge = Node(
    package="ros_gz_bridge",
    executable="parameter_bridge",
    arguments=[
        # 格式: <gazebo_topic>@<ros_msg>@<gz_msg>
        f"/model/{model_name}/odometry@nav_msgs/msg/Odometry@ignition.msgs.Odometry",
        f"/world/{world_name}/model/{model_name}/link/imu_link/sensor/imu_sensor/imu@sensor_msgs/msg/Imu@ignition.msgs.IMU",
        f"/world/{world_name}/clock@rosgraph_msgs/msg/Clock@ignition.msgs.Clock",
    ],
    remappings=[
        # 把 Gazebo 的长 topic 名映射到标准 ROS topic
        (f"/model/{model_name}/odometry", "/odom/ground_truth"),
        (f"/world/{world_name}/model/{model_name}/link/imu_link/sensor/imu_sensor/imu", "/imu/data"),
        (f"/world/{world_name}/clock", "/clock"),
    ],
    output="screen",
)
```

**bridge topic 格式**：
```
/<gazebo_topic>@<ROS_msg_type>@<Gazebo_msg_type>
```

注意 IMU topic 的完整路径很长，必须从 URDF 的 sensor 层级推导：
```
/world/{world_name}/model/{model_name}/link/{link_name}/sensor/{sensor_name}/imu
```

---

### 🔴 错误 4：`gz_ros2_control` 不会自动 spawn 控制器

**症状**：Gazebo 和机器人正常加载，但 `ros2 control list_controllers` 显示没有 active 控制器，`/joint_states` 也没有数据。

**原因**：`gz_ros2_control` 只加载硬件接口，控制器的加载需要 `controller_manager` 的 spawner 节点显式触发。

**正确做法**：使用 `controller_manager` spawner 加载控制器，并用 `RegisterEventHandler` + `TimerAction` 确保时序正确：

```python
from launch.actions import RegisterEventHandler, TimerAction
from launch.event_handlers import OnProcessExit

joint_state_spawner = Node(
    package="controller_manager",
    executable="spawner",
    arguments=["joint_states_controller", "--controller-manager", "/controller_manager"],
    parameters=[{"use_sim_time": True}],
)

trajectory_spawner = Node(
    package="controller_manager",
    executable="spawner",
    arguments=["joint_group_effort_controller", "--controller-manager", "/controller_manager"],
    parameters=[{"use_sim_time": True}],
)

# 关键：等机器人 spawn 完成后，延迟加载控制器
delay_spawners = RegisterEventHandler(
    OnProcessExit(
        target_action=spawn,   # 等 spawn 节点退出（机器人已出现在 Gazebo 中）
        on_exit=[
            TimerAction(period=5.0, actions=[joint_state_spawner]),       # 5秒后加载
            TimerAction(period=6.0, actions=[trajectory_spawner]),        # 6秒后加载
        ],
    )
)
```

**时序要点**：
- Gazebo 启动 + 世界加载 →机器人 spawn → `gz_ros2_control` 加载硬件接口 → `controller_manager` 就绪 → spawn 控制器
- 延迟 5-6 秒是为了给 `controller_manager` 充分的初始化时间

---

### 🔴 错误 5：`champ_teleop` 依赖 xterm，改用 `teleop_twist_keyboard`

**症状**：`champ_teleop` 找不到 xterm，启动报错。

**正确做法**：CHAMP 标准接口只需要 `/cmd_vel` topic，用 ROS 2 内置的键盘节点即可：

```bash
# 不要放在 launch 文件里，在新终端手动运行
ros2 run teleop_twist_keyboard teleop_twist_keyboard
```

并在 CHAMP 控制器中做 remap：
```python
quadruped_controller = Node(
    ...,
    remappings=[("/cmd_vel/smooth", "/cmd_vel")],
)
```

---

### 🔴 错误 6：ros2_control YAML 配置的关节名必须与 URDF 完全一致

**正确配置示例** — `ros_control.yaml`：

```yaml
controller_manager:
  ros__parameters:
    use_sim_time: True
    update_rate: 250

    joint_states_controller:
      type: joint_state_broadcaster/JointStateBroadcaster

    joint_group_effort_controller:
      type: joint_trajectory_controller/JointTrajectoryController

joint_group_effort_controller:
  ros__parameters:
    use_sim_time: True
    joints:
        - lf_hip_joint
        - lf_upper_leg_joint
        - lf_lower_leg_joint
        - rf_hip_joint
        - rf_upper_leg_joint
        - rf_lower_leg_joint
        - lh_hip_joint
        - lh_upper_leg_joint
        - lh_lower_leg_joint
        - rh_hip_joint
        - rh_upper_leg_joint
        - rh_lower_leg_joint
    command_interfaces:
      - effort
    state_interfaces:
      - position
      - velocity
    gains:
      lf_hip_joint        : {p: 100.0, i: 0.2, d: 1.0, i_clamp: 2.5, ff_velocity_scale: 1.0}
      lf_upper_leg_joint  : {p: 100.0, i: 0.2, d: 1.0, i_clamp: 2.5, ff_velocity_scale: 1.0}
      # ... 每个关节都要有 gains
```

**检查清单**：
- [ ] yaml 中的 `joints` 列表与 URDF 中 `<ros2_control>` 的 joint name 完全一致
- [ ] `command_interfaces` 与 URDF 中声明的 command_interface 一致（effort/position/velocity）
- [ ] `state_interfaces` 与 URDF 一致
- [ ] 每个 joint 都有对应的 `gains` 条目

---

## 三、CHAMP 配置文件结构

CHAMP 需要三组 YAML 配置文件，这些文件的格式是固定的：

### 1. `joints.yaml` — 关节映射
```yaml
/**:
  ros__parameters:
    joints_map:
      left_front:   [lf_hip_joint, lf_upper_leg_joint, lf_lower_leg_joint, lf_foot_joint]
      right_front:  [rf_hip_joint, rf_upper_leg_joint, rf_lower_leg_joint, rf_foot_joint]
      left_hind:    [lh_hip_joint, lh_upper_leg_joint, lh_lower_leg_joint, lh_foot_joint]
      right_hind:   [rh_hip_joint, rh_upper_leg_joint, rh_lower_leg_joint, rh_foot_joint]
```

### 2. `links.yaml` — 连杆映射
```yaml
/**:
  ros__parameters:
    links_map:
      base: base_link
      left_front:   [lf_hip_link, lf_upper_leg_link, lf_lower_leg_link, lf_foot_link]
      right_front:  [rf_hip_link, rf_upper_leg_link, rf_lower_leg_link, rf_foot_link]
      left_hind:    [lh_hip_link, lh_upper_leg_link, lh_lower_leg_link, lh_foot_link]
      right_hind:   [rh_hip_link, rh_upper_leg_link, rh_lower_leg_link, rh_foot_link]
```

### 3. `gait.yaml` — 步态参数
```yaml
/**:
  ros__parameters:
    gait:
      knee_orientation: ">>"
      pantograph_leg: false
      odom_scaler: 0.9
      max_linear_velocity_x: 0.3
      max_linear_velocity_y: 0.25
      max_angular_velocity_z: 0.5
      com_x_translation: 0.0
      swing_height: 0.04
      stance_depth: 0.01
      stance_duration: 0.25
      nominal_height: 0.225
```

---

## 四、Gazebo 端 URDF 的 `<gazebo>` 扩展

在 `gazebo.xacro` 中必须配置两项：

### 4.1 gz_ros2_control 插件
```xml
<gazebo>
    <plugin filename="gz_ros2_control-system" name="gz_ros2_control::GazeboSimROS2ControlPlugin">
        <parameters>$(find go2_config)/config/ros_control/ros_control.yaml</parameters>
    </plugin>
</gazebo>
```

### 4.2 IMU 传感器
```xml
<gazebo reference="imu_link">
    <sensor name="imu_sensor" type="imu">
        <always_on>true</always_on>
        <update_rate>100</update_rate>
        <imu>
            <angular_velocity>
                <x><noise type="gaussian"><mean>0.0</mean><stddev>2e-4</stddev></noise></x>
                <!-- y, z ... -->
            </angular_velocity>
            <linear_acceleration>
                <x><noise type="gaussian"><mean>0.0</mean><stddev>1.7e-2</stddev></noise></x>
                <!-- y, z ... -->
            </linear_acceleration>
        </imu>
    </sensor>
</gazebo>
```

### 4.3 足底摩擦和碰撞参数
```xml
<gazebo reference="trunk">
    <mu1>0.2</mu1><mu2>0.2</mu2>
    <kp>10000.0</kp><kd>1.0</kd>
</gazebo>
<gazebo reference="lf_foot_link">
    <mu1>0.6</mu1><mu2>0.6</mu2>
    <self_collide>1</self_collide>
    <kp>10000.0</kp><kd>1.0</kd>
</gazebo>
```
**注意**：足底摩擦 (`mu1/mu2`) 应设为 0.6 左右，防止打滑。

---

## 五、完整的主 Launch 文件模板

```python
import os
from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import IncludeLaunchDescription, RegisterEventHandler, TimerAction
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue


def generate_launch_description():

    this_pkg = get_package_share_directory("demo_gazebo_sim")
    go2_desc_pkg = get_package_share_directory("go2_description")
    go2_config_pkg = get_package_share_directory("go2_config")
    pkg_ros_gz_sim = get_package_share_directory("ros_gz_sim")
    world_file = os.path.join(this_pkg, "world", "house.sdf")

    world_name = "empty"       # 从 world 文件中的 <world name="..."> 获取
    model_name = "go2"

    # 配置路径
    default_model_path = os.path.join(go2_desc_pkg, "xacro", "robot.xacro")
    joints_config = os.path.join(go2_config_pkg, "config", "joints", "joints.yaml")
    links_config = os.path.join(go2_config_pkg, "config", "links", "links.yaml")
    gait_config = os.path.join(go2_config_pkg, "config", "gait", "gait.yaml")

    # 1. Gazebo 世界
    gz_sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(pkg_ros_gz_sim, "launch", "gz_sim.launch.py")),
        launch_arguments={"gz_args": "-r " + world_file}.items(),
    )

    # 2. robot_state_publisher (通过 description.launch.py)
    go2_desc = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            os.path.join(go2_desc_pkg, "launch", "description.launch.py")),
        launch_arguments={"use_sim_time": "true"}.items(),
    )

    # 3. Spawn 机器人
    spawn = Node(
        package="ros_gz_sim",
        executable="create",
        arguments=["-name", model_name, "-x", "0", "-y", "0", "-z", "0.5",
                   "-topic", "/robot_description"],
        output="screen",
    )

    # 4. ros_gz_bridge
    bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        arguments=[
            f"/model/{model_name}/odometry@nav_msgs/msg/Odometry@ignition.msgs.Odometry",
            f"/world/{world_name}/model/{model_name}/link/imu_link/sensor/imu_sensor/imu@sensor_msgs/msg/Imu@ignition.msgs.IMU",
            f"/world/{world_name}/clock@rosgraph_msgs/msg/Clock@ignition.msgs.Clock",
        ],
        remappings=[
            (f"/model/{model_name}/odometry", "/odom/ground_truth"),
            (f"/world/{world_name}/model/{model_name}/link/imu_link/sensor/imu_sensor/imu", "/imu/data"),
            (f"/world/{world_name}/clock", "/clock"),
        ],
        output="screen",
    )

    # 5. CHAMP 步态控制器
    quadruped_controller = Node(
        package="champ_base",
        executable="quadruped_controller_node",
        output="screen",
        parameters=[
            {"use_sim_time": True},
            {"gazebo": True},
            {"publish_joint_states": True},
            {"publish_joint_control": True},
            {"publish_foot_contacts": False},
            {"joint_controller_topic": "joint_group_effort_controller/joint_trajectory"},
            {"urdf": ParameterValue(     # ⚠️ 必须 value_type=str
                Command(["xacro ", default_model_path]),
                value_type=str
            )},
            joints_config,
            links_config,
            gait_config,
        ],
        remappings=[("/cmd_vel/smooth", "/cmd_vel")],
    )

    # 6. CHAMP 状态估计
    state_estimator = Node(
        package="champ_base",
        executable="state_estimation_node",
        output="screen",
        parameters=[
            {"use_sim_time": True},
            {"orientation_from_imu": False},
            {"use_foot_contacts": False},
            {"urdf": ParameterValue(     # ⚠️ 必须 value_type=str
                Command(["xacro ", default_model_path]),
                value_type=str
            )},
            joints_config,
            links_config,
            gait_config,
        ],
    )

    # 7. 控制器 spawner (延迟加载)
    joint_state_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["joint_states_controller", "--controller-manager", "/controller_manager"],
        parameters=[{"use_sim_time": True}],
    )
    trajectory_spawner = Node(
        package="controller_manager",
        executable="spawner",
        arguments=["joint_group_effort_controller", "--controller-manager", "/controller_manager"],
        parameters=[{"use_sim_time": True}],
    )
    delay_spawners = RegisterEventHandler(
        OnProcessExit(
            target_action=spawn,
            on_exit=[
                TimerAction(period=5.0, actions=[joint_state_spawner]),
                TimerAction(period=6.0, actions=[trajectory_spawner]),
            ],
        )
    )

    return LaunchDescription([
        gz_sim,
        go2_desc,
        spawn,
        bridge,
        quadruped_controller,
        state_estimator,
        delay_spawners,
    ])
```

---

## 六、调试检查清单

启动后，按顺序逐项验证：

```bash
# 1. 检查 Gazebo 是否正常
#    窗口应出现，机器人模型可见

# 2. 检查 topic
ros2 topic list | grep -E "(/joint_states|/cmd_vel|/imu|/odom|/clock)"

# 3. 检查控制器是否加载成功
ros2 control list_controllers
# 期望输出：
# joint_states_controller       active
# joint_group_effort_controller  active

# 4. 检查 joint_states 是否有数据
ros2 topic echo /joint_states --once

# 5. 运行键盘控制（新终端）
ros2 run teleop_twist_keyboard teleop_twist_keyboard

# 6. 检查 cmd_vel 是否到达控制器
ros2 topic echo /joint_group_effort_controller/joint_trajectory --once
```

---

## 七、环境注意事项

1. **每次新终端需要 source**：
   ```bash
   source /opt/ros/humble/setup.bash
   source ~/my_dog_ws/install/setup.bash
   ```

2. **避免环境污染**：不要同时 source 多个不同工作空间的 setup.bash，会导致包找不到。

3. **Gazebo 进程清理**：测试过程中会积累多个 Gazebo 窗口，记得杀掉：
   ```bash
   pkill -9 -f "gz sim" && pkill -9 -f gzserver && pkill -9 -f gzclient
   ```

4. **重新编译**：
   ```bash
   cd ~/my_dog_ws
   colcon build --symlink-install
   source install/setup.bash
   ```

---

## 八、文件结构参考

```
my_dog_ws/
├── src/
│   ├── go2_description/          # 机器人模型描述
│   │   ├── xacro/
│   │   │   ├── robot.xacro       # 主文件，含统一 ros2_control
│   │   │   ├── leg.xacro         # 腿宏（纯结构，不含 ros2_control）
│   │   │   ├── gazebo.xacro      # Gazebo 插件 + IMU + 碰撞摩擦
│   │   │   ├── const.xacro       # 物理参数常量
│   │   │   └── materials.xacro   # 颜色材质
│   │   ├── launch/
│   │   │   └── description.launch.py  # robot_state_publisher
│   │   └── meshes/               # 3D 模型文件 (.dae)
│   ├── go2_config/               # CHAMP + ros2_control 配置
│   │   └── config/
│   │       ├── joints/joints.yaml
│   │       ├── links/links.yaml
│   │       ├── gait/gait.yaml
│   │       └── ros_control/ros_control.yaml
│   └── demo_gazebo_sim/          # 主 launch + world
│       ├── launch/
│       │   └── gazebo_sim_world.launch.py
│       └── world/
│           └── house.sdf
```

---

**最后更新**：2026-05-05 · 基于本项目的实际踩坑经验总结
