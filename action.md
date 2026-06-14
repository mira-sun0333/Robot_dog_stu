# 机器人打太极动作案例

## 编译控制器(可选,不影响仿真运行以及后续操作)

```bash
cd ~/kuavo-ros-opensource && sudo su
catkin build humanoid_controllers
source devel/setup.bash
```

## 终端1：启动下位机程序(仿真运行)

参考README.md中的[启动容器以及仿真环境](README.md)

## 终端2：运行动作播放器节点

```bash
sudo docker exec -it kuavo_container_8e1382eb bash
cd /root/kuavo_ws && source devel/setup.bash
python3 ./src/demo/csv2body_demo/step_player_csv_ocs2.py
```
说明:该仿真环境十分卡,建议使用实机操作