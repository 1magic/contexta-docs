# 评测与回归门

评测回答「这次改动让系统变好了吗」；回归门回答「相对上一版，它退化了吗」。
两者都需要同一把尺子：金标集 + 阈值配置。

## 金标集与三态判分

金标集是 YAML（`data-platform/evals/`），每条 case 带问题、期望答案/无答案、以及
**人工标注的锚点**。锚点必须是人看过原文认定的位置，不能用检索结果去标
「检索该返回什么」—— 那等于让被考的人自己出题。

判分有三种结局，**未标注不进任何分母**：

| 结局 | 含义 |
| --- | --- |
| `hit` | 检索命中标注的锚点 |
| `miss` | 有标注但没命中 |
| `unlabeled` | 没标锚点 —— 不计入分母 |

把「没标锚点」当「没命中」算，指标会随「今天标了几条」漂，而那个数字看起来完全正常。

常见指标：`top_k_hit_rate`、`citation_accuracy`、`refusal_accuracy`、
`false_refusal_rate`（越高越差，所以阈值用 `max_rise`）。

## dev / holdout：调参和出结论不能是同一批题

切分**写死在 YAML 里**（按哈希分层，不是运行时随机）：

| 切分 | 用途 |
| --- | --- |
| `dev` | 调参随便试 |
| `holdout` | 只出结论，**只跑一次** |

纪律靠记录落地：`ops.eval_report.split` 让「这份验收集被看过几次」能 SELECT 出来；
跑第二次时 CLI 会警告。`full` 保留为 v1 时代「不切」的集合，历史报告不混进 `dev`。

## 报告要记「用什么量的什么」

`ops.eval_report` 除了指标，还记尺子：`embedding_model`、`judge_name`、`top_k`、
`llm_name`，以及 **`index_release`**（这份分数评的是哪个索引批次）。
换编码器 / 换判据 / 换窗口 / 换生成侧 / 换对象，指标名不变但数值不可比；
少记一列，门禁就会把「换尺子」报成「涨了 / 退步」。

金标集规模只数已标注，`golden_set_size` 不掺未判分的题 —— 否则等于用没判分的题
证明「我评过了」。

## 回归门：三种结局，四种退出码

```
pass                    跌在允许范围内，或者压根没跌
fail                    某条指标跌超阈值，或跌破下限
insufficient_evidence   没法比 —— 基线是 null，或根本没有基线
```

| 退出码 | 含义 | 该做什么 |
| --- | --- | --- |
| 0 | 过 | — |
| 1 | 没过 | 看哪条跌了，**改系统** |
| 2 | 配置坏了 | **改配置** |
| 3 | 没法比 | 看为什么没基线 / 为什么指标是 null |

两条硬规则：

1. **核心指标不可比时整体不给 pass**：`top_k_hit_rate` 两边至少一边是 null，
   哪怕别的指标比过没跌，结论也降级成 `insufficient_evidence`。
   只看 `refusal_accuracy` 得出的 pass 一个字都没说检索质量，而大多数人只看颜色不看列名。
2. **两个阈值缺一不可**：`max_drop` 防跳水、`min_value` 防阴跌。
   只留前者，连续小幅下滑三个月后 95%→70% 全绿。

配置放在 `data-platform/evals/gate.yaml`，和金标集同仓：**改尺子和改容差必须一起评审**
（「把题改简单了」和「把及格线调低了」效果相同）。没有基线时改判绝对下限
（`first_release`），避免「没基线 → 不给结论 → 发布被拒 → 永远没基线」的死锁。

详见 [ADR 0008](https://github.com/1magic/contexta-data-platform/blob/main/docs/adr/0008-regression-gate.md)。

## 常用命令

| 命令 | 作用 |
| --- | --- |
| `make eval` | 跑一遍评测；`CMP=1` 三路对比 |
| `make eval-split SPLIT=dev` | 按切分跑：dev 调参 / holdout 出结论 / full 全量 |
| `make tune GRID=quick` | 只在 dev 上搜融合参数；holdout + 融合参数在代码层直接拒收 |
| `make label` / `label-pick` / `label-check` | 标注辅助：摆候选、写回、体检（不产出标注） |
| `make gate` | 回归门（入口在前仓，读 `gate.yaml`） |
| `make verify-eval` / `verify-gate` / `verify-labelkit` | 对应 DoD |

## 当前结论（诚实记录）

指标已经有真实分母，回归门机制成立并实测出过 `pass`。
但混合检索的独立增益在当前编码器下为零；`hybrid ≥ vector + 5pt` 要等换真嵌入。
`make gate` 的真实结论随最新一轮回归变化 —— 别信文档里的数，跑一次 `make gate`。
