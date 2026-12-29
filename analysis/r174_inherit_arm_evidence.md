# Round 174（2026-12-29）：D16 装备拓印 InheritArm 实机（3655 → 3656 + 552）——同品质养成 100% 迁移、目标已培养自动重置、目标继续精炼、重置返还源+目标碎片（218→220 测试）

## 0. 结论

- **装备拓印实机 ✅**：装备详情左下「拓印」→ `PopupBox_EquipageChange`（当前装备=源 / 目标装备=同品质目标 / 消耗材料 熔火石 1200·乌金陨铁 240）→ 确认弹窗 → **实抓 `3655 InheritArm_C2S`** → 服务端 `equip_arms.inherit_arm()` 校验并扣拓印材料、迁移全部养成进度、清空源、目标已培养则先自动重置返还 → **3656 空 ack + 552** → “拓印成功”界面。
- **协议实抓**：`InheritArm_C2S_Msg {1: srcId int64, 2: targetId int64, 3: itemCore ItemInfo}`；客户端实抓 **`body=4 08011006`** = `{1: srcId=1(百里剑), 2: targetId=6(丈八蛇矛辟岳)}`、`body=4 08011003` = `{1:1, 2:3(凌天凤冠)}`，**itemCore(3) 未传**；`InheritArm_S2C_Msg` 空（3656）。
- **官方配置/文案**：`HeroArmsConf` f7 = `inheritCost`（拓印消耗，客户端 `PopupBox_EquipageChange.OnClickShift` 按**目标装备** conf 读取）：q1→熔火石 300；q2→熔火石 600；q3/q4/q5→熔火石 1200+乌金陨铁 240（`server/arms_inherit.json` 由 `analysis/r174_build_inherit_config.py` 生成）。同品质：`HeroArmsConf` f2 相等（1 稀有/2 史诗/3 传说/4 专属传说/5 命定；HeroArmsMiscConf f64“只能使用同品质装备进行拓印。命定装备只能使用命定装备进行拓印，专属装备只能使用专属装备进行拓印”）。规则文本（HeroArmsMiscConf f62–f65）：源需已培养（`EquipShift_NotGrow`）；装备未穿戴或穿戴英雄在城且非驻防才可拓印；养成进度（精炼/雕纹/符文石）100% 迁至目标；目标已培养则拓印前自动重置并使重置进入冷却；拓印冷却 12h、每赛季前 2 次无冷却（f5=43200、f66/f67=2；实机弹窗显示“本次拓印无冷却时间”）。
- **实机（21:37–21:49，图 836–852）**：
  1. **修复前对照**：21:39:27 `3655 seq=39 body=4 08011006` → 服务端 generic-empty 3656 → 客户端仍打开“拓印成功”（r2770）但存档无变化（源仍精炼、目标无进度、材料未扣）。
  2. **真实拓印（源百里剑→目标丈八蛇矛辟岳）**：注入材料后弹窗消耗 1200/240 由红变绿（r2774，HUD 1300/300；预览：当前百里剑“寻常”→目标丈八蛇矛“寻常一”）→ 21:42:30 **`3655 seq=37 body=4 08011006`** → **`InheritArm ok src=1(百里剑) target=6(丈八蛇矛辟岳) cost={25034: 1200, 25035: 240} copied=['refiningInfo'] autoReset={} itemCore=None`** → `3656(21B) note=inherit-arms s1-t6` + 552。存档：arm1 `refiningInfo` 清空；arm6 `refiningInfo={curNodeId:101, unlockedNodeId:[101], usingCoreInfo:[{nodeId:101, coreItemInfo:[{itemId:211050, num:1}]}], isFullRefining:false}`；`25034` 1300→100、`25035` 300→60；碎片不变（10×6）。重开详情：源百里剑“精炼 寻常”（r2778）、目标丈八蛇矛辟岳“精炼 寻常一”（r2782，另用详情右箭头切换核对）。“拓印成功”r2776 底部阶段文案显示“寻常”（客户端成功面板缓存滞后；重开目标详情为“寻常一”，第二次拓印成功面板 r2794 正确显示“寻常一”）。
  3. **目标继续用自己的碎片精炼**：目标详情→精炼→弹窗“寻常二 英雄全属性增加2 / 消耗传说、专属或命定装备碎片 0/1”（r2784）→ 选丈八蛇矛碎片 211056×1（1/1，r2785）→ 21:45:00 **`3674 seq=68 body=10 08061206100108f0f00c`**（armsId=6, 211056×1）→ **`Refining ok armsId=6(丈八蛇矛辟岳) confId=200056 node=102(寻常二) costType=2 costNum=1 consume={211056:1} left={211056:9} curNode=102`** → 3675+552 → 成功界面“寻常二 +2”（r2786）；存档 `usingCoreInfo=[{nodeId:101,[{211050:1}]},{nodeId:102,[{211056:1}]}]`、unlocked [101,102]。
  4. **目标重置返还（继承碎片+自耗碎片）**：按 R161 已知前置给目标 arm6 注入 `attrGroup`（雕纹未实现，仅 `PopupBox_EquipageResetRight.OnClickSure` 需要）→ 重置页培养消耗自动列出 **丈八蛇矛辟岳×1 + 百里剑×1**（r2787，HUD 熔火石 100 / 乌金陨铁 60）→ 确认弹窗（r2788）→ 21:46:24 **`3659 seq=28 body=2 0806`** → **`ResetArms ok armsId=6 confId=200056 itemRet={} itemRetRefining={211050: 1, 211056: 1}`** → `3660(39B)+552`（hex `001308cc1c101c28e1b1b590ac3430b1b2b590ac3412100a0608eaf00c10010a0608f0f00c1001`）；存档 arm6 仅基础字段；碎片 211050 →11（注入态源碎片原先未扣 +1）、211056 9→10；材料保持 100/60（重置不返还拓印费）。重置成功界面 r2789（底部“寻常二”）；`ResetSucc.lua:161 config nil` 仍为 R161 遗留 ⚠️。
  5. **目标已培养→自动重置**：注入 arm3（凌天凤冠 200052）已精炼寻常一（211052×1），材料 1300/300 → 21:48:42 **`3655 seq=37 body=4 08011003`**（src=1 百里剑→target=3 凌天凤冠）→ **`InheritArm ok src=1(百里剑) target=3(凌天凤冠) cost={25034: 1200, 25035: 240} copied=['refiningInfo'] autoReset={'itemRet': {}, 'itemRetRefining': {211052: 1}, 'cleared': ['refiningInfo']} itemCore=None`** → `3656 note=inherit-arms s1-t3` + 552；存档 arm1 清空、arm3 得源进度（cur 101、usingCoreInfo 211050×1）、`211052` 10→11（目标原培养返还）、材料 1300→100/300→60；成功界面 r2794“拓印成功 凌天凤冠 寻常一”。
  6. **源未培养客户端校验**：以未培养的太阿剑为源打开拓印弹窗 → 提示“该装备没有进行任何培养，无法进行拓印”、拓印按钮置灰（r2790，未发请求）——与 `EquipShift_NotGrow` 一致。
