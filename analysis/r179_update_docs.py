# -*- coding: utf-8 -*-
"""Round 179 文档更新：D16 符文石/Cameo 起步——UI/选择弹窗 + 3678 MountStone 镶嵌/替换/卸下 + 12h 冷却实机（231 测试）。"""
from __future__ import annotations

HEADER = (
    "> 更新记录与客户端 UI 实测。最后核对：**Round 179（2026-12-29）**：**D16 符文石/Cameo 起步【镶嵌/替换/卸下/12h 冷却实机 ✅；其余协议 ⚠️ 未闭环】——① 装备详情「符文石」3 槽 → `Menu_EquipageCameoMess`（左方/上六角/右圆；`ArmsStoneSlotConfData` typeList 方[0,3]/六角[1,3]/圆[2,3]）→ 槽 → `PopupBox_EqiupageCameoChange`（按槽类型过滤 `userAttr.stoneInfo.stones`，r2884 列出 3 枚方石 辉石·旭等 + 词条 英雄谋略 0.25）；② `3678 MountStone_C2S{1:armsId,2:slotIdx,3:stoneId,4:opType}` → 3679（空）+552：实抓 `1803100108012000`（opType=0 镶嵌）→ `MountStone ok armsId=1 slot=1 stoneId=3 opType=0` → r2887 左槽显示辉石·旭/基础属性 英雄谋略 0.25/按钮「替换」；实抓 `1803100108012001`（opType=1 卸下）→ `removed=[3] mounts=[]` → r2891 槽清空；镶嵌/卸下前各有确认框（r2885 绑定提示、r2886 CameoHint 12h 冷却提示、r2890 卸下确认）；③ 12h 冷却：卸下写 `coolDownExpireSec=now+43200`（StoneMiscConfData{2}=43200），重开列表 r2894 辉石·旭显示「镶嵌冷却」灰态，冷却中再镶嵌服务端拒 `STONE_COOLDOWN`；④ 配置从 APK 解密（`analysis/r179_build_stone_config.py` → `server/arms_stone.json`：ArmsStoneConf 10/show 40/slots 3/compose 7/entries 9/props 284/decompose…）；r179mem 转储取 `PopupBox_EqiupageCameoChange`/`Menu_EquipageCameoMess`/`CameoUtil` 脚本；`server/equip_stone.py` 新增、`player_data.py` 发 `userAttr.stoneInfo(191)`+`arm.stoneInfo(8)`、`game_logic.py` +3678；`Round179StoneTests` +3 → 228→231 OK；仍 ⚠️：`ComposeStone 3680/3681`、`DecomposeStone 3682/3683`、`SetAutoDecomposeStone 3684/3685`、`ChangeStoneLockState 3686/3687`、符文石获取途径（清剿秘宝盗贼/活动）、词条→英雄属性/战力联动、拍卖绑定/评分未做；符石实例为注入；收尾恢复 `_save_before_r173.json` 干净档（15 英雄/22 道具/hero_arms=[]/stones=[]），因客户端自动重启进入引导巡游未截到本轮干净主城终图 ⚠️**——"
    "协议：`MountStone_C2S{1:armsId,2:slotIdx,3:stoneId,4:opType}→MountStone_S2C{}`；`ComposeStone_C2S{2:comItems[{1:stoneId1,2:stoneId2}]}→S2C{3:resItems[{1:newStoneId,2:desc}]}`；`DecomposeStone_C2S{1:stoneId}→S2C{1:num}`；`SetAutoDecomposeStone_C2S{1:autoDecompose}→S2C{}`；`ChangeStoneLockState_C2S{1:stoneId,2:state}→S2C{}`；`userAttr.stoneInfo(191)=proto_StoneInfo{1:stones[proto_Stone{id,armsId,tid,properties[{propId,propVal}],coolDownExpireSec,rank,locked,productGrade,showId,weared,productScore,coolDown}],2:autoDecompose,4001:cleared}`；`proto_HeroArms.stoneInfo(8)=proto_MountStoneInfo{1:mountStones[{slotIdx,stoneId}],4001:cleared}`。"
    "服务端：`server/equip_stone.py`（`mount_stone`：卸下 opType=1 写冷却；镶嵌 opType=0 校验 arm/槽类型/锁定/已镶/冷却、同槽旧石自动卸下后替换）；`player_data.py` +`_stone_info` 发 191、arm field8；`game_logic.py` +3678 分支（失败 3679 errorCode=1）；`server/arms_stone.json`。"
    "实机（23:22–23:37，r2881–r2894，图 887–897；测试档 `_save_r179_stone_test.json` 注入 4 石）：r2881 详情符文石槽 → r2882 CameoMess 3 槽；r2883 空弹窗“暂无符文石…”；r2884 列出 3 枚方石（辉石·旭/英雄谋略 0.25）；r2885 绑定确认；r2886 12h 冷却提示；23:33:08 `3678 seq=29 body=8 1803100108012000` → `MountStone ok armsId=1 slot=1 stoneId=3 opType=0` → 3679+552 → r2887 镶嵌生效；r2888/r2889 换石弹窗；r2890 卸下确认；23:34:10 `3678 seq=44 body=8 1803100108012001` → `MountStone ok … opType=1 removed=[3] mounts=[]` → r2891 清空；冷却后 23:36:09 卸下 `3678 seq=35 … 2001` → stone3 coolDownExpireSec=1798601769 → r2894「镶嵌冷却」。"
    "边界 ⚠️：官方服务端 3678 处理未抓到（自建：opType 0/1、同槽替换旧石卸下、冷却 43200s、错误码 ARM_NOT_FOUND/STONE_NOT_FOUND/NO_MOUNT/STONE_LOCKED/STONE_MOUNTED/STONE_TYPE_MISMATCH/SLOT_INVALID/BAD_STONE/STONE_COOLDOWN）；未实现 3680–3687 及获取途径（注入）；词条→属性/战力未验证；槽位里程碑解锁未验证；`Menu_Package_Cameo`/`Menu_EquipageCameoSynthesis` 未实机；收尾干净档已在文件核对，但客户端自动重启进入引导巡游未截到最终主城图 ⚠️。"
    "既有口径：D10 R169 连续招募=“诊断展示精锐池下连续招募实机 ✅ / 默认展示入口不可达、自动停止实机与官方预扣规则 ⚠️（不称闭环）”；D16=“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”。"
    "**下一批：D16 符文石收尾（3680–3687 合成/分解/自动分解/锁定 + 获取途径 + 词条联动）→ 雕纹 3651/3652（`PopupBox_EquipageCarveReplace`）→ D15 判定源 → H7 其余榜 → D10 剩余。**"
)

