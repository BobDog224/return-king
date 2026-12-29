# -*- coding: utf-8 -*-
"""Round 151 文档更新：D16 装备协议族（Arms 3620/3659/3618/3655/3607/3989 等）勘查 + 3989→3990 + 锻造等级/礼盒探测。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 151（2026-12-29）**：**D16 装备协议族勘查 + 3989 GetShowTimeArms→3990 实现 + 锻造等级/礼盒探测**——"
    "发现真正装备协议 **Arms 族**：`3620 EquipArms{heroId,uniqueId,teamType,heroIndex}`（穿戴）、`3618 DecomposeArms`、`3659 ResetArms`、`3655 InheritArm`、`3607 ForgeArms`、`3649–3654 Curve`（精炼曲线）、`3989/3990 GetShowTimeArms`；武器招募 `3663/3669/3671/3695/3700/3901/4017`；R148–R150 所用 2966/2968 属 Equipmemt 旧/另一套；"
    "装备穿戴 UI 入口仍未定位（3620 未实机）；实现 **3989→3990**（按已拥有装备回 confId 去重；实机 15:11:10 `armsId=[200052,200050,200051]`），客户端随后尝试 `p_ao_nc_weapon_bllxj.prefab.k` 但该 q4 装备武器 prefab 在 APK/puffer/设备均缺失（仅 13 把其他武器）→ 装备列表 3D 仍占位铁砧（资源缺口）；"
    "发现 **锻造等级** UI `Menu_EquipageMakeTactics`（点「打铁学徒1」进度条打开：5 档等级/晋升奖励/当前）；点礼盒报 `Menu_EquipageMakeLottery.lua:619 allReward nil`；把 552 `weaponRecruit` 注入 20/20 后界面礼盒仍 0/20、等级仍打铁学徒I → 552 field44/45/48 的界面消费口径未还原；3901→3902 奖池预览仍空；"
    "186→**187 测试 OK**。D16 仍 ⚠️ 部分闭环（R148 入口/资源、R149 锻造+列表、R150 锻造工艺 x5、R151 协议族+3989）。**下一批：D16 续（3620 入口/穿戴/精炼/分解/重置/拓印、礼盒字段、模型资源）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。**"
)

README_SEC = """
## 122. Round 151（2026-12-29）：D16 装备协议族勘查（Arms 3620/3659/3618/3655/3607/3989 等）+ 3989 GetShowTimeArms→3990 + 锻造等级 UI/礼盒探测（187 项测试）

- **目标**：续 R150 D16；找装备穿戴/精炼/重置/分解等真正协议与入口，并补齐客户端实际轮询的 3989。
- **协议族勘查（重要更正）**：解析 `cs_hero_arms.pb` + `pc_proto_ids.json` 发现 **Arms 族**（R148–R150 未列）：
  - **3620 EquipArms_C2S → 3621** `{1:heroId, 2:uniqueId(int64), 3:teamType(RaidPresetTeamType), 4:heroIndex}`（英雄穿戴装备）；**3618 DecomposeArms** `{1:coreItem ItemArray}` → `{1:itemRet}`（分解）；**3659 ResetArms** `{1:armsId int64}` → `{1:itemRet, 2:itemRetRefining}`（重置）；**3655 InheritArm** `{1:srcId, 2:targetId, 3:itemCore}`（拓印）；**3607 ForgeArms** `{1:poolId, 2:cnt}` → `{1:repeated int64 armsGet}`；**3649 StartCurve {1:armId}→{2:mapId}、3651 ChooseCurveProperty {1:armId,2:propId,3:subsId}、3653 CurvePoint {1:armId,2:pointId}**（精炼曲线/属性）；**3989 GetShowTimeArms（空）→ 3990 {1:repeated int32 armsId}**（装备 3D 展示轮询）。
  - 武器招募扩展：**3663 ChooseRecruitWeaponWish {1:poolId,2:repeated WishSlotInfo}**、**3669 ChooseRecruitWeaponWishTimeLimitPool {1:poolId,2:firstSlotRewardId,3:secondSlotRewardId}**、**3671 GrantWeaponRecruitProgressReward {1:id}→3673 {1:repeated ItemArray}**、**3695 WeaponRecruitGetReward {1:isAutoDecomposed}→3696**、**3700 GetWeaponRecruitPoolCanBeChooseWish→3701**、**3901 GetWeaponRecruitPoolPreview {1:poolId}→3902 {2:repeated PackageInfo}**、**4017 GrantWeaponRecruitGiftReward {1:repeated int32 id}→4018**。
  - 旧 `2966/2968 HeroEquipEquipmemt/HeroUnloadEquipmemt {1:heroId,2:equipmemtId}`、`2964 LevelUpEquipmemt {1:equipmemtId}`、`2970 AddNewEquipmemt {1:equipmentConfId}` 属 Equipmemt 旧/另一套；`proto_Hero` 55 `equipmentId` / 57 `equipmentDetail(proto_HeroEquipment{1:uniqueId,2:confId,3:level,4:lvUpfailTimes,5:equipHero,6:property})`。**穿戴 UI 入口仍未定位**（装备详情/英雄页/部队编辑均无装备槽；APK 有 `menu_selectheroequip_ugui`（m_Equip/m_PicHeroHead/ListBox）与 `menu_equipheroteam_ugui`（Item_EquipCircui/HeroHead）但触发未知）→ 3620/3618/3659/3655 未实机未实现。
