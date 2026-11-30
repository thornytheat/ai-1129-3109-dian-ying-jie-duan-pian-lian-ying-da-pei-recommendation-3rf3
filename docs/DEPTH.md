# 业务模块与边界测试

领域 `AI/ML` · 子方向 `搜索与推荐`。

## 功能模块

| 编号 | 业务子包 | 职责 | 核心文件 | 测试 |
|---|---|---|---|---|
| M1 | curatorial_brief | 联映排片单约束与归一化 | `src/filmsets/curatorial_brief/parsing.py` | `tests/test_curatorial_brief.py` |
| M2 | screening_rights | 按查询时间重建版本与隔离脏行 | `src/filmsets/screening_rights/mapping.py` | `tests/test_screening_rights.py` |
| M3 | program_neighbors | 关键词和业务结构多路检索 | `src/filmsets/program_neighbors/matching.py` | `tests/test_program_neighbors.py` |
| M4 | projection_gate | 业务硬约束与裁决理由 | `src/filmsets/projection_gate/rules.py` | `tests/test_projection_gate.py` |
| M5 | lineup_fit | 业务价值重排、看片进度与续页融合 | `src/filmsets/lineup_fit/scoring.py` | `tests/test_lineup_fit.py`、`tests/test_continuation.py` |
| M6 | festival_docket | 批内守恒、基线对比与结果复核 | `src/filmsets/festival_docket/metrics.py` | `tests/test_festival_docket.py` |

## 风险与验证

| 编号 | 业务风险 | 处理位置 | 测试 |
|---|---|---|---|
| TRAP-45 | 全角、组合字符使查询证据偏移 | `src/filmsets/curatorial_brief/parsing.py` | `tests/test_curatorial_brief.py::test_original_offsets` |
| TRAP-42 | 未来版本污染索引 | `src/filmsets/program_neighbors/matching.py` | `tests/test_program_neighbors.py::test_session_uses_historical_index` |
| TRAP-25 | 同一版本冲突时任取一条 | `src/filmsets/screening_rights/mapping.py` | `tests/test_screening_rights.py::test_conflicting_revisions_are_isolated` |
| TRAP-23 | 生效窗口端点双算 | `src/filmsets/screening_rights/mapping.py` | `tests/test_screening_rights.py::test_exact_effective_end_belongs_to_next_window` |
| TRAP-50 | 把关键词与业务原始得分直接相加 | `src/filmsets/program_neighbors/matching.py` | `tests/test_program_neighbors.py::test_rank_fusion_is_scale_invariant` |
| TRAP-43 | 无正例单据评估除零 | `src/filmsets/festival_docket/metrics.py` | `tests/test_festival_docket.py::test_empty_truth_kept_as_separate_slice` |
| TRAP-53 | 回放顺序改变单据得分 | `src/filmsets/festival_docket/metrics.py` | `tests/test_festival_docket.py::test_batch_does_not_change_short_request` |
| TRAP-61 | 看过短片换版本后重新入榜 | `src/filmsets/lineup_fit/service.py` | `tests/test_continuation.py::test_rewatched_title_never_returns_even_when_revised` |
| TRAP-62 | 撤权生效后没看的片仍留在续页 | `src/filmsets/screening_rights/mapping.py` | `tests/test_continuation.py::test_late_revocation_drops_unwatched_title_from_continuation` |
| TRAP-63 | 重试续页名单或顺序漂移 | `src/filmsets/lineup_fit/service.py` | `tests/test_continuation.py::test_retried_continuation_is_stable` |
| TRAP-64 | 新获授权片因续页位置被旧榜余项挤掉 | `src/filmsets/lineup_fit/service.py` | `tests/test_continuation.py::test_newly_authorized_title_can_outrank_tail_on_theme` |
