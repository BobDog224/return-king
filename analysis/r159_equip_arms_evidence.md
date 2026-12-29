# Round 159（2026-12-29）：D16 装备穿戴实机闭环——英雄页装备槽入口 + 3620 `EquipArms` 实抓 + 服务端实现/单测

## 0. 结论（实机闭环 ✅）

- **入口更正（R150“英雄页无装备槽”系误判）**：英雄页 `Menu_HeroListN`「尚无天赋」横幅右侧两格 = **装备槽（剑形 +，30 级解锁）** 与 **坐骑槽（马形 +，25 级解锁）**（r2486：曹操 30 级 → 剑+、马+ 带红点；廉颇 1 级 r2467 → “30级解锁/25级解锁”）。文本依据：`Hero_Weapon_Lock_Tip`“英雄{0}级时解锁装备系统”；`Menu_EquipageIronShop_TipsContent`“当英雄达到30级时，即可装配一件装备”。
- **实机路径**：主城「英雄」→ 曹操（30 级）→ 点装备槽（≈1660,500）→ `Open stack UI Menu_Equipage`（**英雄上下文**：右下出现「详情」+「装配」两个按钮；从铁匠铺「装备列表」进入时只有「详情」）→ 选中百里剑 → 点「装配」→ 客户端发 **3620**。
- **实抓 3620**（18:04:01，旧服务端 generic-empty 无效果）：`CSHeader type=3620 seq=170 err=0 body=4 10020812`
  = `{1: heroId=18(曹操), 2: uniqueId=2(百里剑)}`（`teamType`/`heroIndex` 未传）。
- **协议**（`analysis/apk_net_pb/cs_hero_arms.pb`）：`EquipArms_C2S_Msg {1:int32 heroId, 2:int64 uniqueId, 3:enum RaidPresetTeamType teamType, 4:int32 heroIndex}` → `EquipArms_S2C_Msg` 无字段（空 ack，3621）。
- **客户端读取链路（R159 用 Frida 导出运行中 1GB Lua 堆 `analysis/r159mem/arena.bin`（base 0x2875e000000）＋ `mem_lua` 反汇编核实）**：
  - `Menu_Equipage.lua`：`m_BtnEquip → OnClickBtnEquipOp` → 取 `self.params.heroId` + `self.chooseEquip.proto.uniqueId` → `weapon.Net:RequsetEquipArmsA2S(heroId, uniqueId, teamType, backUp, index)`；`m_BtnDetail → OnClickBtnDetail → ShowStackUI('Menu_EquipageDetails')`；`m_BtnRefine → Menu_EquipageRefine`。
  - `Menu_HeroListN.lua`：`m_BtnEquipAdd → OnBtnWeaponAddClick → WeaponUtil.EnterWeaponModule → ShowStackUI('Menu_Equipage', {heroId, teamType, ...})`（`m_BtnMountAdd` 为坐骑）。
  - `WeaponDataCtrl.lua`：`GetHeroEquipWeapon(heroId)` = `hero.Data.GetHeroDataById(heroId).lastEquipArmId` → `GetEquipDataByUId(uid).confId`；`GetUserAllWeaponsData()` 遍历 `userAttr.heroArmsInfo.arms[]` 按 `equippedHeroId` 归属。
- **服务端实现（R159）**：
  - 新增 `server/equip_arms.py`：`equip(p, fields)` / `unequip(p, hero_id)`。
    - 自建规则 ⚠️（官方配置 AOEPBIN 未还原）：英雄等级 ≥ **30**；每名英雄同时仅一件装备（旧装备自动卸下）；目标装备若在别的英雄身上 → 直接改绑（客户端 `EquipmentPut_Replace`“该装备由{0}装配中，是否卸下并装配给{1}？”已做二次确认）；`teamType`/`heroIndex` 仅记日志。
    - 成功：`hero_arms[uid].equippedHeroId = heroId`、`hero.last_equip_arm_id = uid`；失败返回 errorCode=1（`HERO_NOT_FOUND`/`ARM_NOT_FOUND`/`HERO_LEVEL_LOCKED`）不改存档。
  - `server/game_logic.py`：`t == 3620` 分支 → 成功回 `[3621 空 ack, RootAttrNtf(552)]`，日志 `EquipArms ok hero=... uid=... confId=... prevArm=... prevHero=...`。
  - `server/player_data.py::_hero_entry`：p 存在时遍历 `hero_arms` 找 `equippedHeroId == heroId` → 写 `proto_Hero` **48 equippedWeaponUniqueId / 68 armsUniqueId / 74 lastEquipArmId**（与 552 `heroArmsInfo(190).arms[].equippedHeroId(3)` 同源）。
- **实机成功（图 722–724）**：
  - 18:07:47 `3620 seq=25 body=10020812` → `EquipArms ok hero=18 uid=2 confId=200050 teamType=0 heroIndex=0 prevArm=0 prevHero=0` → `S2C 3621`（21 字节）+ 552。
  - 客户端：装备列表**百里剑卡片左下出现曹操头像**（r2502，已穿戴归属标记）；返回英雄页**装备槽显示百里剑图标 + “寻常”**、红点消失（r2503）。
  - 重启服务端 + 重连（18:08:30 Login_C2S）→ 英雄页仍显示百里剑（r2504）→ **重登保持 ✅**。
  - 存档核对：`hero_arms = [(1,200052,0),(2,200050,18),(3,200051,0)]`、`heroes[18].last_equip_arm_id=2`。
