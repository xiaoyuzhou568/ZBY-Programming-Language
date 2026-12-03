# 实验 B：错误诊断质量对比

在 Windows 11、CPython 3.13.3 上，从仓库根目录运行。采集器和评分脚本均仅用 Python 标准库，ZBY 由同一个 CPython 经 `python -m zby` 启动。

```powershell
python experiments/diagnostic-quality/run.py --output experiments/diagnostic-quality/replay
python experiments/diagnostic-quality/prepare_materials.py --results experiments/diagnostic-quality/replay --output experiments/diagnostic-quality/replay/materials
python experiments/diagnostic-quality/score.py experiments/diagnostic-quality/replay/materials/rating-sheet.csv
```

指定新的输出目录可并列保存原始交付结果和复跑结果。直接运行 `run.py` 则写入本目录的 `results/`。运行器检查冻结实现的 Git 树。每个案例使用同一空输入、独立进程和 5 秒超时。程序失败是预期现象，采集命令以 0 表示 48 个程序的退出码、错误类别和前置输出均验证成功。

对默认 `results/` 的数据运行 `python experiments/diagnostic-quality/summarize_capture.py` 可重新生成分类表和逐组对照。已安装 Matplotlib 时运行 `python experiments/diagnostic-quality/render_chart.py` 可重绘定位图。图表脚本的依赖与采集、复跑和人工评分计算分开。

| 内容 | 文件 |
|---|---|
| 24 组配对、错误意图、预期类别、参考位置和可比性 | [案例清单](cases.json) · [48 个源文件](cases/) |
| 实测诊断、位置特征和环境 | [逐程序 CSV](results/summary.csv) · [JSON](results/results.json) · [环境](results/environment.json) |
| 48 份完整 stderr 与对应 stdout，包括空输出 | [原始字节文件](results/raw/) |
| 方法、图表和可据以得出的结论 | [实验报告](report.md) |
| 三人独立诊断评分 | [说明](rating-protocol.md) · [随机材料](rating-packet.md) · [空白表](rating-sheet.csv) |
| 六组初学者修复任务 | [说明](repair-protocol.md) · [A/B 分组](repair-assignments.csv) · [空白记录](repair-record.csv) |
