# Decision record schema

A record holds the evidence and rollback for a decision that can break the
cutover. Everything else is one line in §7 and needs no file.

## Which units get one

| Unit | Filename |
|---|---|
| The migration path | `migration-path__<path-id>.md` |
| Each subsystem that is `high` / `blocker` or `required_for_path=yes` | `subsystem__<subsystem-id>.md` |

Settings, packages, behaviors and optional subsystems do not get a record.
`analysis_status=complete` requires all of the files above, under
`decision-records/` beside the report.

## Required fields

| 字段 | Notes |
|---|---|
| 单元键 | `path:<id>` or `subsystem:<id>` |
| 类型 | `path` / `subsystem` |
| 当前结论 | what will change. A fork value written here must equal the one in §7 |
| 风险 | `blocker` / `high` / `medium` / `low` / `n/a` |
| 命名配方 | recipe ids or `—`; never executed |
| 兼容性证据（URL） | at least one `http(s)` URL, preferably from `official-docs-index.md` |
| 已命名验证项 | implementation-stage check and what a failure proves |
| 回滚触发条件 + 恢复目标 | |
| 责任人 | a name, or `待指定`. Do not ask for it |
| 决策状态 | same as the §7 row |
| 决策来源 | same as the §7 row: `默认采用` / `用户决定` / `—` |
| 用户原话 | the words quoted in §7 for `用户决定`; otherwise `—` |

The validator compares the last three fields with §7. A default recorded as a user
decision, or a quote that §7 does not contain, is an error.
