# -*- coding: utf-8 -*-
"""Round 159 文档更新：D16 装备穿戴实机闭环——英雄页装备槽入口 + 3620 EquipArms 实抓 + 服务端实现/单测（196 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 159（2026-12-29）**：**D16 装备穿戴实机闭环——英雄页装备槽入口 + 3620 `EquipArms` 实抓 + 服务端实现（196 测试）**——"
    "更正 R150“英雄页无装备槽”误判：英雄页 `Menu_HeroListN`「尚无天赋」横幅右侧两格 = **装备槽（剑形 +，30 级解锁）**/**坐骑槽（马形 +，25 级解锁）**；"
    "曹操(18, 30 级) 点装备槽 → `Menu_Equipage`（英雄上下文，右下「详情」+「装配」）→ 点「装配」实抓 **3620 body `10020812` = {1:heroId=18, 2:uniqueId=2 百里剑}**；"
    "服务端新增 `server/equip_arms.py`（自建：等级≥30/每英雄一件/改绑自动卸旧）+ `game_logic` 3620 分支（成功 `3621`+552）+ `player_data._hero_entry` 补 proto_Hero 48/68/74；"
    "18:07:47 `EquipArms ok hero=18 uid=2 confId=200050` → 装备列表百里剑卡片显示曹操头像（r2502）→ 英雄页装备槽显示百里剑（r2503）→ 重启重连仍显示（r2504）；单测 `Round159EquipArmsTests` 2 项（194→**196 OK**）。"
    "边界：卸下装备 UI 未实抓（`unequip` 仅服务端辅助）；`teamType`/`heroIndex`（预设队伍）语义未验证；换装/改绑/拒绝仅单测；装备 3D 模型 `p_ao_nc_weapon_bllxj` 等仍缺（占位铁砧）、详情视频 `heroarm_200050.mp4` 缺；3618/3659/3655/3607 等未实现。存档已恢复干净（15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 talents）。"
    "**下一批：D16 续（卸下/3618/3659/3655/3607、资源、礼盒/等级）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。**"
)

README_SEC = """
## 130. Round 159（2026-12-29）：D16 装备穿戴实机闭环——英雄页装备槽入口 + 3620 `EquipArms` 实抓 + 服务端实现（194→196 项测试）

- **目标**：续 R151“穿戴入口未定位”——定位 3620 `EquipArms` 的 UI 触发并实现服务端，实机闭环。
- **入口更正（R150 误判）**：英雄页 `Menu_HeroListN`「尚无天赋」横幅右侧两格 = **装备槽（剑形 +，30 级解锁）** 与 **坐骑槽（马形 +，25 级解锁）**（r2486 曹操 30 级；廉颇 1 级 r2467 显示“30级解锁/25级解锁”）。官方文本：`Hero_Weapon_Lock_Tip`“英雄{0}级时解锁装备系统”；`Menu_EquipageIronShop_TipsContent`“当英雄达到30级时，即可装配一件装备”。
- **实机路径**：主城「英雄」→ 曹操（30 级）→ 点装备槽 ≈(1660,500) → `Menu_Equipage`（**英雄上下文**：右下出现「详情」+「装配」；从铁匠铺「装备列表」进入只有「详情」）→ 选百里剑 → 点「装配」→ 发 3620。
- **实抓 3620**（18:04:01，旧服务端 generic-empty 无效果）：`CSHeader type=3620 seq=170 body=4 10020812` = `{1:heroId=18(曹操), 2:uniqueId=2(百里剑)}`。协议：`EquipArms_C2S {1:heroId, 2:uniqueId(int64), 3:teamType, 4:heroIndex}` → `EquipArms_S2C` 无字段（空 ack，3621）。
- **客户端读取链路（Frida 导出 1GB Lua 堆 `analysis/r159mem/arena.bin` + `mem_lua` 反汇编核实）**：`Menu_Equipage` `m_BtnEquip → OnClickBtnEquipOp → weapon.Net:RequsetEquipArmsA2S(...)`；`Menu_HeroListN` `m_BtnEquipAdd → OnBtnWeaponAddClick → ShowStackUI('Menu_Equipage', {heroId,...})`；`WeaponDataCtrl.GetHeroEquipWeapon(heroId)` 读 `hero.lastEquipArmId` → `GetEquipDataByUId` → confId；`GetUserAllWeaponsData` 按 `heroArmsInfo.arms[].equippedHeroId` 归属。
- **服务端实现**：
  - `server/equip_arms.py`（新增）：`equip()` / `unequip()`；自建规则 ⚠️：等级 ≥ 30、每名英雄同时仅一件装备（旧装备自动卸下）、目标装备在别的英雄身上直接改绑（`EquipmentPut_Replace` 已二次确认）、`teamType/heroIndex` 仅记日志；失败 errorCode=1 不改存档。
  - `server/game_logic.py`：`t == 3620` → 成功 `[3621 空 ack, RootAttrNtf(552)]`，日志 `EquipArms ok ...`。
  - `server/player_data.py::_hero_entry`：按 `hero_arms[].equippedHeroId==heroId` 写 `proto_Hero` **48 equippedWeaponUniqueId / 68 armsUniqueId / 74 lastEquipArmId**（与 552 `heroArmsInfo(190).arms[].equippedHeroId(3)` 同源）。
