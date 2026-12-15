# 解析与证据

这一节回答两个问题：**正文怎么进湖仓**，以及**为什么每个切片都能指回原文的确切位置**。

## 解析：从内容版本到正文

解析作业（`data-platform/parse/`）的输入是 `bronze.doc_asset`，不是 `silver.doc_object`：

- 解析的对象是**内容版本**（`asset_id` 是内容指纹），同一个文件改过三版就是三行；
- 锚点一旦指向某个 chunk，必须钉在**当时那一版内容**上；从当前态切，历史版本就再也解不出来。

作业流程：

```text
读 bronze.doc_asset（每个内容版本一行）
  → 跳过已解析过的 asset_id（内容指纹幂等）
  → 读 S3 字节 → extract（纯函数）
  → 一次 append 写 bronze.doc_text
```

几个关键取舍：

- **走 Trino 而不是 PyIceberg**：`bronze.doc_asset` / `silver.doc_object` 在 Nessie 里是
  视图（SQLMesh 写物理表再建同名视图），PyIceberg 加载视图会报 `NoSuchTableException`。
  走 Trino 读视图是走公开的那一面。
- **幂等靠内容指纹，不靠「别重跑」**：没改 = 同一个 `asset_id` = 跳过；
  文件改内容 = 新 `asset_id` = 新的一行；中途崩了重跑不会重复写。
- **失败可见**：不支持或缺失的对象不静默丢弃，而是在 `bronze.doc_text` 里留痕 ——
  `parse_status` 标 `unsupported_format` / `object_missing`，`text` 为 NULL。

## 切片：一内容版本 → 若干块

模型 `silver.doc_chunk`（FULL）只切**当前版本**：它 join `silver.doc_object`
（一对象一行、`current_asset_id` 指当前版本），否则同一文档的新旧两版会并存成互相矛盾的步骤。

| 设计点 | 做法与理由 |
| --- | --- |
| 先切后过滤 | 先按空行切、用窗口函数算 `char_start`，再滤掉空块 —— 先滤再算会让后续每一块的偏移都差几个换行符，而这类偏差不报错 |
| `chunk_id` | `chk_` + `md5(asset_id:block_no:block)[:16]`：带上内容 hash，切法变 = id 变 = 旧引用自然失效（失效比指错好） |
| `char_start` / `char_end` | 归一化正文里的字符区间，用来逐字截回原文 |
| `heading_level` | 先探出来但不建树；`NULL` 表示「不知道」，不用 0 冒充正文块 |
| `quality_flags` | 先只标与阈值无关的事实（如块太短），真正的质检门是后续阶段的事 |

## 证据锚点为什么独立成表

`silver.evidence_anchor` 是独立表（N:1 指向 chunk），不是把锚点内联成字符串列。
原来的字符串写法 `object_uri#chars=0-186` 在 P1 够用，但它是错的终态：

1. **字符偏移不是所有格式的正确锚点**：PDF 的正确锚点是页码 + 坐标，
   换个提取器「第 186 个字符」就变了；音视频是时间码。
2. **一个 chunk 可能需要多个锚点**：跨两页的 chunk 需要两个 bbox，
   字符串单列在结构上表达不了 N:1。

落成表之后：

```text
silver.evidence_anchor
  anchor_id   anc_ + md5(chunk_id:kind:序号)[:16]   -- 确定性 ID
  chunk_id    指回 silver.doc_chunk（N:1）
  kind        chars / pdf / av（当前只有 chars）
  locator     jsonb，形状按 kind 区分：
              {"kind":"chars","start":0,"end":186}
  resolved    此刻能不能解析回原文（是算出来的，不是标的）
  object_uri  冗余列，校验时不用回表
```

这个设计来自 [ADR 0002](https://github.com/1magic/contexta-data-platform/blob/main/docs/adr/0002-evidence-anchor.md)：
如果先做 RAG API，API 就会按「锚点是字符串」来写；等换成 PDF 锚点时
表结构、API 返回、索引字段、评测集格式四处要一起改 —— 那正是「回头重做」。
拆成独立表后，以后加 `page` / `bbox` 只是**加一个 key，不改表结构**。

## 验收

| 命令 | 验什么 |
| --- | --- |
| `make verify-parse` | 失败可见 / 块数同口径 / 锚点逐字回指 / `chunk_id` 稳定 |
| `make verify-anchor` | 双向覆盖（每 chunk 至少一锚点、无孤儿）/ `resolved` 有判别力 / locator 结构受控（恰 3 个 key）/ Python 与 SQL 独立解析互为证据 |

「有判别力」的意思是：把区间偏移一位、长度减一、改成 0-based，三种改坏方式都必须失配 ——
一个永远为 true 的 `resolved` 等于没有。