- **服务端 R151**：`game_logic` 新增 `if t == 3989`：`GetShowTimeArms` 按 `p.hero_arms` 的 `confId` 去重（保持获得顺序）回 `3990 proto.packed_varints(1, ids)`；`_SHOWTIME_LAST` 去重日志（防场景轮询刷屏）；无装备回空 3990。
- **实机**：
  - 15:11:10 打开装备列表（save 注入 arms 1–3：200052 凌天凤冠/200050 百里剑/200051 太阿剑）：`GetShowTimeArms -> 3990 armsId=[200052, 200050, 200051] (owned arms=3)`；客户端随后按 200050 加载 `bundle/characters/a/object/weapon/p_ao_nc_weapon_bllxj.prefab.k` → **资源文件不存在**（本地 APK、`analysis/puffer` 镜像、设备 IFS 均无；puffer0 object/weapon 仅 13 把其他武器 prefab+art 26 文件）→ `WeaponSceneCtrl.GetWeaponModel` 报错并回退占位铁砧（r2411，与 R149 r2357 相同）。→ 3D 装备模型属**外部资源缺口**（需官方 puffer0 的 bllxj 等 q4 装备武器 prefab）⚠️。
  - 15:13:19 点礼盒（≈(1780,180)）→ 客户端 `Menu_EquipageMakeLottery.lua:619 OnClickBtnCollect: attempt to get length of a nil value (field 'allReward')`，未发 C2S（礼盒领取被客户端 nil 阻断）。
  - 15:13:22 点「打铁学徒1」进度条（≈(280,895)）→ 打开 **「锻造等级」`Menu_EquipageMakeTactics`**（r2413）：右上徽章「打铁学徒I」+ 晋升奖励（“解锁装备锻造，可以使用秘银和白云母锻造装备；解锁军械蛮族食铁恶徒…”），底部等级 1–5+（打铁学徒I/II/III、锤砧熟手I/II），「当前」在 1。
  - 552 语义探测：注入 `weaponRecruit={'10001':{'recruitCnt':20,'rewardIdSet':[]}}`、`totalWeaponRecruitCnt=20`、`weaponRecruitGiftCount=20` 重登（552 已发，15:12:37 登录）→ 装备锻造界面仍显示 **礼盒 0/20、打铁学徒I**、锻造等级「当前」仍在 1（r2412/r2413）→ 客户端等级/礼盒计数**不是（或不只是）由 552 field44/45/48 直接计算**，还依赖未还原字段（`allReward`/`craftInfo(46)`/`rewardIdSet` 内容等）⚠️。
  - 15:12:57 打开装备锻造客户端发 `3901 {1:10001}` → 服务端仍 generic-empty 3902（`PackageInfo{1:packageId,2:sequence}` 语义未还原，与 AOEPBIN 奖池配置相关）⚠️。
- **单测（186→187 OK）**：`Round151ShowTimeArmsTests`（无装备→3990 空；注入 4 条含重复 confId→`[200052,200050,200055]`；与 552 190 同源 4 条）。`run-tests.cmd` All tests passed。
- **边界/诚实**：装备穿戴 3620/分解 3618/重置 3659/拓印 3655/精炼 Curve 3649–3654/武器意向 3663/3669/3700 未实现未实机；装备 3D 模型资源缺口；礼盒/进度 552 语义未对上；3901/3902 未实现；限时池、自动分解蓝装、工艺等级、R150 结果卡片载荷仍待。
- **存档**：测试注入 `hero_arms` 1–3 + weaponRecruit 20/20；收尾恢复 `analysis/_save_before_r151_showtime.json` 并核对干净：15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/无 coins35/36，wish_season=10087；退出到主城（r2414）。后台 adb，未触碰官方包；资源仅模拟器 IFS。
- **证据/文档**：`analysis/r151_arms_protocol_evidence.md`、`r151_arms_showtime_live_log.txt`（6 行）、`r151_arms_showtime_live_logcat.txt`（4 行）、图 694–697；清单 D16/§CS Round 151、README §122、update-record §147。
- **下一批**：D16 续（3620 EquipArms 入口定位与实现、3618/3659/3655/Curve、礼盒/进度字段、puffer0 q4 武器模型资源、结果卡片）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。
"""

PLAN_SEC = """
## 147. Round 151（2026-12-29）：D16 装备协议族（Arms 3620/3659/3618/3655/3607/3989 等）+ 3989→3990 + 锻造等级/礼盒探测（187 项测试）

