# CS2 Major 通行证竞猜预测

用比赛数据、概率模型和赛事模拟，研究怎样填写 CS2 Major Pick'Em，才能提高通行证竞猜过关的概率。

新加坡 Major Stage 3 预测已完成。阶段页收录五个候选填法、独立模拟结果、首轮赔率和分地图胜率。 [新加坡 Stage 3 预测](2026_singapore/stage3/README.md) · [新加坡 Stage 2 预测](2026_singapore/stage2/README.md) · [新加坡 Stage 1 预测](2026_singapore/stage1/README.md)

## 大概的方法

1. **整理比赛记录。** 保存赛果、地图比分、BP 和实际出场阵容，以固定的数据快照支持每次预测。
2. **估计对战胜率。** 先建立队伍实力与地图表现的基线，再通过历史回测判断阵容变化、选手状态与稳定性是否带来额外帮助。
3. **验证概率是否可信。** 按时间划分训练与验证数据，检查预测误差和概率校准，避免仅凭几个预测成功的案例挑选算法。
4. **模拟整个阶段。** 根据当届赛制模拟 BP、比赛与配对，保留不同队伍结果之间的关联。
5. **选择竞猜组合。** 以达到竞猜过关分数的概率为主要目标；单场命中率、期望得分和选中最多强队都不能直接替代这个目标。

历史算法和参数只是参考，新模型是否采用它们，要由验证结果决定。每个阶段的结果页会集中展示推荐填写方式、模型估计的过关率、队伍 BP 总结、对战胜率表及赛后复盘。

## 赛事与预测记录

| 赛事与阶段 | 推荐组合简记 | 当时模型估计的过关率 | 实际结果 |
|---|---|---:|---|
| [2026 Singapore Stage 1](2026_singapore/stage1/README.md) | 3-0 选 HEROIC、100 Thieves。3-1/3-2 选 Eternal Fire、PARIVISION、NiP、Liquid、FaZe、9z。0-3 选 Chinggis Warriors、Lynn Vision | 25.64% | 3 分，未达标 |
| [2026 Singapore Stage 2](2026_singapore/stage2/README.md) | 3-0 选 NAVI、The MongolZ。3-1/3-2 选 FlyQuest、FUT、NiP、Liquid、Nemiga、100 Thieves。0-3 选 Lynn Vision、Imperial | 18.37% | 5 分，达标 |
| [2026 Singapore Stage 3](2026_singapore/stage3/README.md) | 3-0 选 MOUZ、Vitality。3-1/3-2 选 Falcons、Aurora、FUT、NAVI、Spirit、FURIA。0-3 选 Legacy、Astralis | 31.51% | 待赛后记录 |
| [2026 Cologne Stage 1](2026_cologne/stage1/README.md) | GL、BB 3-0；B8、HR、TL、LQ、BG、MB 3-1/3-2；TdU、GG 0-3 | 38.0% | 5 分，达标 |
| [2026 Cologne Stage 2](2026_cologne/stage2/README.md) | SP、G2 3-0；FT、LG、AS、9z、BG、MT 3-1/3-2；FQ、M8 0-3 | 40.4% | 5 分，达标 |
| [2026 Cologne Stage 3](2026_cologne/stage3/README.md) | VIT、SP 3-0；NAVI、FAL、FUR、AUR、MOUZ、LEG 3-1/3-2；B8、MON 0-3 | 36.4% | 4 分，未达标 |

科隆文档保留原样。表中的概率是旧模型当时的估计，不能用三次竞猜的成绩证明其准确性。

## 项目结构

```text
data/                  跨 Major 共享的数据与采集工具
  pipeline/            采集、标准化、校验和导出代码
  datasets/            按来源和月份保存、由 Git 共享的 JSONL 数据
  raw/                 本地原始响应与缓存
  processed/           本地采集工作库 history.sqlite3
  snapshots/           各次预测引用的本地固定数据快照
  reports/             数据质量与运行记录
2026_singapore/        新加坡赛事配置与后续阶段预测
2026_cologne/          保留的历史预测与代码
docs/Agent/            Agent 工作所需的采集说明、研究与设计资料
AGENTS.md              Agent 文档入口和项目约定
```

规范数据保存在 `data/datasets/` 并随 Git 共享，分析环境可直接读取。原始响应、SQLite 工作库和采集快照保存在本地。各阶段目录保存正式模型说明、配套图表和结果，共用的采集手册和研究记录在 `docs/Agent/`。

这是一个个人预测项目，结构和工具以当前需要为准，主要精力放在数据质量、模型验证和竞猜过关率上。有实际需求时再扩展。
