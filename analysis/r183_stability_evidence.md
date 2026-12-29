# Round 183（2026-12-30）：I5 稳定性/存档损坏恢复——`PlayerStore` `.bak` 轮转 + 损坏隔离 + 自动回滚 + 原子写/fsync 实机 ✅（30s RSS 稳定 + 3 次重启循环；238 测试）

## 0. 结论

本轮落地 **I5 存档损坏恢复与写入健壮性**（`server/player_data.py::PlayerStore`），并实机验证：

1. **`.bak` 轮转 + 原子写 ✅**：`save()` 仅在现有主档仍是合法 JSON 时才把它写入 `player-<uid>.bak.json`（损坏主档不会覆盖备份）；随后写 `player-<uid>.json.tmp` → `flush` + `os.fsync` → `os.replace` 原子替换主档。登录后 `players/` 同时存在 `player-7116277387.json`（15222B）与 `player-7116277387.bak.json`（15149/15222B）。
2. **主档损坏 → 隔离 + `.bak` 自动回滚 ✅（实机 3 次）**：
   - 损坏#1（01:10:51，UTF-8 BOM 写入 40B）：`[player_store] failed to load … (Unexpected UTF-8 BOM …); corrupt copy saved to player-7116277387.corrupt-1798564251542.json; trying backup` → `[player_store] recovered … from player-7116277387.bak.json (uid=7116277387, heroes=15)` → `Login_C2S` 正常 + 552（11409B）→ 客户端回主城（r3014）。
   - 损坏#2（01:11:56，截断 JSON 54B）：`corrupt-1798564316527.json` 隔离 → 从 `.bak` 恢复 `heroes=15` → r3015 主城。
   - 损坏#3（01:14:20，截断 JSON 45B，**捕获于 `analysis/r183_recovery_stdout.log`**）：`corrupt-1798564460796.json` 隔离 → `.bak` 恢复 `heroes=15` → r3016 主城；主档被重写为 15222B 合法 JSON，`.bak` 保持合法，无 `.tmp` 残留。
   - 恢复后的存档核对：**15 英雄/22 道具/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal 一致/total=42/hero_arms=[]/stones=[]/无 talents**。
3. **BOM 容忍（增强）**：`_read_player_file` 改用 `utf-8-sig`（手工编辑/外部工具写 BOM 不再被误判为损坏，不触发隔离）；`save()` 轮转主档时同样用 `utf-8-sig` 校验旧档。单测 `test_bom_tolerance_round183` 覆盖。
4. **长稳短时采样 + 重启循环**：
   - 30s 空闲连接采样：服务端 RSS **58.6 → 58.6 → 58.5MB**（稳定）；主档 15221B、15 英雄/22 道具/coins15 干净、`.tmp` 0。
   - 3 次停止→启动循环（01:13:08/21/34 启动）：每次主档 15221B 合法、15 英雄/22 道具/coins15 不变、`.tmp` 0、RSS **57.5 / 57.5 / 57.0MB**；客户端 01:13:43 重连成功（`Login_C2S` + 552）。

## 1. 代码改动

`server/player_data.py::PlayerStore`：
- 新增 `_bak_path(uid)`、`_read_player_file(path)`（`utf-8-sig` + 根节点必须为对象）、`_quarantine(path, exc, action)`（时间戳毫秒 + 冲突去重命名，保留损坏字节）。
- `get_or_create`：
  - 主档可读 → 正常加载；
  - 主档损坏 → 隔离为 `player-<uid>.corrupt-<ms>.json` → 若 `.bak` 可读则回滚（打印 `recovered …`）→ 否则按旧行为新建角色（打印 `creating a fresh player`）；
  - 主档缺失但 `.bak` 可读 → 从 `.bak` 恢复（`missing; recovered from …`）；
  - 回滚后照常 `save()` 重写主档。
- `save`：合法旧主档轮转入 `.bak`（损坏旧档不覆盖 `.bak`）；`.json.tmp` 写入 + `fsync` + `os.replace` 原子替换。
- `reload`：改用 `_read_player_file`（损坏返回 None，不崩溃、不改写主档）。

## 2. 单测（`Round183StabilityTests` +3 → 235→238 OK）

