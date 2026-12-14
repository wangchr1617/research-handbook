# GPUMD 与 NEP

按学习顺序阅读：[阅读目录](阅读目录.md)。

## 笔记导航

| 笔记 | 适用环境 |
| --- | --- |
| [GPUMD 编译指南](GPUMD编译.md) | Linux 集群 |
| [GPUMD 首个动力学与续算](GPUMD首个动力学与续算.md) | GPU；输入、平衡、能量漂移与续算 |
| [GPUMD 晶体能量、弹性与声子验证](GPUMD晶体能量弹性与声子验证.md) | GPU；能量曲线、应变与简谐声子 |
| [GPUMD 结构、扩散与离子电导](GPUMD结构扩散与离子电导.md) | GPU；RDF、MSD、自扩散和电导 |
| [GPUMD 非平衡传热与界面热导](GPUMD非平衡传热与界面热导.md) | GPU；冷热浴、温度剖面与界面热导 |
| [分子动力学的 CUDA 计时与内存访问](分子动力学的CUDA计时与内存访问.md) | NVIDIA GPU；运行时间、内存和力的数值核对 |
| [NEP-LAMMPS 编译](LAMMPS的NEP插件编译.md) | Linux 集群 |
| [NEP 训练](NEP训练.md) | Linux 集群（GPU 训练） |
| [NEP 整组留出与增量选样](NEP整组留出与增量选样.md) | GPU；按来源分组留出评估与描述符最远点选样 |
| [NEP 解析梯度与多 GPU 训练](NEP解析梯度与多GPU训练.md) | NVIDIA GPU；解析梯度优化、多卡扩展与对照计时 |
| [GPUMD 热导率与谱热流](GPUMD热导率与谱热流.md) | GPU；均匀驱动、线性响应与频谱 |
| [GPUMD 频谱热导率的计算与验证](GPUMD频谱热导率的计算与验证.md) | 通用（Python）/ GPU；HNEMD 与 SHC 的频率轴、窗函数和积分核对 |
| [GPUMD 与声子 BTE 的热导率对照](GPUMD与声子BTE的热导率对照.md) | GPU；phono3py 与 GPUMD 的热导率口径对齐与排查 |
| [声子热输运的热膨胀与散射对照](声子热输运的热膨胀与散射对照.md) | 通用 / GPU；热膨胀、有限温重整化与高阶散射对照 |
| [SOAP 相似性核（Notebook）](SOAP相似性核.ipynb) | Windows / macOS / Linux（Python 与 Jupyter） |

原理与方法演进见 [NEP 与 GPUMD](../机器学习势函数/局域神经网络/NEP与GPUMD.md)，与其他模型的比较见[机器学习势函数专题](../机器学习势函数/README.md)。