- 协议族更正：真正装备协议为 Arms 族：3620 EquipArms{heroId,uniqueId,teamType,heroIndex}、3618 DecomposeArms、3659 ResetArms、3655 InheritArm、3607 ForgeArms{poolId,cnt}、3649–3654 Curve（精炼曲线）、3989/3990 GetShowTimeArms；武器招募 3663/3669/3671/3695/3700/3901/4017；2966/2968/2964/2970 属 Equipmemt 旧套。
- 服务端：`game_logic` `3989` → `3990`（`p.hero_arms` confId 去重；`_SHOWTIME_LAST` 去重日志；无装备空）。实机 15:11:10 `armsId=[200052,200050,200051]`。
- 实机发现：装备列表 3D 按 200050 加载 `p_ao_nc_weapon_bllxj.prefab.k` → 资源不存在（APK/puffer/设备仅 13 把其他武器模型）→ 占位铁砧（外部资源缺口）；点礼盒 → `Menu_EquipageMakeLottery.lua:619 allReward nil` 无 C2S；点打铁学徒进度条 → `Menu_EquipageMakeTactics` 锻造等级 UI（5 档/晋升奖励/当前，r2413）；注入 552 weaponRecruit 20/20 后礼盒仍 0/20、等级仍 I → 552 44/45/48 界面消费口径未还原；3901→3902 仍空（PackageInfo/AOEPBIN）。
- 单测 186→187 OK（Round151ShowTimeArmsTests）；证据 `analysis/r151_arms_protocol_evidence.md`、`r151_arms_showtime_live_log.txt`（6 行）、`r151_arms_showtime_live_logcat.txt`（4 行）、图 694–697；文档 清单 D16/§CS Round 151、README §122、本 §147。
- 干净态：恢复 `_save_before_r151_showtime.json`（15 英雄/22 道具/7003=150/coins15=1000013746/无 hero_arms/无 weaponRecruit），r2414 主城。
- 下一批：D16 续（3620 入口/穿戴/分解/重置/拓印/Curve、礼盒字段、模型资源、结果卡片）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。
"""

CHECKLIST_SEC = """
## CS. Round 151（2026-12-29）：D16 装备协议族勘查（Arms 3620/3659/3618/3655/3607/3989 等）+ 3989 GetShowTimeArms→3990 + 锻造等级/礼盒探测（187 项测试）