README_SEC = """
## 150. Round 179（2026-12-29）：D16 符文石/Cameo 起步【镶嵌/替换/卸下/12h 冷却实机 ✅；其余协议 ⚠️】——符文石 3 槽/选择弹窗 + 3678 MountStone（228→231 项测试）

- **目标**：D16 剩余大项「符文石（Cameo）」：装备详情符文石 3 槽、选石、镶嵌/替换/卸下、冷却；协议 3678–3687。**结果：符文石 UI/列表 + 3678 MountStone 镶嵌/替换/卸下 + 12h 冷却全链路实机 ✅；3680–3687（合成/分解/自动分解/锁定）与获取途径、词条联动未做 ⚠️；231 测试通过**。
- **配置（APK 解密 → `analysis/decrypted_pbin` → `server/arms_stone.json`）**：`analysis/r179_build_stone_config.py` 从 `chongfan1218.apk` 解密生成：`ArmsStoneConfData`（10 行：`{1:tid 112001…112031, 2:type 0方/1六角/2圆/3特殊, 3:rank 0蓝/1紫/2橙/3多彩}`——实机 r2884 证实 f2=type/f3=rank）、`ArmsStoneSlotConfData`（slot1 方+特殊[0,3] / slot2 六角+特殊[1,3] / slot3 圆+特殊[2,3]）、`ArmsStoneShowConfData`（40：showId→名称/图标，如 5=辉石·旭）、`StonePropConfData`（284 词条）、`StoneScoreRankConfData`（6 档）、`StoneDecomposeConfData`（rank→1000/2000/5000/10000）、`StoneMiscConfData`（f2=43200=12h）、`ArmsStoneComposeConfData`（7）/`ArmsStoneEntriesComposeConfData`（9）/`ArmsStoneAttributeConfData`（3）等。
- **协议**：`MountStone_C2S{1:armsId,2:slotIdx,3:stoneId,4:opType}→MountStone_S2C{}`（实抓 `1803100108012000` 镶嵌 opType=0、`1803100108012001` 卸下 opType=1）；`ComposeStone_C2S{2:comItems[{1:stoneId1,2:stoneId2}]}→S2C{3:resItems[{1:newStoneId,2:desc}]}`；`DecomposeStone_C2S{1:stoneId}→S2C{1:num}`；`SetAutoDecomposeStone_C2S{1:autoDecompose}→S2C{}`；`ChangeStoneLockState_C2S{1:stoneId,2:state}→S2C{}`；`userAttr.stoneInfo(191)=proto_StoneInfo{1:stones[proto_Stone{1:id,2:armsId,3:tid,4:properties[{1:propId,2:propVal}],5:coolDownExpireSec,6:rank,7:locked,8:productGrade,9:showId,11:weared,12:productScore,13:coolDown}],2:autoDecompose,4001:cleared}`；`proto_HeroArms.stoneInfo(8)=proto_MountStoneInfo{1:mountStones[{1:slotIdx,2:stoneId}],4001:cleared}`。
- **服务端改动**：新增 `server/equip_stone.py`（配置读取 `load_stone_config`/`slot_types`/`cooldown_seconds`、`add_stone` 测试辅助、`mount_stone`：卸下 opType=1 按 slotIdx/stoneId 移除并写 `coolDownExpireSec=now+43200`；镶嵌 opType=0 校验 arm/槽有效/石存在/未锁/未镶他处/非冷却/槽类型允许，同槽旧石自动卸下后替换；错误码 ARM_NOT_FOUND/STONE_NOT_FOUND/NO_MOUNT/STONE_LOCKED/STONE_MOUNTED/STONE_TYPE_MISMATCH/SLOT_INVALID/BAD_STONE/STONE_COOLDOWN）；`server/player_data.py`：Player +`stones/stones_next_uid/stone_auto_decompose`，新增 `_stone_info(p)` 在 `build_user_attr` 发 `stoneInfo(191)`（cleared=true 全量快照），`_hero_arms_info` 在 arm 带 `stoneInfo` 时发 field8（cleared=true+mountStones）；`server/game_logic.py` +`t==3678` 分支（失败 `3679 errorCode=1` 不改档；成功 `[3679(空),552]` + `MountStone ok …` 日志）。
- **实机（23:22–23:37，图 887–897；测试档 `_save_r179_stone_test.json` 注入 4 石：方蓝/六角蓝/方紫(辉石·旭)/方锁）**：
  - 详情左侧「符文石」槽(230,655) → `Menu_EquipageCameoMess`（r2882：左方/上六角/右圆 3 槽、请镶嵌一颗符文石、镶嵌）；点左槽(280,585) → `PopupBox_EqiupageCameoChange`「方形符文石镶嵌」（r2883 未注入时“暂无符文石，清剿秘宝盗贼可获取符文石”）。
  - 下发 `stoneInfo(191)` 后重启：r2884 方形槽列出 3 枚方石（辉石·旭 selected，词条 英雄谋略 0.25；其余两枚方石）。
  - 「镶嵌」→ r2885 绑定确认（符文石镶嵌之后将进入绑定状态…）→ 确定 → r2886 `PopupBox_EquipageCameoHint`（辉石·旭 将被镶嵌在百里剑上…被替换或者卸下的符文石将进入12小时冷却时间…）→ 确定 → 23:33:08 **`3678 seq=29 body=8 1803100108012000`** → `MountStone ok armsId=1 slot=1 stoneId=3 opType=0 replaced=[] mounts=[{'slotIdx':1,'stoneId':3}]` → 3679(21B)+552 → r2887 左槽显示辉石·旭、右侧「基础属性 英雄谋略 0.25」、按钮「替换」；存档 arm1.stoneInfo.mountStones=[{1,3}]、stone3 armsId=1/weared=true。
  - 点已镶嵌槽 r2888 → 「替换」r2889 换石弹窗（左已镶嵌/右请选择/列表 2 枚其余方石/前往合成/卸下/替换）→ 「卸下」r2890 确认（符文石卸下后将进入12小时冷却时间…）→ 确定 → 23:34:10 **`3678 seq=44 body=8 1803100108012001`** → `MountStone ok … opType=1 removed=[3] mounts=[]` → 3679+552 → r2891 3 空槽/「镶嵌」。
  - 冷却：重挂(`3678 seq=26 …2000`)→卸下(`3678 seq=35 …2001`)→ 存档 stone3 `coolDownExpireSec=1798601769`(≈now+43200)；重开方形槽弹窗 r2894：辉石·旭显示「镶嵌冷却」灰态（冷却中再镶嵌服务端拒 `STONE_COOLDOWN`，单测）。
  - 收尾：恢复 `_save_before_r173.json`（期间误触招募/引导使存档短暂变成 52 英雄/197 抽，已重新恢复）→ 默认重启 → 文件核对干净档：15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/stones=[]/无 211xxx、25031/25032/25034/25035、25036。⚠️ 客户端随后自动重启进入新手引导巡游（HeroTrial/MilitaryExercise/ProfessionMain…自动翻页），**本轮未截到干净主城终图**（干净存档已按文件核对）。收尾阶段为排查曾使用 `analysis/r179_dump_mem.py` 转储 `r179mem`（1GB 本地不入库）。
- **单测**（`Round179StoneTests` +3，**228→231 OK**）：配置/slot 类型/conf 映射/show/props/decompose；stoneInfo(191) 字段（id/tid/rank/showId/properties double/locked、未镶嵌不发 armsId/weared、arm 无 field8、干净档仅 cleared）；3678 镶嵌/替换/类型不符/已镶他处/锁定/六角→slot2/卸下/12h 冷却 & STONE_COOLDOWN/错误码/552 与落盘。
- **边界 ⚠️**：① 未实现 `ComposeStone 3680/3681`、`DecomposeStone 3682/3683`、`SetAutoDecomposeStone 3684/3685`、`ChangeStoneLockState 3686/3687`（字段已确认；客户端 `Req_ComposeStone_A2S`/`Req_DecomposeStone_A2S`/`Req_SetAutoDecomposeStone_A2S`/`Req_ChangeStoneLockState_A2S` 已见，`Menu_EquipageCameoSynthesis`/`Menu_Package_Cameo` 未实机）；② 符文石获取途径（清剿秘宝盗贼/活动/合成/分解产出）未做 → 符石为注入；③ 词条数值→英雄/部队属性/战力/评分/拍卖绑定未验证；④ 官方服务端 3678 处理未抓到：opType 0/1、同槽旧石自动卸下、冷却 43200s、错误码均为自建 ⚠️；⑤ 槽位里程碑解锁 `unLockSlotNum` 未验证（本档 3 槽均可点）；⑥ 收尾未截到干净主城终图 ⚠️。
- **证据/文档**：`analysis/r179_stone_evidence.md`、`r179_stone_live_log.txt`、`r179_build_stone_config.py`、`r179_dump_mem.py`、图 887–897；清单 D16/§CS Round 179、README §150、update-record §175。
- **下一批**：D16 符文石收尾（3680–3687 + 获取途径 + 词条联动）→ 雕纹 3651/3652 → D15 判定源 → H7 其余榜 → D10 剩余。
"""

