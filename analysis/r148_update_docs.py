# -*- coding: utf-8 -*-
"""Round 148 文档更新：D16 装备/锻造入口+资源+勘查+武器池数据链路（装备锻造 UI 未闭环）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 148（2026-12-29）**：**D16 装备/锻造——入口/资源/勘查落地，装备锻造 UI 仍未闭环**——"
    "找到入口：主城展开菜单「铁匠铺」→ `Menu_EquipageIronShop`（建筑 239；官方文本“铁匠铺锻造装备/英雄30级装配一件”）；"
    "补推 **Puffer-4（267 文件 151MB，铁匠铺场景 170 文件）/puffer0 characters/a/object（60 文件）/puffer1 soldier（403 文件）+ ui/atlas（1429 文件）** 并重建索引 → "
    "**铁匠铺 3D 场景与装备锻造入口实机正常渲染**（原黑屏/缺资源）；官方表/协议勘查：`HeroArmsConf` 61 行（装备 200000+）、`HeroArmsMiscConf`/`ArmsRefiningConfig` 59 行、`HeroWeapon*`/`WeaponRecruit*` 可读，装备锻造池=65535 `HeroRecruitGeneralPool` **10001–10019**（type20/21）；"
    "服务端：热更表并入 10001–10019（119→138 行，1379 79228B 实机推送）+ 1288 field9/10 武器池 + 552 `heroRecruit.rookieWeaponPoolInfo(44)/45/48`；单测 179→180。"
    "**未闭环**：`Menu_EquipageMakeLottery` 仍报“拉取奖池 服务器下发数据为空”自关（数据源未完全定位）；492 锻造抽卡/装备背包/装备/精炼/符文石/重置未实现（D16 ❌/⚠️，不做假成功）。"
    "R147 天赋激活（曹操 8/8）、R146 心愿、R145 属性点保持。**D9 官方阈值仍 ⚠️（AOEPBIN）；下一批 D16 续（奖池数据源/武器状态与装备）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口 → D17 剩余。**"
)

README_SEC = """
## 119. Round 148（2026-12-29）：D16 装备/锻造——铁匠铺入口与 Puffer-4 场景资源补齐（3D 场景/装备锻造实机打开）+ 官方表/协议勘查 + 1288/552/热更表武器池数据链路（装备锻造 UI 未闭环，180 项测试）

