<h1>
  <a href="#"><img alt="MuJoCo" src="banner.png" width="100%"/></a>
</h1>

<p>
  <a href="https://github.com/google-deepmind/mujoco/actions/workflows/build.yml?query=branch%3Amain" alt="GitHub Actions">
    <img src="https://img.shields.io/github/actions/workflow/status/google-deepmind/mujoco/build.yml?branch=main">
  </a>
  <a href="https://mujoco.readthedocs.io/" alt="文档">
    <img src="https://readthedocs.org/projects/mujoco/badge/?version=latest">
  </a>
  <a href="https://github.com/google-deepmind/mujoco/blob/main/LICENSE" alt="许可证">
    <img src="https://img.shields.io/github/license/google-deepmind/mujoco">
  </a>
</p>

**MuJoCo** 是 **Mu**lti-**Jo**int dynamics with **Co**ntact（带接触的多关节动力学）的缩写。它是一个通用物理引擎，旨在促进机器人学、生物力学、图形与动画、机器学习以及其他需要快速精确模拟关节结构与环境的交互的领域的研究与开发。

此仓库由 [Google DeepMind](https://www.deepmind.com/) 维护。

MuJoCo 提供 C API，面向研究人员和开发者。运行时仿真模块经过调优以最大化性能，并基于内置 XML 编译器预先分配的低级数据结构运行。该库包含基于 OpenGL 渲染的本地 GUI 交互式可视化功能。MuJoCo 还提供了大量用于计算物理相关量的工具函数。

我们还提供 [Python 绑定] 和 [Unity] 游戏引擎插件。

## 文档

MuJoCo 的文档可在 [mujoco.readthedocs.io] 找到。下一版本即将推出的功能可在 `latest` 分支的 [更新日志] 中查看。

## 快速入门

有两种简单的方式开始使用 MuJoCo：

1. **在本地运行 `simulate`。**
[该视频](https://www.youtube.com/watch?v=P83tKA1iz2Y) 展示了 `simulate`（MuJoCo 的本地交互式查看器）的屏幕录像。按照文档中 [快速入门] 部分的步骤操作，即可在你的机器上运行 `simulate`。

2. **探索我们的在线 IPython 笔记本。**
如果你是 Python 用户，可以从我们在 Google Colab 上运行的教程笔记本开始：

 - **入门**教程讲解 MuJoCo 基础知识：
   [![在 Colab 中打开](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/google-deepmind/mujoco/blob/main/python/tutorial.ipynb)
 - **模型编辑**教程展示如何以编程方式创建和编辑模型：
   [![在 Colab 中打开](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/google-deepmind/mujoco/blob/main/python/mjspec.ipynb)
 - **rollout** 教程展示如何使用多线程 `rollout` 模块：
   [![在 Colab 中打开](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/google-deepmind/mujoco/blob/main/python/rollout.ipynb)
 - **LQR** 教程合成线性二次型控制器，使人形机器人单腿保持平衡：
   [![在 Colab 中打开](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/google-deepmind/mujoco/blob/main/python/LQR.ipynb)
 - **最小二乘**教程讲解如何使用基于 Python 的非线性最小二乘求解器：
   [![在 Colab 中打开](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/google-deepmind/mujoco/blob/main/python/least_squares.ipynb)
 - **MJX** 教程提供了 [MuJoCo XLA](https://mujoco.readthedocs.io/en/stable/mjx.html)（使用 JAX 编写的 MuJoCo 分支）的使用示例：
   [![在 Colab 中打开](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/google-deepmind/mujoco/blob/main/mjx/tutorial.ipynb)
 - **可微分物理**教程利用 MuJoCo 物理步骤自动推导的解析梯度来训练运动策略：
   [![在 Colab 中打开](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/google-deepmind/mujoco/blob/main/mjx/training_apg.ipynb)

## 安装

### 预编译二进制包

GitHub [发布页面] 上提供了版本化的预编译二进制包，支持 Linux（x86-64 和 AArch64）、Windows（仅 x86-64）和 macOS（通用版）。这是推荐的使用方式。

### 从源码构建

希望从源码构建 MuJoCo 的用户应参考文档中 [从源码构建] 部分。但请注意，`main` 分支的最新提交可能不稳定。

### Python（>= 3.10）

原生 Python 绑定已预打包 MuJoCo 副本，可通过 [PyPI] 安装：

```bash
pip install mujoco
```

注意：预构建的 Linux wheel 包目标为 `manylinux2014`，兼容的发行版请参见 [此处](https://github.com/pypa/manylinux)。有关从源码构建绑定等更多信息，请参阅文档中 [Python 绑定] 部分。

## 版本管理

我们目标在每月第一周发布 MuJoCo。自 3.5.0 版本起，版本控制标准已改为改进版语义化版本控制，详见 [VERSIONING.md](VERSIONING.md)。

## 贡献指南

我们欢迎社区参与：提问、求助、Bug 报告和功能请求。要了解更多关于 Bug 报告、功能请求及更具挑战性的贡献，请参阅 [贡献者指南](CONTRIBUTING.md) 和 [代码规范](STYLEGUIDE.md)。

## 提问

欢迎通过 GitHub
["寻求帮助" 讨论区](https://github.com/google-deepmind/mujoco/discussions/categories/asking-for-help)
提出问题或寻求帮助，请聚焦于特定的问题。

## Bug 报告和功能请求

GitHub [Issues](https://github.com/google-deepmind/mujoco/issues) 专门用于 Bug 报告、功能请求和其他与开发相关的事务。

## 相关软件

MuJoCo 是众多环境包的核心基础。下面列出了一些绑定和转换工具。

### 绑定

这些包为不同语言的用户提供了访问 MuJoCo 功能的能力：

#### 官方绑定：

- [Python 绑定](https://mujoco.readthedocs.io/en/stable/python.html)
  - [dm_control](https://github.com/google-deepmind/dm_control)，Google DeepMind 的相关环境技术栈，包含 [PyMJCF](https://github.com/google-deepmind/dm_control/blob/main/dm_control/mjcf/README.md)，一个用于程序化操作 MuJoCo 模型的模块。
- [JavaScript 绑定和 WebAssembly 支持](/wasm/README.md)（受 [stillonearth](https://github.com/stillonearth) 和 [zalo](https://github.com/zalo) 社区项目的启发；[mjswan](https://github.com/ttktjmt/mjswan) 在此基础上扩展了实时策略控制、交互式施加力等功能）。
- [C# 绑定和 Unity 插件](https://mujoco.readthedocs.io/en/stable/unity.html)

#### 第三方绑定：

- **MATLAB Simulink**：[Simulink Blockset for MuJoCo Simulator](https://github.com/mathworks-robotics/mujoco-simulink-blockset)，作者 [Manoj Velmurugan](https://github.com/vmanoj1996)。
- **Swift**：[swift-mujoco](https://github.com/liuliu/swift-mujoco)
- **Java**：[mujoco-java](https://github.com/CommonWealthRobotics/mujoco-java)
- **Julia**：[MuJoCo.jl](https://github.com/JamieMair/MuJoCo.jl)
- **Rust**：[MuJoCo-rs](https://github.com/davidhozic/mujoco-rs)

### 转换工具

- **OpenSim**：[MyoConverter](https://github.com/MyoHub/myoconverter) 将 OpenSim 模型转换为 MJCF 格式。
- **SDFormat**：[gz-mujoco](https://github.com/gazebosim/gz-mujoco/) 是一个 SDFormat <-> MJCF 双向转换工具。
- **OBJ**：[obj2mjcf](https://github.com/kevinzakka/obj2mjcf)，一个将复合 OBJ 文件转换为可加载 MJCF 模型的脚本。
- **Onshape**：[Onshape to Robot](https://github.com/rhoban/onshape-to-robot)，将 [Onshape](https://www.onshape.com/en/) CAD 装配体转换为 MJCF。

## 引用

如果你在已发表的研究中使用了 MuJoCo，请引用：

```
@inproceedings{todorov2012mujoco,
  title={MuJoCo: A physics engine for model-based control},
  author={Todorov, Emanuel and Erez, Tom and Tassa, Yuval},
  booktitle={2012 IEEE/RSJ International Conference on Intelligent Robots and Systems},
  pages={5026--5033},
  year={2012},
  organization={IEEE},
  doi={10.1109/IROS.2012.6386109}
}
```

## 许可证与免责声明

版权所有 2021 DeepMind Technologies Limited。

盒子碰撞代码（[`engine_collision_box.c`](https://github.com/google-deepmind/mujoco/blob/main/src/engine/engine_collision_box.c)）版权所有 2016 Svetoslav Kolev。

`doc` 目录中的 ReStructuredText 文档、图片和视频均依照 Creative Commons Attribution 4.0（CC BY 4.0）许可协议提供。你可以在 https://creativecommons.org/licenses/by/4.0/legalcode 获取该许可证的副本。

源代码依照 Apache License, Version 2.0 许可。你可以在 https://www.apache.org/licenses/LICENSE-2.0 获取该许可证的副本。

这不是一个由 Google 官方支持的产品。

[从源码构建]: https://mujoco.readthedocs.io/en/latest/programming#building-from-source
[快速入门]: https://mujoco.readthedocs.io/en/latest/programming#getting-started
[Unity]: https://unity.com/
[发布页面]: https://github.com/google-deepmind/mujoco/releases
[mujoco.readthedocs.io]: https://mujoco.readthedocs.io
[更新日志]: https://mujoco.readthedocs.io/en/latest/changelog.html
[Python 绑定]: https://mujoco.readthedocs.io/en/stable/python.html#python-bindings
[PyPI]: https://pypi.org/project/mujoco/