PLAN_SEC = """
## 175. Round 179（2026-12-29）：D16 符文石/Cameo 起步【镶嵌/替换/卸下/12h 冷却实机 ✅；其余协议 ⚠️】——3 槽/选择弹窗 + 3678 MountStone（231 项测试）

- 配置：APK 提取解密 ArmsStone*/Stone* pbin（`analysis/r179_build_stone_config.py` → `server/arms_stone.json`：conf 10/show 40/slots 3/compose 7/entries 9/props 284/decompose/misc 43200…）；实机证实 ArmsStoneConf f2=type、f3=rank；slot typeList 方[0,3]/六角[1,3]/圆[2,3]。
- 协议：MountStone 3678 {1:armsId,2:slotIdx,3:stoneId,4:opType}→3679 空（实抓 `1803100108012000`/`1803100108012001`）；3680–3687 字段确认未实现；userAttr.stoneInfo(191) 与 arm.stoneInfo(8) 结构见清单。
- 服务端：`server/equip_stone.py`（mount_stone：镶嵌/替换/卸下/冷却/错误码）；`player_data.py` +stones 字段 +`_stone_info` 发 191 + arm field8；`game_logic.py` +3678 分支；`analysis/r179_dump_mem.py` 转储 r179mem 取 Cameo 脚本（1GB 本地）。
- 单测：`Round179StoneTests` +3（配置/stoneInfo 下发/3678 全流程与错误）→ **228→231 OK**。
- 实机（23:22–23:37，图 887–897，测试档 `_save_r179_stone_test.json` 注入 4 石）：详情的符文石槽 → r2882 `Menu_EquipageCameoMess` 3 槽；左槽 → r2883 空弹窗；注入+下发后 r2884 列出 3 方石（辉石·旭 英雄谋略 0.25）；镶嵌→r2885 绑定确认→r2886 12h 提示→23:33:08 `3678 seq=29 1803100108012000` → `MountStone ok slot=1 stoneId=3 opType=0` → r2887 左槽显示/基础属性/替换；替换 r2889→卸下 r2890→23:34:10 `3678 seq=44 1803100108012001` → `removed=[3] mounts=[]` → r2891 清空；冷却→23:36:09 卸下 `3678 seq=35 …2001` → stone3 coolDownExpireSec=1798601769 → r2894「镶嵌冷却」。
- 未闭环 ⚠️：3680–3687 合成/分解/自动分解/锁定未实现；获取途径未做（注入）；词条→属性/战力/评分/拍卖未验证；3678 服务端规则自建（opType/替换/冷却/错误码）；槽位里程碑未验证；收尾干净档文件核对通过但客户端自动重启进入引导巡游未截到主城终图。
- 干净存档 `_save_before_r173.json` 恢复，默认重启；证据 `analysis/r179_stone_evidence.md`、`r179_stone_live_log.txt`、图 887–897；文档 清单 D16/§CS Round 179、README §150、本 §175。
- 下一批：D16 符文石收尾（3680–3687 + 获取 + 词条联动）→ 雕纹 3651/3652 → D15 判定源 → H7 其余榜 → D10 剩余。
"""

