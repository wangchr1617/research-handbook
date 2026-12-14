# GPUMD 频谱热导率的计算与验证

拿到 `shc.out`，先不要急着给最高的峰指认声子支。把谱积分回去，看它能否解释同一生产段的总热导率。若两者相差约 $2\pi$ 倍，首先查横轴。若积分接近但峰高差很多，先查相关时间窗。

## 一、让两份输出测量同一个方向

先读[GPUMD 热导率与谱热流](GPUMD热导率与谱热流.md)，学会从 `kappa.out` 取列。这里按 GPUMD 5.9.1 演示三维固体、固定体积、全体系、单段生产。下列是 `run.in` 的生产段示意，假设已读入结构与势、完成平衡，并已检查驱动建立过程。

```text
time_step 1
ensemble nvt_nhc 300 300 100
compute_hnemd 1000 0 0 0.0001
compute_shc 4 500 2 800 80
run 1000000
```

步长 1 fs，生产 1 ns。沿 $z$ 施场，同时测 $z$ 热流，求 $\kappa_{zz}$。驱动强度 $10^{-4}$ Å⁻¹ 和时长只是示例。实际计算要比较几档场强，确认减小场强后热导率在独立重复的误差内稳定，也要留意场太弱时信号被涨落淹没。[HNEMD 命令](https://gpumd.org/gpumd/input_parameters/compute_hnemd.html)每 1000 步输出一段平均，本例应有 1000 行，取[第 5 列](https://gpumd.org/gpumd/output_files/kappa_out.html)求平均（正场）。

[`compute_shc`](https://gpumd.org/gpumd/input_parameters/compute_shc.html) 的五个参数依次指定每 4 步采样、500 个相关步、测量方向 2、800 个角频率点和最大角频率 80 rad/ps。若用 $x$ 方向，就要同时改变施场方向、测量方向和 `kappa.out` 的取列规则。

选网格时检查两个上限。本例采样间隔 $\Delta t=0.004$ ps，Nyquist 频率 $1/(2\Delta t)=125$ THz，须高于最高声子频率才能避免混叠。输出上限却只有 `max_omega` 除以 $2\pi$，即 12.73 THz。[硅](https://www.ioffe.ru/SVA/NSM/Semicond/Si/mechanic.html)的区中心光学模约 15.5 THz，[SiC 和石墨烯](https://www.mdpi.com/2079-4991/10/11/2234)也有更高频的光学支，照搬 80 rad/ps 会截掉部分高频支。应先按声子谱选上限，再按需要的频率间隔增加输出点数。

## 二、分开读时间和频率

按 [`shc.out` 格式](https://gpumd.org/gpumd/output_files/shc_out.html)，跳过 `#` 注释，单个无分组数据块共有 1799 个数值行。先把每行后两列相加。它们是振动分量的拆分，不能当成两次独立实验。

| 数值行 | 第一列 | 后两列之和 |
| --- | --- | --- |
| 1–999 | 延迟 −1.996 到 +1.996 ps，间隔 0.004 ps | 维里与速度的相关函数 $K(t)$，单位 Å·eV/ps |
| 1000–1799 | 角频率 0.1 到 80 rad/ps | 单边谱热流 $J_q(\omega)$，单位 Å·eV/ps/THz |

5.9.1 的注释头把频率列写成 `omega_THz`，文档也以 THz 标注角频率。但[源码](https://github.com/brucefan1983/GPUMD/blob/v5.9.1/src/measure/shc.cu)计算的是 `cos(omega * t_in_ps)`，这里的数值要按 **rad/ps** 读。直接把这一列当普通频率积分，结果会放大 $2\pi$ 倍。

零延迟在第 500 个数值行。相关函数衡量一个时刻的原子维里和相隔一段时间的速度如何共同贡献热流，哪些振荡能持续，就会影响哪些频率的峰形。程序先对相关函数乘 Hann 窗，用余弦变换求单边谱，再写出两个区段。**时间段已经加窗，频率段已经含单边因子 2。**

取 $f=\omega/(2\pi)$。用 Å³、K、Å⁻¹ 分别代入体积 $V$、温度 $T$ 和沿测量轴的带符号场 $F_e$，按[热输运公式](https://gpumd.org/theory/heat_transport.html)换算为

$$
\kappa(f)=\frac{1602.176634\,J_q(2\pi f)}{V T F_e},
\qquad \kappa=\int_0^\infty\kappa(f)\,df .
$$

这里 $1\ \mathrm{eV}/(\mathrm{ps}\cdot\mathrm{Å})=1602.176634\ \mathrm{W/m}$。横轴用 THz，纵轴是 W/(m·K·THz)。若保留角频率横轴，积分测度改为 $d\omega/(2\pi)$。文件首个频点大于零，可根据同一离散变换用 $2\Delta t\sum_j K(t_j)$ 补上零频谱值，别把它和零延迟 $K(0)$ 混在一起。

对照两份输出时还要看场的符号。谱热流用带符号的 $F_e$ 相除，而 [`hnemd_kappa.cu`](https://github.com/brucefan1983/GPUMD/blob/v5.9.1/src/measure/hnemd_kappa.cu) 用模长 $|F_e|$ 归一化。沿负 $z$ 施场时，`kappa.out` 第 5 列给出的是 $-\kappa_{zz}$，要把列均值乘 $\operatorname{sign}(F_e)$ 才能和谱积分比较。

## 三、先用已知频率的信号试一次

在手册根目录运行[热输运脚本](../../examples/physics-checks/thermal_transport.py)，只需 [NumPy 和 SciPy](../../examples/physics-checks/README.md)。脚本把 2 和 5 THz 的两种余弦乘上高斯衰减，合成一组相关函数，再按上述网格生成频率段。

```bash
python3 examples/physics-checks/thermal_transport.py
```

无参数运行后，先看开头两行 `Nc, peak (THz), integral, scaled K(0):`。两次读到的主峰都在约 2.005 THz，最后两列保留五位小数后相等。

![同一合成信号的两种相关时间窗，较短窗口产生更宽更矮的谱峰](../../examples/physics-checks/figures/spectral.png)

图中只放大 0–8 THz。本例对 0–12.73 THz 的积分约为 1.06812 W/(m·K)，与按相同系数换算的 $K(0)$ 一致。Hann 窗在零延迟处满足 $w(0)=1$，在 $t=0$ 处做余弦逆变换就得到 $\int_0^\infty J_q(2\pi f)\,df=K(0)$。有限网格只有在覆盖了主要谱重时才能近似还原这个值。

两条曲线都用 800 个频点，相关步数从 500 减为 250 后，主峰明显变宽。增加输出点数只会把曲线画得更密。图中两条曲线分别从原始合成信号生成，不能对已乘窗的时间段直接再乘一次窗来复现。

## 四、换成自己的文件

在手册根目录执行。文件模式把示例网格和 `kappa.out` 的 1000 行、5 列写死在脚本中。换采样网格要改 `DT`、`NC`、`NW`、`OMEGA_MAX`，换时长或输出间隔要改行数检查，换方向还要改取列与分量求和规则。

示例体积为 100000 Å³，运行前替换成实际生产胞的体积，温度和场也要与输入一致。

```bash
python3 examples/physics-checks/thermal_transport.py \
  --shc shc.out --kappa kappa.out --volume 100000 --temperature 300 --field 0.0001
```

1. 先确认两个文件各来自同一次生产段。重复运行可能追加输出，多组或多段文件要先按输入拆开。脚本检查频率、时间网格和 1000 行热导率记录，不能替你确认文件来源。
2. 依次读谱积分、换算后的 $K(0)$ 和 HNEMD 均值。若只反转示例场的方向，传 `--field -0.0001` 即可。脚本会给第 5 列均值乘场的符号，两个原始文件都不用改。前两项不合时，查频率上限、低频缺口、时间采样与单位。若只与第三项有差别，查施场轴、有效时间起点和采样间隔。相关函数需要积累足够的历史，时间原点未必覆盖全部热流采样。
3. 三者接近只说明内部一致。体积或场填错会让前两项一起偏移。两种输出都只含势能相关的热流部分，强对流体系要另核对热流定义。

最后按事先选好的频带逐条轨迹积分，频带边界不在网格上时插值补点，验证分段之和能还原总量。频段差异能否复现，见[独立重复和多重比较](../Python/分子动力学结果的统计误差与显著性判断.md)。

返回[本节导航](README.md)。