- **目标**：续 R150 D16；定位穿戴/精炼/分解/重置等协议与入口；补客户端轮询的 3989。
- **协议族勘查（更正）**：`cs_hero_arms.pb`：**3620 EquipArms {1:heroId,2:uniqueId,3:teamType,4:heroIndex}→3621**（穿戴）、**3618 DecomposeArms {1:coreItem}→{1:itemRet}**、**3659 ResetArms {1:armsId}→{1:itemRet,2:itemRetRefining}**、**3655 InheritArm {1:srcId,2:targetId,3:itemCore}**、**3607 ForgeArms {1:poolId,2:cnt}→{1:armsGet}**、**3649/3651/3653 Curve**、**3989 GetShowTimeArms→3990 {1:repeated int32 armsId}**；武器招募 **3663/3669/3671/3695/3700/3901/4017**；旧 2966/2968/2964/2970 属 Equipmemt 套。**穿戴 UI 入口仍未定位**（APK 有 `menu_selectheroequip_ugui`/`menu_equipheroteam_ugui`）→ 3620 等未实机未实现。
- **服务端 R151**：`game_logic` 3989 分支 → 3990（`p.hero_arms` confId 去重保序；`_SHOWTIME_LAST` 防轮询刷屏；无装备空）；`Round151ShowTimeArmsTests` 1 项；**186→187 OK**。
- **实机**：15:11:10 `GetShowTimeArms -> 3990 armsId=[200052,200050,200051]`（arms 1–3 注入）；装备列表按 200050 加载 `p_ao_nc_weapon_bllxj.prefab.k` → 资源不存在（APK/puffer/设备无，puffer0 weapon 仅 13 把其他武器）→ 占位铁砧（r2411，外部资源缺口）；点礼盒 → `Menu_EquipageMakeLottery.lua:619 allReward nil` 无 C2S；点打铁学徒进度条 → `Menu_EquipageMakeTactics` 锻造等级（5 档/晋升奖励/当前，r2413）；注入 552 weaponRecruit 20/20（15:12:37 登录）后礼盒仍 0/20、等级仍 I（r2412/r2413）→ 552 44/45/48 界面消费口径未还原；15:12:57 `3901 {1:10001}` 仍回空 3902。
- **未完成 ⚠️**：3620/3618/3659/3655/Curve/3663/3669/3700 未实现未实机；装备 3D 模型资源缺口；礼盒/进度字段；3901/3902；限时池、自动分解蓝装、工艺等级、R150 结果卡片载荷。
- **边界**：测试注入 `hero_arms` 1–3 + weaponRecruit 20/20；已恢复 `_save_before_r151_showtime.json` 并核对干净（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit/无 hero_arms/无 coins35/36，wish_season=10087；r2414 主城）。后台 adb，未触碰官方包；资源仅模拟器 IFS。
- **证据/文档**：`analysis/r151_arms_protocol_evidence.md`、`r151_arms_showtime_live_log.txt`（6 行）、`r151_arms_showtime_live_logcat.txt`（4 行）、图 694–697；清单 D16/本 §CS Round 151、README §122、update-record §147。
- **下一批**：D16 续（3620 入口/穿戴/分解/重置/拓印/Curve、礼盒字段、模型资源、结果卡片）→ 奖池推荐/复刻日历 → D17 剩余 → D13 入口 → D15 后续。
"""

D16_NEW = (
    "| D16 | 英雄装备/武器/将印/皮肤/坐骑/传承 | ⚠️ | "
    "**分轮实机进展**：**R148** 铁匠铺入口（主城菜单→`Menu_EquipageIronShop`）+Puffer-4 等资源→3D 场景；官方表/协议勘查；热更表 10001–10019+1288 武器池+552 44/45/48；**R149** 装备锻造实机闭环：`Menu_EquipageMakeLottery` 打开→快速填充 10/10→492 扣 25031 秘银/25032 白云母→官方 f78 六件 q4 等概率随机→`p.hero_arms`→552 `heroArmsInfo(190)`→装备列表 `Menu_Equipage` 已拥有（冷启动保留；根因：热更需冷启动、1288 field9/10 秒/小时、field1 保持 46）；**R150** 锻造工艺：锻造五次 `recruitType=2`（材料 0/10→0/50、25+25=50/50）、快速锻造 `field13=1`、自动分解稀有碎片 `field11=1`；服务端 x5/x10，两次 x5 共 10 件入包（材料 60→35→10，total=10），装备列表六件全已拥有；**R151** 装备协议族更正：真正穿戴/分解/重置/拓印/精炼为 **Arms 族 3620 EquipArms / 3618 DecomposeArms / 3659 ResetArms / 3655 InheritArm / 3607 ForgeArms / 3649–3654 Curve**，3989 `GetShowTimeArms`→3990 已实现（实机 armsId=[200052,200050,200051]）；发现锻造等级 UI `Menu_EquipageMakeTactics`。187 测试。"
    "**未完成 ⚠️**：穿戴入口未定位（3620 未实机；2966/2968 属 Equipmemt 旧套）；装备 3D 模型缺 `p_ao_nc_weapon_bllxj` 等 q4 武器 prefab（APK/puffer/设备均无，仅 13 把其他武器）→ 占位铁砧；礼盒/打铁学徒等级 552 语义未对上（注入 20/20 界面仍 0/20、等级 I；点礼盒 `allReward nil`）；`Menu_EquipageMakeResult` 结果卡片空白（载荷口径未还原）；3901/3902 预览空；限时池 10003–10019 拒绝；自动分解无蓝装；工艺等级校验未做；精炼/符文石/重置/分解/拓印/雕纹/装备碎片/神兵/坐骑/皮肤/觉醒/将印未实现；AOEPBIN 概率/保底/命定自建。 | "
    "**Round 148–151 证据**：`analysis/r148_equip_weapon_survey_evidence.md`、`r149_equip_forge_evidence.md`、`r150_equip_craft_evidence.md`、`r151_arms_protocol_evidence.md`、`r14*/r15*_live_log*.txt`、图 663–697 |"
)


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    assert "## 122. Round 151" not in s
    s = s.rstrip("\n") + "\n" + README_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    assert "## 147. Round 151" not in s
    s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    idx = next(i for i, l in enumerate(L) if l.startswith("| D16 |"))
    assert len(L[idx].split(" | ")) == 5, L[idx][:80]
    L[idx] = D16_NEW
    s = "\n".join(L)
    assert "## CS. Round 151（2026-12-29）" not in s
    s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("checklist updated")


if __name__ == "__main__":
    main()