CHECKLIST_SEC = """
## CS. Round 179（2026-12-29）：D16 符文石/Cameo 起步【镶嵌/替换/卸下/12h 冷却实机 ✅；其余协议 ⚠️】——3 槽/选择弹窗 + 3678 MountStone（231 项测试）

- **结论（镶嵌/替换/卸下/冷却实机 ✅；3680–3687 等 ⚠️ 未闭环）**：装备详情「符文石」3 槽 → `Menu_EquipageCameoMess` → 槽 → `PopupBox_EqiupageCameoChange`（按槽类型过滤 `userAttr.stoneInfo.stones`，r2884 列出注入的 3 枚方石 辉石·旭 等 + 词条 英雄谋略 0.25）→ `3678 MountStone_C2S{1:armsId,2:slotIdx,3:stoneId,4:opType}` → 3679（空）+552：实抓 `1803100108012000`（镶嵌 opType=0）→ `MountStone ok armsId=1 slot=1 stoneId=3 opType=0` → r2887 左槽显示辉石·旭/基础属性 英雄谋略 0.25/按钮「替换」；实抓 `1803100108012001`（卸下 opType=1）→ `removed=[3] mounts=[]` → r2891 槽清空；卸下写 `coolDownExpireSec=now+43200` → r2894 辉石·旭显示「镶嵌冷却」；镶嵌/卸下前确认框 r2885/r2886/r2890 实机。
- **配置**（APK 解密 `analysis/r179_build_stone_config.py` → `server/arms_stone.json`）：ArmsStoneConf 10（`{1:tid,2:type,3:rank}`；实机 r2884 证实 f2=type/f3=rank）、ArmsStoneShowConf 40（showId→名称/图标，5=辉石·旭）、ArmsStoneSlotConf 3（方[0,3]/六角[1,3]/圆[2,3]）、StonePropConf 284、StoneScoreRank 6、StoneDecompose（1000/2000/5000/10000）、StoneMisc（f2=43200=12h）、Compose 7/Entries 9/Attribute 3。
- **协议**：`MountStone_C2S{1:armsId,2:slotIdx,3:stoneId,4:opType}→S2C{}`；`ComposeStone_C2S{2:comItems[{1:stoneId1,2:stoneId2}]}→S2C{3:resItems[{1:newStoneId,2:desc}]}`；`DecomposeStone_C2S{1:stoneId}→S2C{1:num}`；`SetAutoDecomposeStone_C2S{1:autoDecompose}→S2C{}`；`ChangeStoneLockState_C2S{1:stoneId,2:state}→S2C{}`；`userAttr.stoneInfo(191)=proto_StoneInfo{1:stones[proto_Stone{1:id,2:armsId,3:tid,4:properties[{1:propId,2:propVal}],5:coolDownExpireSec,6:rank,7:locked,8:productGrade,9:showId,11:weared,12:productScore,13:coolDown}],2:autoDecompose,4001:cleared}`；`proto_HeroArms.stoneInfo(8)=proto_MountStoneInfo{1:mountStones[{1:slotIdx,2:stoneId}],4001:cleared}`。
- **服务端**：新增 `server/equip_stone.py`（`mount_stone` 镶嵌/替换/卸下/冷却/错误码；`add_stone` 测试辅助；`slot_types`/`cooldown_seconds`）；`server/player_data.py` Player +`stones/stones_next_uid/stone_auto_decompose`、`_stone_info(p)` 发 `stoneInfo(191)`（cleared 全量）、`_hero_arms_info` 发 arm field8（cleared+mountStones）；`server/game_logic.py` +`t==3678` 分支（失败 3679 errorCode=1 不改档；成功 `[3679(空),552]` + 日志）；`server/arms_stone.json`；`analysis/r179_dump_mem.py` 转储 `analysis/r179mem`（1GB 本地）取 Cameo 脚本。
- **实机（23:22–23:37，图 887–897；测试档 `_save_r179_stone_test.json` 注入 4 石）**：r2881 详情符文石槽 → r2882 CameoMess 3 槽（左方/上六角/右圆）→ 左槽 r2883「方形符文石镶嵌」空弹窗（暂无符文石…）；下发 stoneInfo 后 r2884 列出 3 方石（辉石·旭/英雄谋略 0.25）；镶嵌 → r2885 绑定提示 → r2886 `PopupBox_EquipageCameoHint`（12小时冷却提示）→ 23:33:08 `3678 seq=29 body=8 1803100108012000` → `MountStone ok slot=1 stoneId=3 opType=0` → 3679+552 → r2887；点槽 r2888 → 替换 r2889（左已镶嵌/右请选择/前往合成/卸下/替换）→ 卸下 r2890 确认 → 23:34:10 `3678 seq=44 body=8 1803100108012001` → `removed=[3] mounts=[]` → r2891 清空；冷却重挂/卸下（23:35:44 `3678 seq=26 …2000`、23:36:09 `3678 seq=35 …2001`）→ stone3 `coolDownExpireSec=1798601769` → r2894「镶嵌冷却」。
- **单测**（`Round179StoneTests` +3 → **228→231 OK**）：配置/slot/conf/show/props/decompose；stoneInfo(191)（字段、properties double、locked、未镶嵌无 armsId/weared、arm 无 field8、干净档仅 cleared）；3678 镶嵌/类型不符/已镶他处/锁定/替换/六角→slot2/卸下/12h 冷却 & STONE_COOLDOWN/ARM_NOT_FOUND/SLOT_INVALID/STONE_NOT_FOUND/BAD_STONE/NO_MOUNT/552 与落盘。
- **边界 ⚠️**：① 未实现 ComposeStone 3680/3681、DecomposeStone 3682/3683、SetAutoDecomposeStone 3684/3685、ChangeStoneLockState 3686/3687（`Req_*Stone_A2S` 与 `Menu_EquipageCameoSynthesis`/`Menu_Package_Cameo` 未实机）；② 符文石获取途径（清剿秘宝盗贼/活动/合成/分解产出）未做 → 注入；③ 词条数值→英雄/部队属性/战力/评分/拍卖绑定未验证；④ 官方 3678 处理未抓到：opType 0/1、同槽替换旧石自动卸下、冷却 43200s、错误码自建 ⚠️；⑤ 槽位里程碑解锁未验证；⑥ 收尾恢复 `_save_before_r173.json`（期间误触招募/引导致存档短暂污染 52 英雄/197 抽，已重新恢复）→ 默认重启 → 文件核对干净档 15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/stones=[]/无 211xxx、25031/25032/25034/25035、25036；客户端自动重启进入新手引导巡游（HeroTrial/MilitaryExercise/ProfessionMain…），**本轮未截到干净主城终图** ⚠️。
- **证据/文档**：`analysis/r179_stone_evidence.md`、`r179_stone_live_log.txt`、`r179_build_stone_config.py`、`r179_dump_mem.py`、图 887–897；清单 D16/本 §CS Round 179、README §150、update-record §175。
- **下一批**：D16 符文石收尾（3680–3687 + 获取途径 + 词条联动）→ 雕纹 3651/3652（`PopupBox_EquipageCarveReplace`）→ D15 判定源 → H7 其余榜 → D10 剩余。
"""


