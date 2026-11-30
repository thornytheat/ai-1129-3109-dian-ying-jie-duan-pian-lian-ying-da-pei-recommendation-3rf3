# 电影节短片联映搭配推荐的输入与排序

核对台账接入或结果异常时阅读。先固定 `as_of` 并运行主样例，再按候选 ID 核对台账条目和复核单。

## 查询单字段

`text` 保存自由检索文本，`as_of` 为必填带时区时间，`top_k` 为 1 至 30。下列字段放入 `criteria`。

| 字段 | 业务含义 | 类型 |
|---|---|---|
| `motifs` | 主题 | `tags` |
| `existing` | 已排片型 | `tags` |
| `country` | 放映地 | `text` |
| `projection` | 场地格式 | `tags` |
| `minutes` | 剩余分钟 | `int` |
| `max_cert` | 年龄级别 | `int` |
| `captions` | 必须有字幕 | `bool` |

## 台账与有效版本

`sample_data/短片场地授权片单.json` 中的记录包含 `id`、`revision`、`published_at`、`effective_from`、`effective_to`、`status`、`title`、`index_text`、`group` 和 `facts`。业务事实字段为 `motifs`、`tone`、`rights`、`format`、`duration`、`cert`、`captioned`、`premiere`、`changes`。

收录条件是快照时点已发布，且落在左闭右开的生效区间。区间内优先取修订号最大、发布时间最新的版本。同一修订和发布时间有冲突、或最新版本业务值不合法时隔离该标识。下架时不退回旧版。

## 召回与裁决

- 查询保留 NFKC 文本与原始字符区间映射。关键词通路与业务信号通路分别求秩，再使用指数秩衰减融合。各通路得分含义不同，合并以同一通路下的候选相对顺序为准。
- 题材叙事互补、授权和场地可播、剩余时长。具体筛选与排序证据见 `rejections[].evidence`、`results[].evidence`；所有失败原因同时保留。
- 纯关键词基线也使用同一套硬约束。批量评估使用人工 0–3 级标签，NDCG、召回和精确率仅对存在正例的单据求平均，无正例单独计数。

## 内置待验场景

- **沿河城镇短片单元** · F-5、F-1、F-8
- **社区移动放映** · F-8
- **缺乏授权** · 核验无放行候选