- **实机成功（图 722–724）**：18:07:47 `EquipArms ok hero=18 uid=2 confId=200050 teamType=0 heroIndex=0 prevArm=0 prevHero=0` → 3621 + 552 → 装备列表**百里剑卡片左下出现曹操头像**（r2502）→ 英雄页**装备槽显示百里剑图标+“寻常”**、红点消失（r2503）→ 重启服务端重连（18:08:30 Login_C2S）后仍显示百里剑（r2504，重登保持）。存档：`hero_arms=[(1,200052,0),(2,200050,18),(3,200051,0)]`、`heroes[18].last_equip_arm_id=2`。
- **单测**：`Round159EquipArmsTests` 2 项 → **194→196 OK**：基本穿戴+552（3621/552、equippedHeroId、48/68/74）；换装（旧装备卸下）/改绑（原英雄字段清空）/拒绝（未知英雄、未知装备、等级 10<30 → 仅 3621 errorCode=1 不改存档）。
- **客户端点击 quirk（如实）**：可见按钮区 (1320–1860, 740–800)，但有效命中在**下沿 (1700,785)**；多数 (1700,770)/(1650,765)/(1750,770) 无反应；点 (1360,770) 会误开 `Menu_EquipageRefine`（精炼）——疑隐藏按钮命中区重叠，未继续定位。
- **边界 ⚠️**：卸下装备 UI 未实抓（`unequip` 仅服务端辅助）；`teamType/heroIndex`（预设队伍装备）语义未验证；换装/改绑/拒绝仅单测；装备 3D 模型仍缺 `p_ao_nc_weapon_bllxj` 等（占位铁砧）；详情页视频 `heroarm_200050.mp4` 缺失（logcat `video GetFullUrl can't find`，不影响穿戴）；3618/3659/3655/3607/3649–3654 未实现；礼盒/等级、限时池、精炼/符文石/雕纹/神兵/坐骑/皮肤/将印/觉醒未做。
- **干净态**：测试注入 `hero_arms` 1–3；收尾恢复 `_save_before_r159_equip.json` 并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 talents/无 talent_cores/无 weaponRecruit；重连后退出英雄页回主城（r2506）；服务端运行中（新代码）。
- **证据/文档**：`analysis/r159_equip_arms_evidence.md`、`r159_equip_arms_live_log.txt`（9 行）、`r159_equip_arms_live_logcat.txt`（2 行）、`r159_dump_mem.py`（`r159mem/arena.bin` 仅本地）、图 720–725；清单 D16/§CS Round 159、README §130、update-record §155。
- **下一批**：D16 续（卸下实抓、3618 分解/3659 重置/3655 拓印/3607 ForgeArms、3D 模型/视频资源、礼盒/等级、精炼/符文石/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。
"""

PLAN_SEC = """
## 155. Round 159（2026-12-29）：D16 装备穿戴实机闭环（英雄页装备槽→「装配」→3620 EquipArms 服务端+单测；196 项测试）

