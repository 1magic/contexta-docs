# 换编码器

换嵌入模型不是「改一个常量」：**九个量出来的数会一起失效**。完整清单见
[设计笔记：换真嵌入](../design-notes/embedding-switch.md)，本页是要点与顺序。

> 当前编码器是 `mock-hash-v1`（确定性特征哈希）。它没有语义能力，但不是噪声 ——
> 换真模型是为了买语义能力，不是为了修 bug（融合现在的零增益是这套编码器的上限）。

## 1. 适配器接口

`serve/embedding.py` 的 `Embedder` Protocol，四样不能少：

| 成员 | 要求 |
| --- | --- |
| `name` | 唯一、稳定，进批次号哈希；**改名字 = 新批次** |
| `dim` | 必须 `== 1024` |
| `encode(texts)` | 批量编码，返回条数等于入参 |
| `encode_one(text)` | 单条编码（检索查询在调） |

四条性质（DoD 依赖）：

1. **确定性**：同文本、任何进程 / batch 大小 → 逐字节相同
   （批量 padding 与远程 API 最容易破坏这条）；
2. **维度 == 1024**（不等 = 改常量 + 迁移 + 重建 HNSW）；
3. **L2 归一化**（模长 ≈ 1）；
4. **空文本给非零向量**（零向量会让余弦变 NaN）。

注册：`_KNOWN` 里加一行；`DEFAULT_MODEL` 保持 mock，换模型走
`CONTEXTA_EMBEDDING_MODEL`（回滚只要清空变量）。

**接线**：`CONTEXTA_EMBEDDING_MODEL` 必须在 `docker-compose.yml` 的
`dagster-daemon.environment` 里显式透传 —— 容器不读 `.env`。漏了会出现
「宿主机建真模型批次 → 容器定时建 mock 批次 → mock 把 ready 顶回去」，不报错。

## 2. 九个会失效的量

| # | 量 | 现值 | 位置 |
| --- | --- | --- | --- |
| 1 | 向量相关度门槛 | `0.20` | `serve/fusion.py` `DEFAULT_CUTOFFS` |
| 2 | 门槛作用域 | `query` | 不用重量，别动 |
| 3 | `m15 ⑥` 判据 | 放宽为 top-5 有一条相关 | `data-platform/verify/m15_vector_index.py` |
| 4 | `m16 ⑧` 间隔 | 放宽为 `gap > 0` | `data-platform/verify/m16_hybrid_rrf.py` |
| 5 | `refusal_accuracy` 下限 | `0.0`（判定开为 `0.80`） | `data-platform/evals/gate.yaml` |
| 6 | `top_k_hit_rate` 下限 | `0.65` | `gate.yaml` |
| 7 | 调参网格 cutoff 取值 | `[0.0, 0.05, 0.10, 0.15, 0.20]` | `serve/tune.py` |
| 8 | 维度 | `1024` | `embedding.py` + 迁移 `0009` |
| 9 | 容量基线 | 1 万条耗时 | `m15 ⑨`（`SLOW=1`） |

## 3. 作业顺序

```text
① 写适配器 + 登记 _KNOWN            →  python -m serve.embedding 手工看一眼
② 验四条性质                        →  m15 ③④（确定性/归一化/空文本）
③ 设 CONTEXTA_EMBEDDING_MODEL       →  宿主机 .env + compose 透传
④ make index-force                  →  建新批次，旧批次自动 superseded
⑤ 重量分布                          →  m16 ⑧ 会红，这是它的用途
⑥ 收回两条放宽的断言                →  m15 ⑥ / m16 ⑧
⑦ dev 上调参（可选）                →  make tune GRID=full（只在 dev）
⑧ 跑一次 holdout 出结论             →  make eval-split SPLIT=holdout（只此一次）
⑨ 重标 8 条 no_answer + 恢复 gate   →  refusal 下限回到 0.80
⑩ 全量回归                          →  make verify
```

两个顺序坑：

- **④ 之后别马上 `make recycle`**：旧 mock 批次是回滚目标，等新批次跑稳一轮再回收。
- **⑧ holdout 只跑一次**：模型换了结论该重出，但会被 `holdout_runs()` 记数。

## 4. 哪些红是预期内的

| 红 | 是 bug 吗 | 怎么办 |
| --- | --- | --- |
| `m16 ⑧` 门槛依据 | 不是 | 它在提醒你重量分布 |
| `m15 ⑥` / `m16 ⑧` 放宽处 | 不是 | 按第 3 / 4 条收回 |
| `m17 ⑤` 向量逐字节 | **可能是** | 查确定性：两次编码 / 两个 `PYTHONHASHSEED` / 不同 batch |
| `m21` 门禁 | 不是 | 新报告 vs 旧 mock 基线；升不红，跌才是真信号 |
| `m15 ⑨` 容量 | 不是 | 真模型慢，重测基线 |

换模型后的第一份 eval 报告意义是**立新基线**，不是回归结论。
