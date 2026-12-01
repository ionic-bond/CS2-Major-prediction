# Singapore Major Stage 3 模型与复跑

Stage 3 在 12 月 2 日至 6 日进行，16 队打五轮瑞士轮，全部为 BO3，8 队晋级淘汰赛。赛前截止为 `2026-12-02T04:00:00Z`。八个直邀队按 11 月 2 日全球 VRS 排种子，八个晋级队按 Stage 2 最终战绩、Buchholz 对手分、原始种子排序。阶段配置记录首轮赛程、五人名单和七图地图池。 [阶段配置](stage.json) · [PGL 赛制](https://www.pglesports.com/cs2/pgl-major-singapore-2026/) · [Valve 种子规则](https://github.com/ValveSoftware/counter-strike_rules_and_regs/blob/main/major-supplemental-rulebook.md#seeding) · [HLTV 首轮赛程](https://www.hltv.org/news/46128/pgl-major-singapore-stage-3-opening-round-matchups-set)

## 训练数据和实力

对截止前的 HLTV 实打地图拟合。本届 Stage 1 和 Stage 2 各有 33 场、53 张实打地图入库，包含阵容、BP 和同版本的选手统计。Stage 3 和随后淘汰赛的 HLTV 赛事 ID 从训练和状态估计中排除。 [Stage 1 赛果](https://www.hltv.org/results?event=9303) · [Stage 2 赛果](https://www.hltv.org/results?event=9304)

近期状态半衰期为 75 天，长期和 LAN/Major 状态为 365 天，三项系数分别是 0.40、0.45、0.15。赛事质量系数为 `1 + 0.15 × I(LAN) + 0.20 × I(Major)`。通常，11 月 2 日之后、参考日之前的地图在长期和 LAN/Major 项上乘 0.60。本届 Major 两个已完成阶段的 106 张图在这两项上取 1.0，其余时间、阵容、对手和系列赛权重按同一公式计算。

所有历史队伍通过共同对手进入同一个全局对局网络。基础单图 logit 为双方全局实力之差。同一系列赛的 `m` 张实打地图各乘 `1/√m`，与同一对手打过 `n` 场则再乘 `1/√n`。回合差调节地图赛果的证据权重。阵容继承按五人重合比例的 1.5 次方计算。选手的同队中心化 HLTV Rating 3.0 用于阵容交接时调整旧战绩的继承。

11 月 2 日全球 VRS 快照作为全局实力的先验，先验精度为 **4.0** 乘阵容继承比例和 `2^(−榜单年龄/75)`。在全局实力上分别估计和收缩三种状态的队伍地图项、直接交手地图项。阶段波动由赛前三个 21 天留出窗口的预测残差估计。每条模拟路径为每队抽一次实力和状态扰动，沿用到该队出场的所有轮次。 [Valve 全球 VRS 快照](https://github.com/ValveSoftware/counter-strike_regional_standings/blob/f8c55f250fdef796d708aa32814587932154fa04/invitation/2026/standings_global_2026_11_02.md)

## 盘口和赛制模拟

首轮八场使用 Polymarket BO3 独赢。双方 token 取同一小时内各自最后一条可用价格，并按 `p₁/(p₁+p₂)` 归一化。数据模型的 BO3 胜率和市场概率在 logit 空间分别取 0.75 和 0.25。 [八场盘口清单](markets.json) · [冻结价格](market_history.json)

冠军盘用作总晋级率的市场参照。对 16 支在赛队取最近一个全员都有 Yes/No 报价的赛前小时桶，每队用 `Yes/(Yes+No)` 得出概率 `p`。将 16 队的赔率 `p/(1−p)` 乘同一个正数，折回概率后合计恰好等于 8。晋级目标由 75% 原模拟总晋级率与 25% 冠军盘折算值组成。25% 是本次选用的初始融合权重。 [盘口映射](championship_markets.json) · [冻结冠军报价](championship_history.json) · [Polymarket 冠军盘](https://polymarket.com/event/pgl-major-singapore-2026-winner-1793811600000)

按每条路径的八支晋级队给路径重新加权。逐队调整含该队晋级的路径权重，迭代至 16 队的总晋级率达到融合目标。每条路径仍提供完整的 3–0、3–1/3–2 和 0–3 战绩。校准后的通过率和期望得分按路径权重计算。

后续按轮前战绩、Buchholz、初始种子和无重赛规则配对。地图按历史 BP 倾向抽样，前两图各胜一张时进入决胜图。阶段页的整体强度指数继续以对其余 15 队的 BO1 胜率计算，便于沿用同一强度口径。首轮预测、对局矩阵和赛事模拟采用 BO3。 [瑞士轮规则](https://github.com/ValveSoftware/counter-strike_rules_and_regs/blob/main/major-supplemental-rulebook.md#swiss-bracket) · [阶段报告](README.md) · [逐图矩阵](matrix_3d.md)

## 组合搜索和复跑

填法需要 2 个 3–0、6 个 3–1/3–2、2 个 0–3，同一队只填一次。用至少命中 5 项的概率排序。此次运行用 500,000 条主路径，按校准权重抽取 100,000 条搜索每个栏位边际概率最高的 12 队组成的候选。使用全部主路径和校准权重重评前五个组合。另用 500,000 条不同种子的路径和主模拟拟合出的权重，评估固定组合及其通过率差。该区间度量模拟抽样误差。

从仓库根目录执行。比赛输入使用结果 JSON 引用的数据清单，市场输入使用此阶段保存的快照。冠军盘路径和融合权重由阶段配置读取。 [数据清单](../../data/datasets/manifest.json) · [阶段配置](stage.json)

```powershell
python -B -m 2026_singapore.stage3.run predict-stage `
  --market-file 2026_singapore/stage3/market_history.json --lambda-match 0.25 `
  --simulations 500000 --search-simulations 100000 --candidate-k 12 `
  --validation-simulations 500000 --workers 8 --seed 20261202 --validation-seed 20261203

python -B -m 2026_singapore.stage3.run render-report
```