- 入口更正：英雄页「尚无天赋」横幅右侧两格 = 装备槽（剑形 +，30 级解锁）/ 坐骑槽（马形 +，25 级解锁）；R150“英雄页无装备槽”系误判。曹操(18,30级) 点装备槽 → `Menu_Equipage`（英雄上下文，右下「详情」+「装配」）。
- 实抓 3620：`body=10020812` = {heroId=18, uniqueId=2 百里剑}（18:04:01）；协议 `EquipArms_C2S {1:heroId,2:uniqueId,3:teamType,4:heroIndex}` → S2C 空 ack 3621。
- 实现：`server/equip_arms.py`（自建：等级≥30、每英雄一件、改绑自动卸旧、失败 errorCode=1 不改档）+ `game_logic` 3620 分支（成功 `[3621, RootAttrNtf]`）+ `player_data._hero_entry` 补 proto_Hero 48/68/74（依据 Frida 内存反汇编：WeaponDataCtrl.GetHeroEquipWeapon 读 lastEquipArmId；Menu_HeroListN 读 armsUniqueId）。
- 实机：18:07:47 `EquipArms ok hero=18 uid=2 confId=200050` → 百里剑卡片显示曹操头像（r2502）→ 英雄页装备槽显示百里剑（r2503）→ 重启重连仍显示（r2504）；存档 equippedHeroId=18、last_equip_arm_id=2。
- 单测 `Round159EquipArmsTests` 2 项（194→196 OK）；客户端点击 quirk：有效命中在下沿 (1700,785)、点 (1360,770) 误开精炼页（如实）。
- 边界：卸下 UI 未实抓；teamType/heroIndex 未验证；换装/改绑/拒绝仅单测；3D 模型/视频资源缺；3618/3659/3655/3607 等未实现。
- 存档恢复干净（15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 talents）；证据 `analysis/r159_equip_arms_evidence.md`、`r159_equip_arms_live_log*.txt`、图 720–725；文档 清单 D16/§CS Round 159、README §130、本 §155。
- 下一批：D16 续 → D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。
"""

CHECKLIST_SEC = """
## CS. Round 159（2026-12-29）：D16 装备穿戴实机闭环——英雄页装备槽 + 3620 `EquipArms` 实抓 + 服务端实现（194→196 项测试）