- **目标**：按监督批次主攻 D16（装备/武器/将印/皮肤/坐骑/传承）；先定位入口与官方表/协议，能闭环的做实机，不伪造。
- **入口与资源（实机，图 663–667）**：主城右下展开菜单「铁匠铺」（铁砧图标，(1557,573)）→ `Menu_EquipageIronShop`。原为 2D 占位/黑屏：缺 **Puffer-4**（`dynamic/puffer4`：267 文件 151MB，`bundle/scenes/blacksmith_shop` 170 文件、`p_blacksmith_shop_armaments.prefab*` 等）与 puffer0 `characters/a/object`（60 文件 19.2MB，含 `p_ao_nc_weapon_jwys.prefab`）、puffer1 `characters/a/soldier`（403 文件 386MB）/`ui/atlas/{module,puffer}`（1429 文件 223MB）。按 R33 方式只增推送 + `chown u0_a51`/`chmod a+rX` + 删除 `DynamicResIndexCache.txt` 重建 + 冷启动客户端 → **铁匠铺 3D 场景（熔炉/铁砧/图纸）与「装备锻造」图标正常渲染**（r2316）。注意 `adb push dir remote/` 会平铺内容，需先建目标子目录或 `push dir/. remote/`；本轮平铺后已在设备 mv 归位。
- **官方配置/协议勘查**：`HeroArmsConf` 61 行（装备 200000–200060：竹节弓/乌金枪/精铁剑…；f2 兵种 1–5、f6/f7 培养材料 25034/25035、f9 品质、f22 精炼组、f23 名称/f24 描述/f16 属性）；`HeroArmsMiscConf`（等级上限 30、材料 25012/25015、冷却 43200s）；`ArmsRefiningConfig` 59 行；`HeroWeaponConf` 32 行（100001+ 断钢剑等）、`HeroWeaponBlueprintConf` 4 行、`HeroWeaponFetterConf` 17 行、`HeroWeaponPropConf` 36 行、`HeroWeaponRefineLevelConf` 17 行、`HeroWeaponTalentConf` 8 行、`HeroWeaponTalentMatchingDegreeConf` 8 行、`WeaponRecruitRewardData` 18 行（打铁学徒 I–…）、`WeaponRecruitGiftData` 3 行、`WeaponLuckyModeConf` 2 行、`WeaponBuildViewConf` 5 行；`GeneralLotteryPoolConf/Control`、`LotteryMiscConf`、`OnlineLotteryConfData` 为 AOEPBIN 不可读。装备锻造池=65535 `HeroRecruitGeneralPool` **10001–10019**（type20 常驻：10001 善工利器/10002 大匠用材；type21 限时：10003 断玉熔金…10019 坐钓龙泉；消耗 198/928）。协议：`492 RecruitHero_C2S` 武器扩展 11–16 字段；`2628/2630/2660` 装备武器、`2545/2595/2603/2605` 锻造/精炼/重置/分解、`2662–2669` 武器天赋；`2964–2971` 装备；`1288` field9/10 `WeaponRookiePoolInfo`；`552` `heroRecruit.rookieWeaponPoolInfo(44)/totalWeaponRecruitCnt(45)/weaponRecruitGiftCount(48)`、`userAttr.heroArmsInfo(190)`、`heroWeaponInfo(152)`、`proto_Hero.equippedWeaponUniqueId(48)/equipmentId(55)/equipmentDetail(57)`。
- **服务端（R148）**：`analysis/r148_build_hotfix_pool.py` 把 65535 的 10001–10019 原始行并入 `server/hotfix/HeroRecruitGeneralPool_replace.pbin`（119→138 行；原 26 心愿池/row500 全保留；备份 `analysis/r148_HeroRecruitGeneralPool_replace.r147.bak`）→ 登录 1379 推 79,228B；`hero_recruit.build_time_limit_pool_s2c` 增 field9（10001/10002 isNeverEnd=1）与 field10（10003–10019；时间自建 ⚠️）；`player_data._hero_recruit_attr` 增 field44（19 条，随 `hero_recruit.weaponRecruit` 状态）/45/48；field1 保持 46 条（曾试加 10001–10019 招募页 46→65 且未解决，已回退）。
- **单测（179→180 OK）**：`Round148WeaponEquipPoolTests.test_equip_pool_hotfix_and_1288_552_fields_round148`：热更表 138 行/10001–10019/type20,21/原行保留；1288 field9/10/field1=46；552 field44 19 条 + field45/48 + weaponRecruit 状态联动；1287→1288。
- **未闭环（如实，图 666）**：`Menu_EquipageMakeLottery`（装备锻造）开页仍报 `[mmmyyliu] 拉取奖池 服务器下发数据为空 防止卡死直接关闭界面` 并自关；已补 1288 field9/10 + 552 field44/45/48 + 热更表 10001–10019 仍未解决 → “奖池”读取源未完全定位（`GeneralLotteryPoolConf` AOEPBIN / 另一活动奖池推送待查；`modbundle_weapon.tba` 为混淆字节码无明文串）。未实现：492 锻造抽卡/装备背包/装备/精炼/符文石/重置/分解/武器天赋/武器招募/坐骑/皮肤/觉醒/神兵（D16 保持 ❌/⚠️，无假按钮/假成功）。
- **边界**：Puffer 资源变更仅在模拟器 IFS（未改仓库 APK/Puffer 源、未触碰 com.tencent.tmaoe）；旧 `Menu_EquipageMakeLottery` 实例 OnUpdate 刷屏为自关后未销毁的客户端边界；未注入/未改玩家存档（干净档 15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit）。
- **证据**：`analysis/r148_equip_weapon_survey_evidence.md`、`r148_equip_weapon_live_log.txt`（117 行服务器）、`r148_equip_weapon_live_logcat.txt`（40 行客户端）、`r148_build_hotfix_pool.py`、`r148_HeroRecruitGeneralPool_replace.r147.bak`、图 663–667。
- **下一批**：D16 续（定位装备锻造奖池数据源；或先做 `userAttr.heroWeaponInfo(152)` + 2628/2630 装备/卸下与装备列表）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口（如确无入口保持单测+⚠️）→ D17 剩余。
"""

PLAN_SEC = """
## 144. Round 148（2026-12-29）：D16 装备/锻造——铁匠铺入口/资源补齐（3D 场景实机）+ 表/协议勘查 + 1288/552/热更表武器池（装备锻造 UI 未闭环，180 项测试）

