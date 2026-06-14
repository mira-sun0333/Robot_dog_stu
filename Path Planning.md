# 路径轨迹规划案例
## 启动容器参考[启动容器](README.md)
说明:启动机器人程序,并连接到容器中

# 生成轨迹并跟踪
```bash
source devel/setup.bash

# 正方形轨迹跟踪
roslaunch trace_path follow_sqaure_traj.launch

# 圆形轨迹跟踪
roslaunch trace_path follow_circle_traj.launch

# S曲线轨迹跟踪
roslaunch trace_path follow_s_curve_traj.launch
```