- **目标**：续 R151 遗留——定位 3620 `EquipArms` 的 UI 入口并实现服务端，实机闭环。
- **入口更正（R150“英雄页无装备槽”系误判）**：英雄页 `Menu_HeroListN`「尚无天赋」横幅右侧两格 = **装备槽（剑形 +，30 级解锁）** 与 **坐骑槽（马形 +，25 级解锁）**（r2486 曹操 30 级带红点；r2467 廉颇 1 级显示“30级解锁/25级解锁”）。文本：`Hero_Weapon_Lock_Tip`“英雄{0}级时解锁装备系统”；`Menu_EquipageIronShop_TipsContent`“当英雄达到30级时，即可装配一件装备”。
- **实机路径**：主城「英雄」→ 曹操（30 级）→ 点装备槽 ≈(1660,500) → `Open stack UI Menu_Equipage`（英雄上下文：右下「详情」+「装配」；铁匠铺「装备列表」进入仅「详情」）→ 选中百里剑 → 点「装配」→ 3620。
- **实抓 3620**：18:04:01 `CSHeader type=3620 seq=170 body=4 10020812` = `{1:heroId=18, 2:uniqueId=2}`；旧服务端 generic-empty 无效果。协议 `EquipArms_C2S {1:heroId,2:uniqueId(int64),3:teamType,4:heroIndex}` → `EquipArms_S2C` 无字段（空 ack 3621）。
- **客户端链路（R159 Frida 内存导出 1GB Lua 堆 + mem_lua 反汇编）**：`Menu_Equipage`: `m_BtnEquip → OnClickBtnEquipOp → weapon.Net:RequsetEquipArmsA2S`；`Menu_HeroListN`: `m_BtnEquipAdd → OnBtnWeaponAddClick → ShowStackUI('Menu_Equipage', {heroId,...})`；`WeaponDataCtrl.GetHeroEquipWeapon(heroId)` 读 `lastEquipArmId` → `GetEquipDataByUId`；`GetUserAllWeaponsData` 按 `heroArmsInfo.arms[].equippedHeroId`。
- **服务端实现**：新增 `server/equip_arms.py`（`equip`/`unequip`；自建⚠️：等级≥30、每英雄同时一件、旧装备自动卸下、改绑自动换归属、失败 errorCode=1 不改档）；`game_logic` `t==3620` → 成功 `[3621 空 ack, RootAttrNtf(552)]`；`player_data._hero_entry` 按 `equippedHeroId` 写 proto_Hero **48/68/74**（equippedWeaponUniqueId/armsUniqueId/lastEquipArmId）。
- **实机（图 720–725）**：18:07:47 `3620 seq=25 body=10020812` → `EquipArms ok hero=18 uid=2 confId=200050 teamType=0 heroIndex=0 prevArm=0 prevHero=0` → 3621+552 → 装备列表**百里剑卡片左下显示曹操头像**（r2502）→ 英雄页**装备槽显示百里剑+“寻常”**、红点消失（r2503）→ 重启服务端重连（18:08:30 Login_C2S）后仍显示（r2504）。存档 `hero_arms=[(1,200052,0),(2,200050,18),(3,200051,0)]`、`heroes[18].last_equip_arm_id=2`。
- **单测**：`Round159EquipArmsTests` 2 项 → **196 OK**（194→196）：基本穿戴+552；换装/改绑/拒绝（HERO_NOT_FOUND/ARM_NOT_FOUND/HERO_LEVEL_LOCKED）。
- **客户端点击 quirk（如实）**：可见按钮区 (1320–1860,740–800)，有效命中在下沿 **(1700,785)**；点 (1700,770)/(1650,765)/(1750,770)/(1500,770) 无反应；点 (1360,770) 误开 `Menu_EquipageRefine`（精炼）→ 疑隐藏按钮命中区重叠，未继续定位。
- **边界 ⚠️**：卸下装备 UI 未实抓（`unequip` 仅服务端辅助）；teamType/heroIndex（预设队伍）未验证；换装/改绑/拒绝仅单测；装备 3D 模型缺 `p_ao_nc_weapon_bllxj` 等（占位铁砧）、详情视频 `heroarm_200050.mp4` 缺；3618/3659/3655/3607/3649–3654、精炼/符文石/雕纹/神兵/坐骑/皮肤/将印/觉醒、礼盒/等级、限时池未实现。
- **干净态/测试**：测试注入 `hero_arms` 1–3；收尾恢复 `_save_before_r159_equip.json` 并核对：15 英雄/22 道具/7003=150/coins15=1000013746/hero_arms=[]/无 last_equip_arm_id/无 talents/无 talent_cores/无 weaponRecruit；重连后回主城（r2506）；服务端运行中。**196 OK**。
- **证据/文档**：`analysis/r159_equip_arms_evidence.md`、`r159_equip_arms_live_log.txt`（9 行）、`r159_equip_arms_live_logcat.txt`（2 行）、`r159_dump_mem.py`、`r159mem/arena.bin`（仅本地）、图 720–725；清单 D16/本 §CS Round 159、README §130、update-record §155。
- **下一批**：D16 续（卸下实抓、3618/3659/3655/3607、3D 模型/视频资源、礼盒/等级、精炼/符文石/雕纹）→ D15 第二装配槽判定源/839/觉醒 → D13 入口 → D17 实机入口 → D10 复刻选池线索。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 130. Round 159" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 155. Round 159" not in s:
        s = s.rstrip("\n") + "\n" + PLAN_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("plan updated")
    p = "docs/official-parity-checklist.md"
    L = open(p, encoding="utf-8").read().split("\n")
    assert L[4].startswith("> 更新记录与客户端 UI 实测。")
    L[4] = HEADER
    j = next(k for k, l in enumerate(L) if l.startswith("| D16 |"))
    cells = L[j].split(" | ")
    assert len(cells) >= 5, (len(cells), L[j][:80])
    if cells[2].rstrip().endswith("）"):
        cells[2] = cells[2].rstrip()[:-1] + "；**R159 穿戴实机闭环**：英雄页装备槽→装备列表「装配」→3620 EquipArms 实机成功+552+重登保持（196 测试））"
    else:
        cells[2] = cells[2].rstrip() + "；**R159 穿戴实机闭环**：英雄页装备槽→装备列表「装配」→3620 EquipArms 实机成功+552+重登保持（196 测试）"
    cells[3] = cells[3].rstrip() + "；**Round 159（D16 穿戴实机闭环）**：更正 R150“英雄页无装备槽”误判——英雄页「尚无天赋」横幅右侧两格=装备槽（剑+，30 级解锁）/坐骑槽（马+，25 级解锁）；曹操(18,30级) 点装备槽→`Menu_Equipage`（英雄上下文，右下「详情」+「装配」）→「装配」实抓 **3620 body `10020812`={1:heroId=18,2:uniqueId=2 百里剑}**；服务端新增 `server/equip_arms.py`+`game_logic` 3620 分支（成功 `3621`+552；自建：等级≥30/每英雄一件/改绑自动卸旧）+`_hero_entry` 补 proto_Hero 48/68/74；18:07:47 `EquipArms ok hero=18 uid=2 confId=200050` → 百里剑卡片显示曹操头像（r2502）→ 英雄页装备槽显示百里剑（r2503）→ 重启重连仍显示（r2504）；单测 `Round159EquipArmsTests` 2 项（194→196 OK）。未完成：卸下 UI 未实抓、3618/3659/3655/3607 等未实现、3D 模型/视频资源缺口；详见 §CS Round 159"
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 159（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
