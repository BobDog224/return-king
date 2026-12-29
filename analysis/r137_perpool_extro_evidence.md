# Round 137（2026-12-29）：`hero_recruit.extro`/pity 改为按 poolId 分池持久化（修复跨池共享保底计数）+ 实机验收

## 1. 问题与目标
R133–R135 的保底/pity 状态为**单一共享**记录（`hero_recruit.extro` + `pityOrange` + 全局 `totalRecruitCnt`）：抽 A 池会改变 B 池的 since/pity 与 552 计数，属玩家可感知的等价性缺陷。本轮改为**按 poolId 分池持久化**：
- 权威状态：`hero_recruit["extroByPool"] = {str(poolId): {gainedOrange, totalRecruitCnt, sinceOrange, sincePurple, pityOrange}}`（每池独立）。
- `recruit_hero` 只读取并更新本次抽卡池的 state；`pityOrange` 也按池（5 抽保底计数不再跨池累计）。
- 552 `heroInfo.heroRecruit.extroInfo(26)`：每池一条，全部由**对应池 state** 派生（before/next = since%阈值 / 阈值-before；gainedOrange、recruitIndex=该池累计；fresh=0/25/5，池 4 橙 50）。
- 1288 `explicitInfo`：取最近抽卡池（隐藏池归一 600）的**该池** state 计算 nextOrange/nextPurple。
- 兼容镜像：`rec["extro"]` 保留为“最近一次抽卡池记录”，`rec["pityOrange"]` 为最近池 mirror，全局 `totalRecruitCnt` 等展示计数保留；均不再作为其它池的计数来源。
- **旧档迁移**（`hero_recruit.get_extro_states`）：无 `extroByPool` 时把旧单一 `extro` 归到其 `poolId` 指向的池：`since*` 用 `player_data.extro_since`（缺 since* 时由旧 10 进制 `before/next` 反推 `(10-next)%10`）；`pityOrange` 取旧全局 `pityOrange`；该池 `totalRecruitCnt` 取旧全局 `totalRecruitCnt`；**其它池 fresh 默认**。旧档无 since* 场景同样归一。

## 2. 单测（165→166 项 OK）
新增 `test_extro_per_pool_independence_round137`：
- fresh：A=600、B=15 均 `0/25、0/5`；
- **A 池 600 抽 1 次**（mock 技能卡 20053）：`extroByPool["600"]` since 1/1、total 1、gained 0；`15` **未创建**；552：600 `1/24、1/4`、15 **仍 `0/25、0/5`**；1288 explicit `(600,24,4)`；
- **B 池 15 抽 1 次**：15→`1/24、1/4`、total 1；600 保持 `1/24、1/4`、total 1；1288 最近池 15 → `(15,24,4)`；
- 隐藏池 2 抽 1 次：池 2 独立 `1/24`；A 池 600 仍 `1/24`；1288 归一 600 → `(600,24,4)`；
- 持久化：存档含 `extroByPool`，重建 Player 后 552 一致；
- **旧档迁移 A**：旧单一 `extro={poolId:201, gainedOrange:1, since 2, before/next 9/8}` + 全局 `totalRecruitCnt=42` + `pityOrange=2` → 552 池 201 `2/23、2/3`、gained 1、recruitIndex 42；池 600 fresh `0/25、0/5`；`extroByPool` 仅有 `201` 且 `pityOrange=2`；抽池 600 → 201 保持 `2/23`、total 42；600 → `1/24`、total 1；
- **旧档迁移 B（无 since*）**：旧 `before/next=9/8` → 反推 since=2 → 201 `2/23、2/3`；600 fresh。
- 同步更新受影响的旧用例：`test_hero_recruit_and_growth` extro 断言改为“最近抽的池 2 有累计、池 600 fresh（0/25、gained 0、recruitIndex 0）”；auto_decompose / auto_stage / continue 测试的 `run()` 同时清零各池 `pityOrange`（分池后旧全局 reset 不再生效）。

## 3. 实机验收（注入 A 池 since=2、B 池 0；图 550–551）
- 备份干净档 `analysis/_save_before_r137_perpool.json`；注入：
  `extroByPool={"600":{gainedOrange:0,totalRecruitCnt:42,sinceOrange:2,sincePurple:2,pityOrange:2}, "15":{gainedOrange:0,totalRecruitCnt:0,sinceOrange:0,sincePurple:0,pityOrange:0}}`，镜像 `extro={poolId:600, 旧 before/next 9/8, since 2}`、`pityOrange=2`、全局 `totalRecruitCnt=42`。
- **11:05:01 登录**：`Login_C2S` + `S2C type=552 (8961 bytes)`；552 body 原始 hex → `analysis/r137_552_login_pre_hex.txt`（`build_root_attr_ntf` 8947B）；解码：**A 池 600 `beforeO 2/nextO 23、beforeP 2/nextP 3`；B 池 15 `0/25、0/5`**；池 201 `0/25、0/5`；`extroInfo` 25 条。
- **11:05:20 在 A 池（600 万里江山）单抽 1 次**：`492 body=17 38004001100120001804480008d8045000` → 日志 `RecruitHero pool=600 x1 … newHeroes=[] orange=0 pity=3 skillPoint+10 pulls=[[(20058, 1)]] continueReq=0 continueAct=1 continueStop=False`（`pity=3` = 池 600 的 pityOrange 2+1）→ 493 42B。
  - 存档：`extroByPool["600"]={gainedOrange:0,totalRecruitCnt:43,sinceOrange:3,sincePurple:3,pityOrange:3}`；`extroByPool["15"]` **仍为 0/0/0/0/0**；镜像 extro pool 600 before 3/next 22；全局 totalRecruitCnt 43。
  - 抽后 552（`analysis/r137_552_after_pull_hex.txt` 8955B）：**A 池 600 `3/22、3/2`；B 池 15 仍 `0/25、0/5`**；池 201 `0/25、0/5`。截图 550/r2071（单抽结果页）。
- **重登保持**：11:05:49 重启后 `Login_C2S`；存档 `extroByPool` 同值；552：600 `(3,22,3,2)`、15 `(0,25,0,5)`、201 `(0,25,0,5)`（图 551/r2072）。
- 恢复 `analysis/_save_before_r137_perpool.json`（clean：extro pool 201/since 2/pity 2）→ 11:06:10 重连；日志摘录 `analysis/r137_perpool_live_log.txt`（6 行）。

## 4. 边界与下一批
- `gainedOrange`/`recruitIndex` 的“每池”语义为自建解释：gainedOrange=该池最近一次抽卡得到的英雄卡数，recruitIndex=该池累计抽数；官方 552 有 320 条 extroInfo（覆盖更多池），本服仅对 `POOL_GROUP` 的 25 个池下发（其余池未含）。
- 抽卡保底/概率规则仍自建（5 抽必得英雄 / 10 抽 featured；官方“每5次必得传奇英雄”“池19 50抽特选”“每次必赠史诗或传奇”未重做）；R136 已修正池 19 时长 30 天（720h）并实机。
- `pityOrange` 分池后，旧行为“任一池抽到英雄重置其它池保底”不再存在（符合分池目标）；`extro`/`pityOrange` 镜像仅为兼容保留。
- 下一批：按官方 f39/保底规则实现池 19「50 抽内必得特选（5 选 1）」与「每 5 次必得传奇英雄」保底（先核对池内容/信物转换口径）→ D9/D18b（AOEPBIN 阻塞复核）→ D13 悬项 → D15/D16。