- **单测**：**218→220 OK**（新增 `Round174InheritArmTests` 2 项：① 实抓 body `08011006` 原样 → 3656+552、源清空/目标获得 refiningInfo/材料扣 1200+240/552 `refiningInfo(7)` 解码/落盘、目标用 211056 继续精炼 102、3659 重置返还 {211050:1,211056:1}；② 目标已培养自动重置返还 211056、品质不匹配（q4→q1/q3/q5）、源未培养、同 arm、未知装备、材料不足 1199 均拒绝且不改档）。

## 1. 服务端改动

| 文件 | 改动 |
| --- | --- |
| `server/arms_inherit.json` | 新增（`analysis/r174_build_inherit_config.py` 由 `HeroArmsConf.pbin` 生成）：61 把武器 `{confId,name,quality(f2),refineGroup(f22),inheritCost(f7)}`；消耗三档：q1→25034×300、q2→25034×600、q3–q5→25034×1200+25035×240。 |
| `server/equip_arms.py` | 新增 `load_inherit_config()`、`_arm_growth_keys()`、`inherit_arm(p, fields)`：校验 `ARM_NOT_FOUND/TARGET_NOT_FOUND/SAME_ARM/NO_INHERIT_CONFIG/QUALITY_MISMATCH/SRC_NOT_CULTIVATED/SRC_HERO_BUSY/ITEM_NOT_ENOUGH`；先校验材料后执行；目标已培养先 `reset_arm()` 自动重置并返还；扣目标 conf `inheritCost`；源 `refiningInfo/curveInfo/attrGroup/stoneInfo` 深拷贝到目标并清空源；容忍 `itemCore(3)`。 |
| `server/game_logic.py` | 新增 `if t == 3655:`：`equip_arms.inherit_arm()` → 失败仅 3656 errorCode=1（不改档）；成功 `store.save` → 日志 `InheritArm ok src=…(名称) target=…(名称) cost=… copied=… autoReset=… itemCore=…` → `[3656 空, 552 RootAttrNtf]`。 |
| `server/tests/test_protocol.py` | 新增 `Round174InheritArmTests` 2 项。 |

## 2. 实机细节与客户端行为（如实）