- `test_backup_rotation_and_corruption_recovery_round183`：两次 save 后 `.bak`=上一份（7003=5）/主档=最新（7003=6）、无 tmp；损坏主档 → 隔离 1 份（内容原样）+ 从 `.bak` 回滚（7003=5）+ 主档重写合法 + `.bak` 保留；主档与 `.bak` 同时损坏 → 新建角色 + 至少 2 份隔离 + 主档重写；主档缺失但 `.bak` 合法 → 从 `.bak` 恢复（7003=9）。
- `test_rapid_save_loop_and_reload_round183`：30 次连续 save：主档逐次等于 i、`.bak`=29、无 tmp；`reload` 合法读回 30、损坏返回 None 且不改主档。
- `test_bom_tolerance_round183`：主档前加 UTF-8 BOM → 正常读回（7003=11），不产生 `.corrupt-*`。

## 3. 实机记录（01:10–01:15；r3013–r3017；图 953–956）

| 时间 | 事件 | 结果 |
|---|---|---|
| 01:10:10 | 重启加载新 `PlayerStore`，干净档登录 | `players/` 出现 `.bak.json`（15149B=干净原档）+ 主档 15222B；Login 552 正常（r3013 主城） |
| 01:10:51 | 损坏#1：主档写 40B（PS `Set-Content -Encoding UTF8` 带 BOM 的坏 JSON）→ 重启 → 登录 | stdout：BOM 解析失败 → 隔离 `corrupt-1798564251542.json`(40B) → 从 `.bak` 恢复 heroes=15 → 主档重写 15222B；r3014 主城 |
| 01:11:56 | 损坏#2：主档截断 54B `{"uid":7116277387,"openid":"cfdg_x","heroes":[{"id":1,` → 重启 → 登录 | 隔离 `corrupt-1798564316527.json`(54B) → `.bak` 回滚 heroes=15 → 主档重写 15222B；r3015 主城 |
| 01:12–01:13 | 30s 空闲采样（t0/t+15/t+30） | RSS 58.6/58.6/58.5MB；主档 15221B、15 英雄/22 道具/coins15 干净、tmp 0 |
| 01:13:08/21/34 | 3 次停止→启动循环 | 每次 2 进程、RSS 57.5/57.5/57.0MB、主档 15221B 合法、tmp 0；01:13:43 客户端重连 Login+552 |
| 01:14:20 | 损坏#3：主档截断 45B `{"uid":7116277387,"openid":"cfdg_x","items":{` → 重启 → 登录 | 隔离 `corrupt-1798564460796.json`(45B) → `.bak` 回滚 heroes=15；**stdout 两行已留存**（`analysis/r183_recovery_stdout.log`）；r3016 主城 |
| 01:15:24 | 收尾：force-stop 客户端 → 恢复干净档 → 删除测试用 `.corrupt-*` → 重启 → 重拉客户端 | 主档 15222B 与 `.bak` 15222B 均为干净档（15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/coins2=375085/sp=1350/poolTotal 一致/total=42/arms=[]/stones=[]/无 talents）；r3017 干净主城 |

日志：`analysis/r183_stability_live_log.txt`（24 行，01:10:01–01:14:20：服务启动、连接、Login/552、第三次恢复的 `player_store` 两行）+ `analysis/r183_recovery_stdout.log`（第三次恢复时完整 stdout 副本；前两次 `player_store` 行见本节及会话记录，损坏文件已随收尾清理）。

## 4. 边界 ⚠️（如实标注）

- **长稳仅短时采样**：30s 空闲 + 3 次重启循环（分钟级），未做小时/天级长稳与内存泄漏曲线；I5 仍 ⚠️（改善但未全绿）。
- **`.bak` 仅保留上一份合法档**：若连续多次写入坏数据/主档与 `.bak` 同时损坏，只能退化为新角色（同时保留 `.corrupt-*` 供人工恢复）；可后续增加多代备份/异地备份。
- `reload()` 不自动回滚（仅 `get_or_create` 回滚）；回滚使用登录时加载的 `.bak`，登录之后的进度以最后一次成功轮转为准。
- 损坏模拟为人工写坏主档（BOM/截断）；BOM 容忍是增强项（真实坏档多为截断/垃圾字节）。
- 测试用 `.corrupt-*` 文件已在收尾清理；`.bak` 干净备份保留（新机制常态产物）。

## 5. 证据

- `analysis/r183_stability_live_log.txt`（24 行）、`analysis/r183_recovery_stdout.log`
- 截图：`docs/screenshots/953-r183-recovery1-bom-maincity-r3014.png`、`954-r183-recovery2-truncated-maincity-r3015.png`、`955-r183-recovery3-maincity-r3016.png`、`956-r183-clean-maincity-r3017.png`
- 单测：`server/tests/test_protocol.py::Round183StabilityTests`（3 项）