- **单测**：`Round159EquipArmsTests` 2 项（194→**196 OK**）：
  1. `test_equip_arms_basic_and_552_round159`：3620(18,2) → `[3621,552]`；存档 uid2 equipped=18；552 `heroArmsInfo` uid2 field3=18；`heroInfo` 曹操 48/68/74=[2]、孙武无 74。
  2. `test_equip_arms_replace_move_and_reject_round159`：同英雄换装旧装备自动卸下（uid2→0、uid3→18、hero74=[3]）；改绑孙武(14)后 hero14 74=[3]、曹操无 74/68；未知英雄/未知装备/等级不足(10<30) → 仅 3621 errorCode=1、不改存档。

## 1. 客户端点击区域 quirk（如实，非服务端问题）

- 装配/详情按钮可见区域在 (1320–1860, 740–800)，但多数点（1700,770 / 1650,765 / 1750,770 / 1500,770）无反应；**有效命中为下沿 (1700,785)**（18:04:01 前一序列中命中的点；18:07:47 直接点 (1700,785) 复现成功）。
- 点 (1360,770) 会误开 `Menu_EquipageRefine`（精炼）——疑为同 prefab 内隐藏按钮命中区重叠；英雄页装备槽（1660,500）与列表卡片（如 480,900）点击正常。
- 未进一步定位按钮 hitbox 偏移原因（客户端布局/多按钮重叠，如实记录）。

## 2. 日志摘录（`analysis/r159_equip_arms_live_log.txt` 9 行）

| 时间 | 事件 |
|---|---|
| 18:04:01 | `CSHeader type=3620 seq=170 body=4 10020812`（旧服务端）→ `generic empty reply for cmd3620 -> 3621`（无穿戴效果） |
| 18:07:06 | 重启后重连 `Login_C2S`（服务端载入新代码） |
| 18:07:47 | `CSHeader type=3620 seq=25 body=4 10020812` → `EquipArms ok hero=18 uid=2 confId=200050 teamType=0 heroIndex=0 prevArm=0 prevHero=0` → `S2C type=3621 (21 bytes) note=equip-arms hero=18 uid=2` |
| 18:08:30 | 再次重启服务端后 `Login_C2S`（重登）→ r2504 英雄页仍显示百里剑 |
| 18:09:15 | 恢复干净存档重启后 `Login_C2S` |

- logcat：`analysis/r159_equip_arms_live_logcat.txt`（2 行：18:09:16 reconn rsp succ；18:09:31 `Close stack UI Menu_HeroListN`）；关键行（18:07:21 reconn 成功、18:08:01 `Close stack UI Menu_Equipage`、18:08:31 reconn 成功）见当时工具输出，已写入本证据 §0–§1；另见详情页资源缺失 `video GetFullUrl can't find , heroarm_200050.mp4`（装备视频资源缺口，不影响穿戴）。

## 3. 存档 / 干净态

- 测试注入：`hero_arms` 1–3（200052 凌天凤冠 / 200050 百里剑 / 200051 太阿剑），备份 `analysis/_save_before_r159_equip.json`。
- 实机成功后存档（`analysis/_save_r159_arms_injected.json` 为穿戴前注入态备份）：`hero_arms [(2,200050,18)]`、`heroes[18].last_equip_arm_id=2`。
- 收尾已恢复 `_save_before_r159_equip.json` 并核对：**15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / hero_arms=[] / 无 last_equip_arm_id / 无 talents / 无 talent_cores / 无 weaponRecruit**；重连后 keyevent 4 退出英雄页 → 干净主城（r2506）。服务端运行中（新代码）。

## 4. 边界 ⚠️

- **卸下装备** UI 未实抓（`equip_arms.unequip` 仅服务端辅助 + 单测未覆盖 UI；R159 未验证“卸下”按钮路径/协议）。`teamType`/`heroIndex`（预设队伍装备，RPTT_MiracleCompetition/ZeroRuins 读 `raidPresetTeams.equipArms`）语义未验证。
- 换装/改绑/拒绝仅单测（未逐一实机）。装备 3D 模型仍缺 `p_ao_nc_weapon_bllxj` 等 q4 武器 prefab → 占位铁砧（R151 已知）；装备详情视频 `heroarm_200050.mp4` 缺失（本地 puffer 未核）。
- **未实现**：3618 DecomposeArms、3659 ResetArms、3655 InheritArm、3607 ForgeArms、3649–3654 Curve、精炼/符文石/雕纹/神兵/坐骑/皮肤/将印/觉醒；打铁学徒礼盒/等级语义；限时池装备集；自动分解蓝装。
- 新增 Frida 内存转储 `analysis/r159mem/arena.bin`（1GB）**不入仓库镜像**（仅本地证据）；脚本 `analysis/r159_dump_mem.py` 入库。

## 5. 证据 / 文档

- 截图 **720–725**：720 英雄页装备槽（曹操 30 级，r2486）、721 英雄上下文装备列表「详情+装配」（r2487）、722 装配后百里剑卡片显示曹操头像（r2502）、723 英雄页装备槽显示百里剑（r2503）、724 重登后仍显示百里剑（r2504）、725 干净主城（r2506）。
- 代码：`server/equip_arms.py`、`server/game_logic.py`（3620 分支）、`server/player_data.py`（`_hero_entry` 48/68/74）、`server/tests/test_protocol.py`（`Round159EquipArmsTests`）。
- 日志：`analysis/r159_equip_arms_live_log.txt`（9 行）、`analysis/r159_equip_arms_live_logcat.txt`（2 行）。
- 文档：清单 D16/§CS Round 159、README §130、update-record §155。

## 6. 下一批

D16 续：3620 卸下（实抓/实现）、3618 分解/3659 重置/3655 拓印/3607 ForgeArms 等协议族、3D 模型/视频资源、礼盒/等级、精炼/符文石/雕纹 → D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。
