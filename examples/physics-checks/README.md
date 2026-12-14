# 材料物理与模型验证

在普通电脑上复现一组容易误判的现象。例如能级完全相同，电子却落在不同原子上。也可以给两个离子相同的示踪扩散系数，观察它们同向和反向走时的电导差别。

默认输入都是解析模型、人工构造的数组或固定种子的随机游走。电子结构算例还读取仓库已有的 [SSH 参数](../machine-learning/atomistic-models/ssh.json)，请保留相对路径。默认运行不需要 GPU、外部模型、第一性原理程序或网络数据。输出只用于理解公式和检查程序。

## 环境与运行

在独立的 Python 环境里，从手册根目录执行。以下使用 Python 3.9 或更新版本，解释器命令按自己的环境调整。只做数值计算可以省去 Matplotlib。

```bash
python3 -m pip install "numpy>=1.23" "scipy>=1.10" "matplotlib>=3.7"
python3 examples/physics-checks/electronic_states.py
python3 examples/physics-checks/fit_potential.py
python3 examples/physics-checks/thermal_transport.py
python3 examples/physics-checks/lattice_response.py
python3 examples/physics-checks/electrolyte.py
```

五个脚本互相独立，默认只向终端打印结果。下面按代码中的函数名查找对应实验。

| 脚本 | 函数和检查方法 | 对应笔记 |
| --- | --- | --- |
| [electronic_states.py](electronic_states.py) | `bands` 和 `gaussian_dos` 检查每胞总态数为 2。`state_metrics` 检查换位后能级是否不变。`hopping_fit` 比较三种基线。 | [从实空间哈密顿量到能带和态密度](../../notes/机器学习哈密顿量/求解与物理验证/从实空间哈密顿量到能带和态密度.md)、[能带算对了，电子态就一定对吗？](../../notes/机器学习哈密顿量/求解与物理验证/能带与电子态的物理验证.md)、[机器学习哈密顿量的直接预测与残差学习](../../notes/机器学习哈密顿量/求解与物理验证/直接预测与残差学习.md) |
| [electronic_states.py](electronic_states.py) | `dimer_energy` 验证反向畸变等能。`winds_x` 区分跨界和贯通，`ordered_lattice` 比较同样标记下的参与率。 | [Peierls 畸变与晶体中的长短键](../../notes/固体物理基础/Peierls畸变与晶体中的长短键.md)、[从结构有序化到电子态局域化](../../notes/材料应用/相变存储/从结构有序化到电子态局域化.md) |
| [fit_potential.py](fit_potential.py) | `fit_models` 冻结或更新特征参数。`barrier_errors` 给出总能与势垒误差排序相反的例子。 | [通用机器学习势函数的微调](../../notes/机器学习势函数/通用基础势/通用机器学习势函数的微调.md)、[机器学习势函数的适用范围与物性验证](../../notes/机器学习势函数/通用基础势/机器学习势函数的适用范围与物性验证.md) |
| [thermal_transport.py](thermal_transport.py) | `synthetic_block` 生成双峰相关函数，`spectrum` 核对积分，`paired_bands` 复算三组检验，`tensor` 检查旋转前后的主值。 | [GPUMD 频谱热导率的计算与验证](../../notes/GPUMD/GPUMD频谱热导率的计算与验证.md)、[分子动力学结果的统计误差与显著性判断](../../notes/Python/分子动力学结果的统计误差与显著性判断.md)、[晶体热导率的各向异性](../../notes/固体物理基础/晶体热导率的各向异性.md) |
| [lattice_response.py](lattice_response.py) | `force_column` 对照 10 和 24 个格点的周期链。`wall_positions` 核对畴整体平移时宽度不变。 | [从局域成键到长程力响应](../../notes/固体物理基础/从局域成键到长程力响应.md)、[铁电畴壁的周期性建模与稳定性判断](../../notes/材料应用/铁电与介电/铁电畴壁的周期性建模与稳定性判断.md) |
| [electrolyte.py](electrolyte.py) | `adsorption` 检查两个表面各自的能量零点。`diffusion` 检查同向与反向游走的集体位移。 | [固态电解质的表面水吸附与分解反应](../../notes/材料应用/锂离子电池/固态电解质的表面水吸附与分解反应.md)、[离子扩散与电导率计算](../../notes/材料应用/锂离子电池/离子扩散与电导率计算.md) |

`thermal_transport.py --help` 列出读取现有 GPUMD 输出的选项。文件模式只适合对应笔记所列的单段、固定网格、沿 z 施场和测量的示例。输入体积用 Å³，温度用 K，场用 Å⁻¹。合成谱用于验证数值换算，配对检验用的是另行构造的三频带差值，两组数据相互独立。

## 测试与配图

[数值测试](test_examples.py)使用标准库 unittest。[绘图脚本](plot_examples.py)直接调用上述模型，用指定目录保存同名 PNG。下面将输出写入本地检查目录，方便与[正文用图](figures/)比较。

```bash
python3 -m unittest discover -s examples/physics-checks -v
python3 examples/physics-checks/plot_examples.py --output _validation_runs/physics-checks/figures
```

脚本中的键长、刚度、电子跃迁、外场和温度均为示例值。换成真实材料之前，要重新确定参考态、采样条件和允许误差。
