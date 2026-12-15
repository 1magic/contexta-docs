# 操作指南

按任务组织。每个页面只写：入口、参数、预期输出、出错先看哪。

| 任务 | 页面 | 要点 |
| --- | --- | --- |
| 接入一个新数据源 | [加一个源](add-a-source.md) | 源 YAML、凭据引用、四段式验收 |
| 新增一张表 / 模型 | [加一张表](add-a-table.md) | 契约先行、模型、测试、CI、发布 |
| 更换嵌入模型 | [换编码器](switch-embedding.md) | 九个量一起失效、十步顺序 |
| 写测试 / 跑回归 | [测试与回归](testing.md) | test vs verify、退出码、怎么新增 verify |
| 迁移一个旧平台切片 | [迁移一个切片](run-migration-slice.md) | 盘点、Spark 作业、mig 表、对拍 |
| 日常运行 daemon | [运行常驻服务](operate-daemon.md) | 心跳、定时、告警、容器 env |
| 出错了 | [排障](troubleshoot.md) | 症状对照表、退出码、定位剧本 |

完整的任务入口原文在[设计笔记：使用手册](../design-notes/usage.md)；
带完整案例的教学在[数据模型开发：从 0 到 1](../getting-started/model-development.md)。