def main() -> None:
    p = "README.md"
    s = open(p, encoding="utf-8").read()
    if "## 150. Round 179" not in s:
        s = s.rstrip("\n") + "\n" + README_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("README updated")
    p = "docs/update-record-plan.md"
    s = open(p, encoding="utf-8").read()
    if "## 175. Round 179" not in s:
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
    add16 = (
        "；**R179 符文石/Cameo 起步实机 ✅（部分）**：符文石 3 槽 `Menu_EquipageCameoMess` + `PopupBox_EqiupageCameoChange` 选石（r2884 列出注入的 3 枚方石 辉石·旭等/词条 英雄谋略 0.25）+ 实抓 `3678 MountStone`（`1803100108012000` 镶嵌 opType=0 → r2887 左槽显示/基础属性/替换；`1803100108012001` 卸下 opType=1 → r2891 清空；确认框 r2885/r2886/r2890）+ 12h 冷却（`coolDownExpireSec=now+43200` → r2894「镶嵌冷却」）；`userAttr.stoneInfo(191)`+`arm.stoneInfo(8)` 实机下发；配置 APK 解密（ArmsStoneConf 10/Show 40/Slot 3/Prop 284 等）；仍 ⚠️：ComposeStone 3680/3681、DecomposeStone 3682/3683、SetAutoDecompose 3684/3685、ChangeStoneLockState 3686/3687、获取途径（清剿秘宝盗贼/活动）、词条→属性/战力/评分/拍卖未做（注入）；3678 服务端规则自建（opType/替换/冷却/错误码）；收尾干净档文件核对通过但客户端自动重启进入引导巡游未截到主城终图（231 测试）"
    )
    cells[2] = cells[2].rstrip() + add16
    cells[3] = cells[3].rstrip() + (
        "；**Round 179（D16 符文石/Cameo 起步·镶嵌/替换/卸下/12h 冷却实机 ✅）**：`MountStone_C2S{1:armsId,2:slotIdx,3:stoneId,4:opType}→MountStone_S2C{}`（实抓 `1803100108012000` 镶嵌 opType=0、`1803100108012001` 卸下 opType=1）；`ComposeStone_C2S{2:comItems[{1:stoneId1,2:stoneId2}]}→S2C{3:resItems[{1:newStoneId,2:desc}]}`；`DecomposeStone_C2S{1:stoneId}→S2C{1:num}`；`SetAutoDecomposeStone_C2S{1:autoDecompose}→S2C{}`；`ChangeStoneLockState_C2S{1:stoneId,2:state}→S2C{}`（后四者未实现）；`userAttr.stoneInfo(191)=proto_StoneInfo{1:stones[proto_Stone{1:id,2:armsId,3:tid,4:properties[{1:propId,2:propVal}],5:coolDownExpireSec,6:rank,7:locked,8:productGrade,9:showId,11:weared,12:productScore,13:coolDown}],2:autoDecompose,4001:cleared}`；`proto_HeroArms.stoneInfo(8)=proto_MountStoneInfo{1:mountStones[{1:slotIdx,2:stoneId}],4001:cleared}`；"
        "配置 `analysis/r179_build_stone_config.py`（APK 解密 `ArmsStoneConfData` 10：`{1:tid,2:type 0方/1六角/2圆/3特殊,3:rank}`（实机证实 f2=type/f3=rank）、`ArmsStoneSlotConfData` 3：方[0,3]/六角[1,3]/圆[2,3]、`ArmsStoneShowConfData` 40、`StonePropConfData` 284、`StoneDecomposeConfData`、`StoneMiscConfData{2:43200}`、Compose 7/Entries 9/Attribute 3）→ `server/arms_stone.json`；`analysis/r179_dump_mem.py` 转储 `r179mem` 取 `PopupBox_EqiupageCameoChange`/`Menu_EquipageCameoMess`/`CameoUtil`/`Pan_EquipageCameoType`/`Menu_Package_Cameo` 并反汇编（`ReqMountStoneA2S`、`Req_ComposeStone_A2S`、`Req_DecomposeStone_A2S`、`Req_SetAutoDecomposeStone_A2S`、`Req_ChangeStoneLockState_A2S`、`Unload_Stone_Tip`、`Menu_EquipageCameoSynthesis`）；"
        "`server/equip_stone.py` 新增（`mount_stone`：卸下 opType=1 写 `coolDownExpireSec=now+43200`；镶嵌 opType=0 校验 arm/槽类型/锁定/已镶/冷却、同槽旧石自动卸下后替换；错误码 ARM_NOT_FOUND/STONE_NOT_FOUND/NO_MOUNT/STONE_LOCKED/STONE_MOUNTED/STONE_TYPE_MISMATCH/SLOT_INVALID/BAD_STONE/STONE_COOLDOWN）；`player_data.py` Player +`stones/stones_next_uid/stone_auto_decompose`、+`_stone_info` 发 191、arm field8；`game_logic.py` +3678 分支（失败 3679 errorCode=1；成功 `[3679(空),552]`）；实机（23:22–23:37，图 887–897；测试档 `_save_r179_stone_test.json` 注入 4 石）：r2882 CameoMess 3 槽；r2883 空弹窗；r2884 列 3 方石（辉石·旭 英雄谋略 0.25）；r2885 绑定确认；r2886 12h 提示确认；23:33:08 `3678 seq=29 1803100108012000` → `MountStone ok armsId=1 slot=1 stoneId=3 opType=0` → 3679+552 → r2887 左槽辉石·旭/基础属性 英雄谋略 0.25/替换；r2889 换石弹窗；r2890 卸下确认；23:34:10 `3678 seq=44 1803100108012001` → `ok … opType=1 removed=[3] mounts=[]` → r2891 清空；冷却：23:36:09 `3678 seq=35 …2001` → stone3 `coolDownExpireSec=1798601769` → r2894「镶嵌冷却」；单测 `Round179StoneTests` +3 → 228→231 OK。"
        "未闭环 ⚠️：ComposeStone 3680/3681、DecomposeStone 3682/3683、SetAutoDecomposeStone 3684/3685、ChangeStoneLockState 3686/3687 未实现；符文石获取途径未做（注入）；词条→属性/战力/评分/拍卖绑定未验证；3678 服务端规则（opType 0/1、同槽替换旧石卸下、冷却 43200s、错误码）自建；槽位里程碑未验证；收尾恢复 `_save_before_r173.json` 干净档（15 英雄/22 道具/hero_arms=[]/stones=[]）但客户端自动重启进入引导巡游未截到主城终图；详见 §CS Round 179"
    )
    L[j] = " | ".join(cells)
    s = "\n".join(L)
    if "## CS. Round 179（2026-12-29）" not in s:
        s = s.rstrip("\n") + "\n" + CHECKLIST_SEC + "\n"
        open(p, "w", encoding="utf-8", newline="\n").write(s)
        print("checklist updated")


if __name__ == "__main__":
    main()
