# Livox ROS Driver2 - Mid-360 Setup Guide

本仓库记录了在 Ubuntu 20.04 + ROS Noetic 环境下配置和运行 Livox Mid-360 激光雷达的完整流程。

## 环境信息

- **OS**: Ubuntu 20.04
- **ROS**: Noetic
- **LiDAR**: Livox Mid-360

## 目录结构

```
ws_livox/
├── src/
│   ├── Livox-SDK2/              # Livox SDK2 源码
│   └── livox_ros_driver2/       # Livox ROS2 驱动（兼容 ROS1）
├── build/                       # CMake 构建目录
├── devel/                       # ROS devel 目录
└── install/                     # ROS install 目录
```

## 1. 环境准备

### 1.1 安装依赖

```bash
sudo apt update
sudo apt install cmake build-essential -y
```

### 1.2 安装 ROS Noetic

参考 [ROS Noetic 安装指南](https://wiki.ros.org/noetic/Installation/Ubuntu)

### 1.3 克隆代码

```bash
mkdir -p ~/ws_livox/src
cd ~/ws_livox/src

# 克隆 Livox-SDK2
git clone https://github.com/Livox-SDK/Livox-SDK2.git

# 克隆 livox_ros_driver2
git clone https://github.com/Livox-SDK/livox_ros_driver2.git
```

## 2. 编译 Livox-SDK2

Livox ROS Driver2 依赖 Livox-SDK2 提供的静态库 `liblivox_lidar_sdk_static.a`。

```bash
cd ~/ws_livox/src/Livox-SDK2
mkdir build && cd build
cmake .. && make -j$(nproc)
sudo make install
```

安装后文件位置：
- 静态库: `/usr/local/lib/liblivox_lidar_sdk_static.a`
- 动态库: `/usr/local/lib/liblivox_lidar_sdk_shared.so`
- 头文件: `/usr/local/include/livox_lidar_*.h`

## 3. 编译 livox_ros_driver2

```bash
cd ~/ws_livox/src/livox_ros_driver2
source /opt/ros/noetic/setup.sh
./build.sh ROS1
```

编译成功后，可执行文件位于：

```
~/ws_livox/devel/lib/livox_ros_driver2/livox_ros_driver2_node
```

## 4. 网络配置（Mid-360）

### 4.1 硬件连接

Mid-360 通过以太网连接电脑：
- 将雷达网线插入电脑网口
- 给雷达供电（9~36V DC）

### 4.2 配置电脑 IP

Mid-360 默认 IP 为 `192.168.1.12`，电脑需设为同网段。

**方式一：命令行临时配置**

```bash
# 查看网卡名称（如 eth0, enp3s0 等）
ip addr

# 设置静态 IP（替换 eth0 为实际网卡名）
sudo ifconfig eth0 192.168.1.5 netmask 255.255.255.0
```

**方式二：GUI 配置**

Settings → Network → Wired → IPv4 → Manual：
- Address: `192.168.1.5`
- Netmask: `255.255.255.0`

### 4.3 验证连接

```bash
ping 192.168.1.12
```

## 5. 配置文件

Mid-360 配置位于 `src/livox_ros_driver2/config/MID360_config.json`：

```json
{
  "MID360": {
    "host_net_info": {
      "cmd_data_ip": "192.168.1.5",    // 电脑 IP
      "point_data_ip": "192.168.1.5"   // 电脑 IP
    }
  },
  "lidar_configs": [{
    "ip": "192.168.1.12",              // 雷达 IP
    "pcl_data_type": 1,
    "pattern_mode": 0
  }]
}
```

> **注意**：根据实际网络环境修改 `host_net_info` 中的 IP 和 `lidar_configs` 中的雷达 IP。

## 6. 运行驱动

```bash
# 设置环境变量
source ~/ws_livox/devel/setup.bash

# 方式 A：Rviz 可视化（推荐首次使用）
roslaunch livox_ros_driver2 rviz_MID360.launch

# 方式 B：纯数据发布
roslaunch livox_ros_driver2 msg_MID360.launch

# 方式 C：自定义发布频率
roslaunch livox_ros_driver2 rviz_MID360.launch publish_freq:=20.0
```

### 常用 launch 参数

| 参数 | 默认值 | 说明 |
|------|--------|------|
| `publish_freq` | 10.0 | 点云发布频率 (Hz)，最大 100 |
| `multi_topic` | 0 | 0=共用 topic，1=每台雷达独立 topic |
| `xfer_format` | 0 | 0=PointCloud2，1=自定义格式，2=PCL 标准格式 |

### 查看点云数据

```bash
source ~/ws_livox/devel/setup.bash
rostopic list                  # 查看所有 topic
rostopic echo /livox/lidar     # 查看点云数据
rostopic hz /livox/lidar       # 查看发布频率
```

## 7. 常见问题

### 7.1 CMake 报错 `LIVOX_LIDAR_SDK_LIBRARY NOTFOUND`

Livox-SDK2 未编译安装，请参考第 2 节先编译安装 Livox-SDK2。

### 7.2 启动报错 `cannot open shared object file: liblivox_lidar_sdk_shared.so`

将 `/usr/local/lib` 加入库路径：

```bash
export LD_LIBRARY_PATH=${LD_LIBRARY_PATH}:/usr/local/lib
# 或者永久生效：
echo 'export LD_LIBRARY_PATH=${LD_LIBRARY_PATH}:/usr/local/lib' >> ~/.bashrc
source ~/.bashrc
```

### 7.3 Rviz 中看不到点云

1. 确认 Fixed Frame 设为 `livox_frame`
2. 添加 PointCloud2 显示项，Topic 设为 `/livox/lidar`
3. 确认雷达 IP 能 ping 通

### 7.4 ping 不通雷达

1. 检查网线连接
2. 检查雷达是否正常供电
3. 确认电脑 IP 与雷达在同一网段
