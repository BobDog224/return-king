# Round 135（2026-12-29）：R133 保底计数证据矛盾核查 + 旧档 extro 归一（`extro_since`）+ 验收式实机

## 1. 结论（可复核）
**属于 B（真实代码缺陷，R133 已修一半）+ R133 证据表述错误**，不是“抽前 552 应显示 2/23 而记录错”的 A 类：
- R133 抽前存档（`analysis/_save_before_r133_pity.json`）真实内容：`hero_recruit.extro = {poolId: 201, gainedOrange: 0, recruitIndex: 42, beforeOrange: 9, beforePurple: 9, nextOrange: 8, nextPurple: 8, sinceOrange: 2, sincePurple: 2, ...}`，`pityOrange = 2`，`totalRecruitCnt = 42`。
- 累计状态（sinceOrange=2）**挂在当前 extro 的 poolId=201 上**；池 600 在存档里没有自己的累计值。R133 首版代码对“当前池”直接发旧字段（201 → 9/8），对“非当前池”发官方默认（600 → 0/25、0/5、池 4 → 0/50、0/5）。所以 R133 10:51 抽前 552 的 `池 600 0/25` 是**非当前池默认值**（记录时误当作 600 的累计状态），真正不归一的是 **池 201 仍显示旧 10 进制 9/8**。
- R133 10:51:47 单抽池 600：`recruit_hero` 读取共享 `prev.sinceOrange=2` → 抽后 3 → `before=3,next=25-3=22`；日志 `pity=3` 是 `pityOrange` 2+1=3（与 `sinceOrange` 2+1=3 数值相同、含义不同：5 抽保底计数 vs 橙保底累计），两个计数器抽前均为 2，故抽后均为 3，三者**可同时成立**：`pityOrange=2`（日志）、`sinceOrange=2`（抽后 3/22）、抽前 552 池 600 默认 0/25（非当前池）。
- 该缺陷 R133 已在实机后补上“当前池按 since 重算 before/next”补丁（`_hero_recruit_attr`，commit `1c32f95`），因此抽后 552 池 201 归一为 0/25；但**旧档缺 `sinceOrange` 时无法从 since 派生**，R135 补 `extro_since` 反推。

## 2. 修复（R135）
- `server/player_data.py` 新增 `extro_since(e, kind)`：优先 `sinceOrange/sincePurple`；旧档没有时由旧 10 进制 `next*`（抽后累计）反推 `(10 - next) % 10`，无 next 用 `before*`；无 extro 返回 0。
- `_hero_recruit_attr` 当前池派生改用 `extro_since`；`hero_recruit.recruit_hero` 读取 `prev` 也用 `player_data.extro_since(prev, "Orange"/"Purple")`（旧档抽卡计数连续）。
- 单测 `test_extro_old_save_normalization_round135`：
  - 情况 A：`sinceOrange=2,sincePurple=2` 且旧字段残留 9/8 → 登录 552 池 600 = **2/23、2/3**；非当前池 201 = 0/25、0/5；
  - 情况 B：旧档无 `since*`、只有旧 `beforeOrange=9,nextOrange=8...` → 反推 since=2 → 登录 552 池 600 = **2/23、2/3**；
  - 单抽 1 次（mock 20053 技能卡）→ `sinceOrange=3,sincePurple=3`、`before=3,next=22、紫 3/2`，552 同值、存档保持。**164→165 项 OK**。

## 3. 验收式实机（注入 sinceOrange=2；原始 552 hex/截图/日志）
- 备份：`analysis/_save_before_r135_extro.json`（干净档：14 技能/sp 1350/39002=9999/extro pool 201 since 2 pity 2）。
- 注入（并刻意保留旧字段 9/8 以验证覆盖）：`hero_recruit.extro = {poolId:600, gainedOrange:0, recruitIndex:42, beforeOrange:9, beforePurple:9, nextOrange:8, nextPurple:8, sinceOrange:2, sincePurple:2, ..., confirmatSet:true}`，`pityOrange=2`，`totalRecruitCnt=42`。
- **登录**：10:57:59.752 `Login_C2S` → 10:57:59.762 `S2C type=552 (8961 bytes)`；服务端 552 消息体（`player_data.build_root_attr_ntf`，8947B；日志 8961B 为含外层封装大小）原始 hex 存于 `analysis/r135_552_login_pre_hex.txt`；解码 `heroInfo.heroRecruit.extroInfo(26)` 25 条：
  - **池 600：`beforeOrange=2, nextOrange=23, beforePurple=2, nextPurple=3`**（注入旧字段 9/8 被忽略，按 since=2 派生 ✔）
  - 池 201/202/203/700：`0/25、0/5`；池 4 英雄祈愿：`0/50、0/5`。截图 547/r2064（登录后招募页）。
- **实机单抽 1 次**（10:58:15）：`492 type=492 body=17 38004001100120001804480008d8045000`（pool 600 x1）→ 日志：
  `RecruitHero pool=600 x1 … newHeroes=[] orange=0 pity=3 skillPoint+10 pulls=[[(20052, 1)]] continueReq=0 continueAct=1 continueStop=False …`（`pity=3` = pityOrange 2+1 ✔）
  → `493 (42 bytes) hex=001308ed0310152885e4effdab3430d6e4effdab340a0f0a0608d49c01100110d1e4effdab34180a5001`。
- **抽后 552**：`analysis/r135_552_after_pull_hex.txt`（8955B body）；解码 **池 600：`beforeOrange=3, nextOrange=22, beforePurple=3, nextPurple=2`**（3+22=25、3+2=5 ✔），`gainedOrange=0, recruitIndex=43`，池 201 = 0/25、0/5；存档同值（sinceOrange=3,sincePurple=3,pityOrange=3）。截图 548/r2065（单抽结果页）。
- 日志摘录 `analysis/r135_extro_live_log.txt`（8 行）。恢复 `_save_before_r135_extro.json` 后 10:58:44 重连（`Login_C2S`）。

## 4. R133 证据/文档更正
- `analysis/r133_pity_official_evidence.md` §5 已改：抽前 552 池 600 `0/25` 为**非当前池默认值**（当前池为 201，旧字段 9/8，系当时补丁前缺陷，抽后已归一）；`pity=3` 为 `pityOrange` 2+1（非 sinceOrange 字段）；抽后 3/22 与 since=3 一致；详见本文档。
- 清单 §CS Round 133、D8 行、README §104、update-record §129 追加 R135 更正说明；D8 行补充 R135 `extro_since` 旧档归一与验收式实机。

## 5. 边界
- 计数当时为**单一共享 `extro` 记录**（**R137 已改为按 poolId 分池持久化**，见 `analysis/r137_perpool_extro_evidence.md`）；`rareGroup` 等未下发。
- 旧档反推以 10 进制旧公式为前提（`next = max(1,10-after%10)`）；若旧 next=10（after%10=0）反推为 0，符合“抽到后重置”。
- 抽卡保底/概率规则仍自建（与 R133 边界相同，未改）。
