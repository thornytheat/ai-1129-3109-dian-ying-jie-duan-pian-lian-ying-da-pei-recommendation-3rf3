> 本地环境准备见 [RUNNING.md](RUNNING.md)。当前执行环境不提供 Docker，不要先尝试 `docker compose`。

# 电影节短片联映搭配推荐

短片单元策展人通过联映排片单核对候选。题材叙事互补、授权和场地可播、剩余时长。

## 开始验证

```sh
docker compose up -d --build
docker compose exec -T app pytest -q
docker compose exec -T app python -m filmsets.cli search primary
```

本地端口为 `18208`。查询接口为 `POST /api/v1/search`，接口清单位于 `/docs`。通过接口或 CLI 使用。

```sh
docker compose exec -T app python -m filmsets.cli cases
docker compose exec -T app python -m filmsets.cli search exception
docker compose exec -T app python -m filmsets.cli evaluate --cutoff 5
```

## 输入和复核

- 使用 `GET /api/v1/cases` 获取完整查询样例。将 `request` 对象发送到搜索接口，可修改业务条件进行复盘。
- 若需使用新台账，将文件挂载到容器并执行 `python -m filmsets.cli inspect 请求.json --ledger 台账.json`。
- `results` 是放行且位于截位内的候选。`alternatives` 保留同一排序中的截位外项。`rejections` 带裁决理由和证据。
- 翻续页时把已看过的短片标识放进请求根部的 `seen`（也接受 `watched`/`viewed`/`exclude`）：已看片按标识排除，换过版本也不再入榜，会落在 `withheld` 而不是 `results`。续页在原榜余项上按主题互补重新排序；撤权生效后没看的片不再出现在续页。
- [字段及计算](docs/SPEC.md) · [模块与边界测试](docs/DEPTH.md)

| 业务模块 | 查询入口 |
|---|---|
| `curatorial_brief` | `/api/v1/curatorial_brief` |
| `screening_rights` | `/api/v1/screening_rights` |
| `program_neighbors` | `/api/v1/program_neighbors` |
| `projection_gate` | `/api/v1/projection_gate` |
| `lineup_fit` | `/api/v1/lineup_fit` |
| `festival_docket` | `/api/v1/festival_docket` |
