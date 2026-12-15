# 检索

检索由两路独立的结果源合成一个排序：**词法**（PostgreSQL + pg_bigm）与**向量**
（pgvector HNSW），在融合层用 RRF 合并。没有外挂搜索引擎。

## 两路索引

两张表一起建、同一个批次号、同一个事务：

| 表 | 内容 | 索引 |
| --- | --- | --- |
| `idx.chunk_lexical` | 块文本 + 引用所需定位列（`object_uri` / `anchor_id` / char 区间） | GIN，`gin_bigm_ops` |
| `idx.chunk_embedding` | `vec vector(1024)` + 与词法逐列对齐的定位列 | HNSW，`m=16 / ef_construction=64`，查询 `ef_search=40` |

### 词法：为什么是 pg_bigm

- **PG 内置全文检索不行**：`tsvector` 靠空格切词，中文整段没有空格，查什么都是零命中。
- **pg_trgm 不行**：它不是慢一点，是**不缩小候选** —— 对中文抽出来的是三元组哈希，
  两字词命中不了词中间的用法，实测索引返回全部行，规划器干脆放弃。
- **pg_bigm 行**：GIN 直接挂在原 `text` 列上，两字中文查询能缩小到真命中数；
  代价是它不在软件源里，只能编进自建 PG 镜像（升级 PG 大版本要一起重编）。
- **不建 `text_bigm` 列**：pg_bigm 不需要中间形态，建了就是两份正文。
- **不引外挂搜索引擎（ES / Meilisearch）**：P1 只需证明「检索 → 引用 → 拒答」通路，
  多一个有状态服务成本远大于收益。

详见 [ADR 0003](https://github.com/1magic/contexta-data-platform/blob/main/docs/adr/0003-lexical-index.md)。

### 批次共存与唯一 ready

`idx.chunk_lexical` 的主键是 `(index_release_id, chunk_id)`，索引批次表上
**`state='ready'` 全库唯一**（部分唯一索引）：

- 新批次可以灌进来，旧批次仍留着 —— 回滚只需把旧批次改回 `ready`；
- 服务侧永远只查 `state='ready'` 那一批，结构上就不可能出现「一半请求读旧块、一半读新块」。
- 批次号形如 `irx_...`，由**数据指纹 + 编码器名**算出：同一份数据 + 同一个编码器
  永远得到同一个批次号，这是可重建性的基础。

### 向量：确定性与定位列

- `vector(1024)` 维度必须与编码器输出维度一致，选错只能重建表 + 重灌。
- 向量写入跨进程逐字节可复现（用 `blake2b` 而不是内置 `hash()`），换编码器自动得到新批次。
- 引用所需的定位列冗余进 `idx`，**服务的读路径不依赖第二个存储**（不必回查 Trino）。
- 批次共存时 HNSW 是全局索引，过滤是 post-filter；用 pgvector 0.8 的
  `hnsw.iterative_scan` 避免「全局最近邻不够 k 条」。

## 融合：RRF + 相关度门槛

### RRF（Reciprocal Rank Fusion）

```text
score(d) = Σ 1 / (k + rank_i(d))      k = 60
```

**只用排名，不读分数**：词法分是命中档位，向量分是余弦相似度，两种单位不存在换算关系，
任何加权系数都是拍的。RRF 在结构上就不可能混用分数。k=60 让「两路都在中游」
赢过「只有一路排第一」。

### 每路先过门槛

**向量检索不能表达「没有」**：它永远返回 k 条最近的，即使全都不相关。
不管的话，一个语料里不存在的问句会被向量噪声灌进融合，挤掉词法真正命中的结果。

| 来源 | 门槛 | 依据 |
| --- | --- | --- |
| `lexical` | 1.0 | 命中档位 0 意味着两条 LIKE 都没中 |
| `vector` | 0.20 | 用真实语料量出来的：无关查询 top1 在 0.00~0.13，真命中在 0.31~0.50 |

门槛有作用域（`query` / `candidate`，默认 `query`）：用 top1 的分布守住整路，
而不是把候选逐条砍掉 —— 否则一条查询可能只剩 1 条进融合。

详见 [ADR 0005](https://github.com/1magic/contexta-data-platform/blob/main/docs/adr/0005-hybrid-retrieval.md)
与 `serve/fusion.py` 顶部的实测数据。

## 接口与拒答

| 接口 | 给什么 | 引用校验 |
| --- | --- | --- |
| `POST /rag/search` | 候选（可能为空，也可能不太相关） | 否 |
| `POST /rag/answer` | 结论 + 每条可点开的引用 | 是 |

- `retrieval_mode` 可切 `hybrid / lexical / vector`：暴露成参数是为了让
  「融合到底有没有用」能在同一进程、同一份数据上对比。
- **拒答三种原因分开**：`no_hits`（没检索到）/ `unanchorable`（命中但无法锚定）/
  `anchor_check_unavailable`（锚点校验不可用）。
- **拒答也是 HTTP 200**：用 4xx 表达拒答会让客户端把它和服务故障混在一起重试，
  而重试对拒答毫无用处。

## 当前结论（诚实记录）

在现有 mock 编码器下，混合检索的独立增益为零 —— 实测 hybrid 与 vector 的命中率逐条相同，
拒答率 hybrid 反而更低。`hybrid ≥ vector + 5pt` 的前提是换真嵌入，不是继续调参。
详见 `serve/fusion.py` 与主册「当前状态」。

## 验收

| 命令 | 验什么 |
| --- | --- |
| `make verify-index` | opclass 对 / bigm 真缩小候选 / 中文查得到 / 代码查得准 / 可重建 / 与数据配对 |
| `make verify-vector` | 维度与 HNSW 参数 / 两路对齐 / 跨进程确定性 / 换模型 = 新批次 |
| `make verify-hybrid` | RRF 不凭空造 / 两路都中优先 / 噪声门槛 / 顺序无关 |
| `make verify-rebuild` | 真清空再重灌，检索结果逐条一致 |