- 入口：主城展开菜单「铁匠铺」→ `Menu_EquipageIronShop`（建筑 239；官方文本“铁匠铺锻造装备/30级装配一件”）。
- 资源（I4）：补推 Puffer-4（267 文件 151MB；blacksmith_shop 170 文件）、puffer0 characters/a/object（60 文件）、puffer1 characters/a/soldier（403 文件）+ ui/atlas/{module,puffer}（1429 文件）→ chown/chmod + 重建 DynamicResIndexCache + 冷启动 → 铁匠铺 3D 场景/装备锻造入口渲染（图 665/r2316）。平铺风险：`adb push dir remote/` 会平铺，已 mv 归位；后续先 mkdir 再 push dir/.。
- 勘查：HeroArmsConf 61 行/ArmsRefiningConfig 59 行/HeroWeapon* 13 张/WeaponRecruit* 可读；GeneralLottery*/Lottery* AOEPBIN；装备锻造池 10001–10019（type20/21）；协议 1288 field9/10、552 heroRecruit 44/45/48、heroArmsInfo(190)、heroWeaponInfo(152)、2628/2630/2545/2595/2603/2605/2662–2669、2964–2971、492 武器扩展 11–16。
- 服务端：hotfix HeroRecruitGeneralPool 119→138 行（并入 10001–10019 原始行；备份 .r147.bak；1379 79228B 实机）；1288 field9/10；552 field44/45/48（weaponRecruit 状态）；field1 保持 46（试加后回退）；180 测试 OK（Round148WeaponEquipPoolTests）。
- 未闭环：Menu_EquipageMakeLottery 仍“拉取奖池 服务器下发数据为空”自关（数据源未定位；GeneralLotteryPoolConf AOEPBIN/module_weapon.tba 混淆）；492 锻造/装备背包/装备/精炼/符文石/重置未实现（D16 ❌/⚠️）。
- 干净态：未注入存档（15 英雄/22 道具/7003=150/无 talents/无 weaponRecruit）；证据 `analysis/r148_equip_weapon_survey_evidence.md`、`r148_equip_weapon_live_log.txt`、`r148_equip_weapon_live_logcat.txt`、图 663–667；文档 清单 D16/§CS Round 148、README §119、本 §144。
- 下一批：D16 续（奖池数据源/武器状态与装备）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口 → D17 剩余。
"""

CHECKLIST_SEC = """
## CS. Round 148（2026-12-29）：D16 装备/锻造——铁匠铺入口/资源补齐（3D 场景实机）+ 表/协议勘查 + 1288/552/热更表武器池（装备锻造 UI 未闭环，180 项测试）

