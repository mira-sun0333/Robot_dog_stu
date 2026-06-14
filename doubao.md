# 基于豆包实时语音大模型交互案例

## 测试麦克风是否有用

```bash
source devel/setup.bash
roslaunch kuavo_audio_receiver receive_voice.launch
```

## 新终端1

```bash
source devel/setup.bash
roslaunch kuavo_doubao_model start_communication.launch
```

## 新终端2

```bash
source devel/setup.bash
python3 src/demo/kuavo_doubao_model/start_communication.py
```