- **确认弹窗与材料**：材料不足（HUD 0/0）时点「拓印」客户端仍弹出确认框（r2768 文案“装备拓印后会将选中装备所有养成进度100%拓印至目标装备上。若目标装备已进行过培养，将在拓印前自动进行重置并使重置功能进入冷却。已进行的雕纹将等比的转化为目标装备的属性类型。本次拓印无冷却时间。（每赛季前2次拓印无冷却时间）”）并**仍发送 3655** → 服务端必须校验材料（不足返回 ITEM_NOT_ENOUGH）。材料足够时消耗文字由红变绿（r2774）。
- **客户端缓存**：首次拓印后“拓印成功”面板阶段文案显示目标“寻常”（r2776），重开目标详情为“寻常一”（r2782）；第二次拓印成功面板显示“寻常一”（r2794）。源清空后重开详情为“寻常”（r2778）。
- **重置联动**：目标重置页的“培养消耗”完全来自 552 `usingCoreInfo`，继承的 211050 与后续自耗的 211056 均正确列出并返还（r2787、日志 `itemRetRefining={211050:1,211056:1}`）。
- **既有遗留 ⚠️**：`PopupBox_EquipageResetRight.OnClickSure` 需 arm 带 `attrGroup`（无雕纹时 nil，R161 已记；本轮重置前注入 `attrGroup=[{1,1},{2,2}]` 测试前置）；`PopupBox_EquipageResetSucc.lua:161 config nil` 仍存在（重置成功界面可见、返还明细项不显示）。

## 3. 边界 ⚠️（不得夸大）

1. **测试前置注入**：6 件装备（200050/051/052/053/055/056）与 6 类碎片各 10；源/目标既有精炼进度与 `25034/25035` 材料（1300/300）为注入（R173 精炼、R170/R172 碎片分解均已实机可达，但本轮未同会话串联）；重置确认前按 R161 注入 `attrGroup`（雕纹未实现）。
2. **拓印冷却/赛季次数未实现**：HeroArmsMiscConf f5=43200s、f66/f67=2；客户端 `seasonInheritCount` 默认 0 → 实机走“本次拓印无冷却时间”分支。服务端未持久化 `seasonInheritCount`/冷却时间戳，自建为不校验冷却 ⚠️；连续多次拓印、冷却中拒绝（`EquipShift_NotShiftByCd`）未实机。
3. **雕纹/符文石迁移未实机**：仅 `refiningInfo` 实机迁移；`curveInfo/attrGroup/stoneInfo` 为原样深拷贝（文本所述雕纹“等比转化”为目标装备属性类型、符文石“卸下并镶嵌到目标”未实现）⚠️；实机未含雕纹/符文石数据。
4. **目标自动重置**：实机验证了“返还目标原精炼碎片 + 迁移源进度”；重置冷却进入（文本“使重置功能进入冷却”）与重置免费次数/冷却未实现；`itemRet`（雕纹材料）路径仅单测/代码。
5. **源装备穿戴限制**：文本要求“未穿戴，或穿戴英雄在城镇且非驻防战斗”；本服无驻防/战斗状态模型，自建为“`equippedHeroId==0` 或穿戴英雄存在且不在 pending 打野行军中”⚠️；本轮实机源均未穿戴（未测已穿戴/行军中拒绝）。
6. **消耗档位**：实机仅 q4 武器（目标 200056/200052）1200+240；q1（300）/q2（600）与命定/专属同品质边界（q5→q5、q3→q3）仅配置/单测（品质不匹配已单测，q5→q5 成功未实机）。
7. **未完成**：3607 ForgeArms、3649–3654 Curve（雕纹）、符文石 ArmsStone*（3678–3687）、装备图鉴/说明、teamType 等；“itemCore(3)”客户端实抓未传，若未来版本携带则仅记录不额外扣费。
8. 收尾恢复 `_save_before_r173.json` 干净存档（15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal 同前/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035），默认重启主城 r2795。

## 4. 证据与文档

- 实机日志：`analysis\r174_inherit_arm_live_log.txt`（19 行：21:39 修复前 3655/generic-empty 3656；21:42 真实 3655/InheritArm/3656；21:45 目标 3674/Refining；21:46 3659/ResetArms/3660；21:48 自动重置 3655/InheritArm/3656；各次 Login_C2S）。
- 截图（`docs/screenshots/`）：836–837 拓印弹窗（材料红 0/0）/确认弹窗；838 修复前 generic-empty 本地“拓印成功”对照；839 材料充足弹窗（绿 1200/240，预览）；840 真实拓印成功；841 源百里剑“寻常”；842 目标丈八蛇矛“寻常一”；843–845 目标继续精炼 寻常二 +2；846 目标重置页（丈八蛇矛×1+百里剑×1）；847–848 重置确认/重置成功；849 源太阿剑未培养警告；850 已培养目标凌天凤冠预览；851 自动重置+拓印成功（凌天凤冠 寻常一）；852 干净主城。
- 生成脚本：`analysis/r174_build_inherit_config.py`、`analysis/r174_update_docs.py`。
- 文档：清单 D16 行/§CS Round 174、README §145、update-record §170、HEADER（保持 D10 R169 口径与 D16 重置口径原文）。
- 单测：`Round174InheritArmTests` 2 项 → 全量 **220 OK**。

## 5. 下一批

- D16 续：**3607 ForgeArms**（锻造/装备相关协议，入口明确且一轮可闭环时）或 3649–3654 雕纹 Curve / 符文石（入口在装备详情）→ **D15** 判定源（如需运行时打点）→ **D10** 剩余（连续招募常态入口待用户决策；10 连无入口）。