- **目标**：按监督批次主攻 D16；定位入口与官方表/协议，能闭环的做实机，不伪造。
- **入口/资源（实机，图 663–667）**：主城展开菜单「铁匠铺」（(1557,573)）→ `Menu_EquipageIronShop`；建筑 239=铁匠铺。补推 **Puffer-4**（267 文件 151MB；`bundle/scenes/blacksmith_shop` 170 文件）、puffer0 `characters/a/object`（60 文件，含 `p_ao_nc_weapon_jwys.prefab`）、puffer1 `characters/a/soldier`（403 文件）+ `ui/atlas/{module,puffer}`（1429 文件）→ chown u0_a51/chmod a+rX + 删 `DynamicResIndexCache.txt` 重建 + 冷启动 → 铁匠铺 3D 场景与「装备锻造」渲染正常（r2316）。`adb push dir remote/` 平铺内容，已 mv 归位（soldier→`characters/a/soldier`；atlas→`module/`、`puffer/`）。
- **官方表/协议勘查**：`HeroArmsConf` 61 行（200000+ 竹节弓/乌金枪/精铁剑…；f2 兵种、f6/f7 材料 25034/25035、f9 品质、f22 精炼组、f23/f24 名/描述、f16 属性）、`HeroArmsMiscConf`、`ArmsRefiningConfig` 59 行、`HeroWeaponConf` 32 行、`HeroWeaponBlueprintConf` 4、`HeroWeaponFetterConf` 17、`HeroWeaponPropConf` 36、`HeroWeaponRefineLevelConf` 17、`HeroWeaponTalentConf` 8、`HeroWeaponTalentMatchingDegreeConf` 8、`WeaponRecruitRewardData` 18、`WeaponRecruitGiftData` 3、`WeaponLuckyModeConf` 2、`WeaponBuildViewConf` 5（可读）；`GeneralLotteryPoolConf/Control`、`LotteryMiscConf`、`OnlineLotteryConfData`（AOEPBIN）。装备锻造池=65535 `HeroRecruitGeneralPool` **10001–10019**（type20 常驻 10001 善工利器/10002 大匠用材；type21 限时 10003 断玉熔金…10019 坐钓龙泉；198/928）。协议：`492` 武器扩展 11–16；`2628/2630/2660`、`2545/2595/2603/2605`、`2662–2669`、`2964–2971`、`1382/1383/1398/1399`、`2816/2817`、`5294–5297/5377/5378`、`5951–5953`；`1288 field9/10`；`552 heroRecruit 44/45/48`、`userAttr.heroArmsInfo(190)`、`heroWeaponInfo(152)`、`proto_Hero 48/55/57`。
- **服务端（R148）**：`r148_build_hotfix_pool.py` 将 10001–10019 原始行并入 `server/hotfix/HeroRecruitGeneralPool_replace.pbin`（119→138；原 26 心愿池/row500 保留；备份 `.r147.bak`；1379 79228B 实机推送）；`1288` field9（10001/10002 isNeverEnd=1）+ field10（10003–10019，时间自建 ⚠️）；`552` field44（19 条，随 `hero_recruit.weaponRecruit`）/45/48；field1 保持 46（试加 19 条 46→65 且无效已回退）。
- **单测（179→180 OK）**：`Round148WeaponEquipPoolTests.test_equip_pool_hotfix_and_1288_552_fields_round148`。
- **未闭环（如实）**：`Menu_EquipageMakeLottery`（装备锻造）仍报 `拉取奖池 服务器下发数据为空` 自关（图 666/r2322）；补 1288/552/热更表后仍未解决 → 奖池数据源未完全定位（`GeneralLotteryPoolConf` AOEPBIN / 另一活动奖池；`modbundle_weapon.tba` 混淆字节码）。未实现：492 锻造抽卡/装备背包/装备/精炼/符文石/重置/分解/武器天赋/武器招募/坐骑/皮肤/觉醒/神兵 → D16 保持 ❌/⚠️，无假按钮/假成功。
- **边界**：资源变更仅模拟器 IFS、未改仓库 APK/Puffer 源、未触碰官方包；旧 MakeLottery 实例 OnUpdate 刷屏为客户端自关未销毁边界；未注入/未改玩家存档（15 英雄/22 道具/7003=150/coins15=1000013746/无 talents/无 weaponRecruit）。
- **证据/文档**：`analysis/r148_equip_weapon_survey_evidence.md`、`r148_equip_weapon_live_log.txt`（117 行）、`r148_equip_weapon_live_logcat.txt`（40 行）、`r148_build_hotfix_pool.py`、`r148_HeroRecruitGeneralPool_replace.r147.bak`、图 663–667；清单 D16/本 §CS Round 148、README §119、update-record §144。
- **下一批**：D16 续（定位装备锻造奖池数据源；或先做 heroWeaponInfo(152)+2628/2630 装备/卸下与装备列表）→ 奖池推荐/复刻日历 → D13 1031/244/490 入口 → D17 剩余。
"""

D16_NEW = (
    "| D16 | 英雄装备/武器/将印/皮肤/坐骑/传承 | ❌ | "
    "**⚠️ R148 勘查/入口/资源打通，装备锻造 UI 未闭环（未实现）**：入口=主城菜单「铁匠铺」→`Menu_EquipageIronShop`（建筑 239）；补推 Puffer-4（267 文件 151MB，blacksmith_shop 170 文件）/puffer0 object（60）/puffer1 soldier（403）+ui/atlas（1429）→ **铁匠铺 3D 场景与装备锻造入口实机渲染**（图 665/r2316）；官方表 `HeroArmsConf` 61 行/`ArmsRefiningConfig` 59/`HeroWeapon*`/`WeaponRecruit*` 可读，`GeneralLottery*` AOEPBIN；锻造池=65535 `HeroRecruitGeneralPool` 10001–10019（type20/21）；协议 492 武器扩展/2628/2630/2545/2595/2603/2605/2662–2669/2964–2971 等已列；服务端热更表并入 10001–10019（119→138）+1288 field9/10+552 heroRecruit 44/45/48（单测 180 OK）。**未闭环**：`Menu_EquipageMakeLottery` 仍“拉取奖池 数据为空”自关（数据源未定位）；492 锻造/装备背包/装备/精炼/符文石/重置未实现。 | "
    "**Round 148 证据**：`analysis/r148_equip_weapon_survey_evidence.md`、`r148_equip_weapon_live_log.txt`（117 行）、`r148_equip_weapon_live_logcat.txt`（40 行）、`r148_build_hotfix_pool.py`、图 663–667 |"
)


def main() -> None:
    # README
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    assert "## 119. Round 148" not in s
    s = s.rstrip("\n") + "\n" + README_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("README updated")
    # plan
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    assert "## 144. Round 148" not in s
    s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("plan updated")
    # checklist
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    # D16 row replace
    idx = next(i for i, l in enumerate(L) if l.startswith("| D16 |"))
    assert len(L[idx].split(" | ")) == 5, L[idx][:80]
    L[idx] = D16_NEW
    s = "\n".join(L)
    assert "## CS. Round 148（2026-12-29）" not in s
    s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
    open(p, "w", encoding="utf-8", newline="\n").write(s)
    print("checklist updated")


if __name__ == "__main__":
    main()
