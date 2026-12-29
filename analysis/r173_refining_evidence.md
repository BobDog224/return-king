# Round 173（2026-12-29）：D16 装备精炼 Refining 实机（3674 → 3675 + 552）——同名/同品阶装备碎片消耗、节点链推进、重置返还（214→217 测试）

## 0. 结论

- **装备精炼实机 ✅**：装备详情「精炼」→ `Menu_EquipageRefine` 节点图 → 点节点/「精炼」→ `PopupBox_EquipageRefineWeapon`（装备碎片背包/精炼消耗/一键放入）→ 选碎片 → **实抓 `3674 Refining_C2S`** → 服务端 `equip_arms.refining()` 校验并扣除装备碎片、推进节点链、写 `refiningInfo` → **3675 空 ack + 552**（`heroArmsInfo(190)` 下发 `refiningInfo(7)`）。
- **协议实抓（21:03:08、21:17:29…）**：`3674 body=10 08011206100108eaf00c` = `{1: armsId=1(百里剑 200050), 2: coreItem repeated ItemInfo [{1: itemId=211050(百里剑碎片), 2: num=1}]}`；多材料 `seq=52 body=18 08011206100108ecf00c1206100108edf00c` = `{1:1, 2:[{211052:1},{211053:1}]}`。修复前服务端 generic-empty 3675（`seq=66`）时客户端仍本地播放“精炼成功”但存档无扣减/无进度（r2714 对照）；实现后真实扣减并写档。
- **官方配置**：`ArmsRefiningConfig.pbin` 59 把武器、每把线性节点链（百里剑 200050 共 15 个：101 寻常一→102 寻常二→201 初锻→301 初锻一→302 初锻二→401 定型→501/502→601 砺锋→701/702→801 赋灵→901/902→1001 神兵）；节点 `costType`：1=同名（`EquipRefine_NeedSelfCoreItem`“消耗同名装备碎片”，材料=本武器对应碎片 HeroArmsConf f22 refineGroup），2=同品阶（`EquipRefine_NeedSameLevelCoreItem_Rank_0X`）；`costNum` 为所需碎片数；`prev` 为前置节点。**武器品质取 HeroArmsConf f2**（1 稀有/2 史诗/3 传说/4 专属传说/5 命定；`WeaponDataCtrl.GetRefineMaterialByQuality` 反汇编）：costType=2 可用碎片池按武器品质分档——q1→{1}、q2→{2}、q3→{3}、q4（专属传说，未解锁特性 `NFUE_HeroArmsQualityChange`）→{3,4}（百里剑 q4 实机弹窗列出 6 件 q4 武器碎片）、q5 命定（未解锁）→空（自建为未解锁 ⚠️）。
- **实机 4 个节点（百里剑，20:57–21:27，图 816–834）**：
  | # | 时间 | 实抓 3674 | 服务端 Refining ok | 存档增量 |
  | --- | --- | --- | --- | --- |
  | 1 | 21:17:29 | `seq=32 body=10 08011206100108eaf00c`（百里剑碎片 211050×1） | `node=101(寻常一) costType=2 costNum=1 consume={211050:1} left={211050:9} curNode=101` | cur 101；211050 10→9 |
  | 2 | 21:19:54 | `seq=61 body=10 08011206100108ebf00c`（太阿剑碎片 211051×1） | `node=102(寻常二) costType=2 costNum=1 consume={211051:1} left={211051:9} curNode=102` | cur 102；unlocked [101,102]；211051 10→9（**同品阶任意，非同名**） |
  | 3 | 21:22:22 | `seq=37 body=10 08011206100108eaf00c`（百里剑碎片×1） | `node=201(初锻) costType=1 costNum=1 consume={211050:1} left={211050:8} curNode=201` | cur 201；211050 9→8（**同名**） |
  | 4 | 21:23:21 | `seq=52 body=18 08011206100108ecf00c1206100108edf00c`（凌天凤冠 211052×1 + 六韬讲义 211053×1） | `node=301(初锻一) costType=2 costNum=2 consume={211052:1,211053:1} left={211052:9,211053:9} curNode=301` | cur 301；unlocked 4 节点；usingCoreInfo 末项两项碎片；211052/211053 10→9 |
  - 每次成功：`3675 (21 bytes)` + `552 (11460/11474/11491/11515 bytes)`；存档 `arm1.refiningInfo = {curNodeId, unlockedNodeId:[…], usingCoreInfo:[{nodeId,coreItemInfo:[{itemId,num}]}], isFullRefining:false}`；碎片合计 60→55。
  - 客户端表现：首次精炼后重开详情显示 **“寻常二”**（r2745）；图谱刷新后已完成节点点亮（寻常一紫、初锻橙）、下一节点 **初锻** 解锁（前置“寻常二”、需求“消耗同名装备碎片 9/1”，r2746）；初锻弹窗装备碎片背包**仅显示百里剑碎片**（同名筛选，r2747）；初锻成功界面显示专属效果文案（r2749）；初锻一需求“消耗传说、专属或命定装备碎片 57/2”（r2750），弹窗可混搭 凌天凤冠×1+六韬讲义×1（2/2，r2752），成功界面“初锻一”（r2753）。
- **重置联动实机 ✅（服务器返还；attrGroup 为测试前置 ⚠️）**：详情→重置图标→`PopupBox_EquipageResetRight` 培养消耗自动列出 **六韬讲义×1、凌天凤冠×1、太阿剑×1、百里剑×2**（r2754，来自 552 `usingCoreInfo`）；点「重置」→ 确认弹窗（r2756，“装备重置后，返还所有材料和装备碎片…”）→「确认重置」→ **实抓 `3659 seq=28 body=0801`** → `ResetArms ok armsId=1 confId=200050 itemRet={} itemRetRefining={211050:2,211051:1,211052:1,211053:1}` → `3660 (55 bytes)`+552；存档 arm1 仅剩基础字段、碎片恢复 10/10/10/10/10/10；重置成功界面 r2757（底部“初锻一”）；重置后装备列表百里剑「寻常」（r2758），重启重连（21:26:28）后仍「寻常」（r2759）。
- **单测**：**214→217 OK**（新增 `Round173RefiningTests` 3 项：实抓 body 原样→101 成功+552 `refiningInfo(7)` 解码+落盘；连续 101→102→201→301 规则/混搭/拒绝/落盘；错误路径 + 全 15 节点至神兵 `isFullRefining=True` + `REFINING_FULL` + 3659 返还 {211050:15,211051:10,211052:10,211053:10}）。同时修正 `reset_arm` 返还写入 `p.items` 的键为 str（原为 int，与 player_data/decompose 不一致，会导致同会话按 str 读取归还碎片为 0），R161 测试键同步。

## 1. 服务端改动

| 文件 | 改动 |
| --- | --- |
| `server/equip_arms.py` | 新增 `load_refining_config()`/`REFINING_SAME_LEVEL_POOL`/`_fragment_arm_quality()`/`refining(p, fields)`：解析 `{1: armsId, 2: repeated ItemInfo}`；校验 ARM_NOT_FOUND / NO_REFINING_CONFIG / REFINING_FULL / EMPTY_CORE_ITEM / BAD_CORE_ITEM / NOT_FRAGMENT / CORE_ITEM_NOT_SELF / CORE_ITEM_QUALITY / ITEM_NOT_ENOUGH / CORE_ITEM_COUNT_MISMATCH；costType=2 按武器品质池（f2）校验碎片所属武器品质；先全量校验后扣减；写 `refiningInfo[curNodeId/unlockedNodeId/usingCoreInfo/isFullRefining]`；成功返回 body 空（3675）。`reset_arm` 返还道具键改 `str(iid)`。 |
| `server/arms_refining.json` | 新增（`analysis/r173_build_refining_config.py` 由官方 `ArmsRefiningConfig.pbin`+`HeroArmsConf.pbin` 生成）：59 把武器 → `{confId,name,quality(f2),refineGroup(f22),nodes[{nodeId,kind,tier,index,name,desc,prev,attrId,costType,costNum,stage}]}`。 |
| `server/game_logic.py` | 新增 `if t == 3674:` 分支：`equip_arms.refining()` → 失败仅 3675 errorCode=1（不改档）；成功 `store.save` → 日志 `Refining ok armsId=…(名称) confId=… node=…(名称) costType=… costNum=… consume=… left=… curNode=… full=…` → `[3675 空, 552 RootAttrNtf]`。 |
| `server/tests/test_protocol.py` | 新增 `Round173RefiningTests` 3 项（+`copy`/`equip_arms` import）；R161 返还断言改用 str 键。 |

## 2. 实机细节与客户端行为（如实）

- **节点选择**：图谱有 10 个主图标（寻常一/初锻/初锻一/定型/定型一/砺锋/砺锋一/赋灵/赋灵一/神兵），其中锁定节点点击仅显示“完成前置精炼<X>后解锁该精炼节点”；`一/二` 小节点在解锁后由客户端自动选中下一节点。实测第 2 次精炼时客户端图谱仍选在“寻常一”图标（已精炼），成功界面也沿用“寻常一 +1”本地文案，但 3674 只带 `armsId+coreItem`（无节点 id）→ 服务端按 `refiningInfo.curNodeId` 推进到 **102 寻常二**（日志/存档为证）；重开详情显示“寻常二”、图谱刷新后初锻解锁、成功界面显示“初锻/初锻一”均正确。→ 客户端本地成功文案与选中节点有关（未选中正确下一节点时文案滞后）⚠️，不影响服务端进度。
- **同会话刷新**：552 的 `items`（碎片计数）即时刷新（HUD 60→59，r2722），但 `heroArmsInfo` 的 `refiningInfo` 在已打开的详情/图谱中不即时刷新（r2742 仍“寻常”；退出重开详情 r2745 → “寻常二”；图谱 r2746 → 初锻解锁；与 R161 记录的客户端缓存行为一致）。重启重连后需重开界面读取。
- **保留既有客户端问题 ⚠️**：`PopupBox_EquipageResetRight.OnClickSure` 在 arm 无 `attrGroup(6)` 时 `attempt to index a nil value (field 'attrGroup')`（`PopupBox_EquipageResetRight.lua.bytes:188`，R161 已记）；本轮真实精炼后的 arm 无雕纹/attrGroup，点「重置」同样触发该报错（未发 3659）。为验证 3659 返还，测试前置在存档 arm1 注入 `attrGroup=[{attGroupId:1,attId:1},{attGroupId:2,attId:2}]`（与 R161 相同，雕纹系统未实现）；`PopupBox_EquipageResetSucc.lua:161 config nil` 仍存在（重置成功界面可见、返还明细项不显示，R161 遗留）。**尝试过的干净方案**：在 552 arm 条目发 `proto_HeroArms.attrGroup_is_cleared(4006)=true`（与 `arms_is_cleared(4001)` 同机制）→ 实机重跑（21:31 精炼一次 101 成功后点重置）仍报同一 nil（客户端未把该标志用于嵌套 repeated），已回退，未伪造雕纹条目（调研确认 attrGroup 仅属雕纹/curveInfo，纯精炼 arm 官方应为空）。

## 3. 边界 ⚠️（不得夸大）

1. **测试前置注入**：本轮为聚焦精炼，存档注入 6 件装备（200050/200051/200052/200053/200055/200056）与 6 类碎片 211050/211051/211052/211053/211055/211056 各 10（共 60）。装备与碎片本身已在 R172（锻造/重复→碎片）与 R170（分解）实机可达，但**本轮未在同一会话从锻造一路跑到精炼**；另 reset 确认前注入 attrGroup（见 §2）。
2. **属性数值未自建 ⚠️**：节点属性 `attrId`（2999015/2000501…）对应战斗属性表为 AOEPBIN 未还原；服务端只记录 `refiningInfo`（客户端按配置文字显示“英雄全属性 +1”“连击 25%”等效果），**未把精炼属性计入英雄/部队战斗数值**，也未实机验证战斗加成。
3. **costType2 品质池**：已按调研实现 `REFINING_SAME_LEVEL_POOL`（f2：q1→{1}、q2→{2}、q3→{3}、q4→{3,4}、q5→空）；实机为 q4 百里剑（弹窗 6 件 q4 碎片均可选、混搭 2/2 成功）；q1/q2/q3 与 q5 命定空池仅单测（`test_refine_same_level_pool_by_arm_quality_round173`：q4 收 211016 q3 武碎片、拒 211054 q5 命定碎片、q1 收 211000 拒 211004、q5 全拒）。`NFUE_HeroArmsQualityChange` 解锁状态自建为未解锁 ⚠️（官方解锁条件未还原；命定 q5 武器同品阶节点当前无可选材料）。实机仅百里剑 200050；`costNum` ≤2 已实机，3–5 个组合仅单测（全链 15 节点）。
4. **未实机节点**：实机只精炼 4/15 节点（101/102/201/301）；302–1001 共 11 节点及 `isFullRefining=True`（神兵）仅单测覆盖；未实机走完“满精炼”。
5. **重置联动**：`ResetSucc` 返还明细项渲染（`config nil`）仍 ⚠️；重置后同会话详情缓存未即时刷新（重开/重连正常，r2758/r2759）；冷却/次数未实现；符文石返还未实现（本轮无符文石）。
6. **其他未做**：3655 拓印、3607 ForgeArms、3649–3654 Curve（雕纹）、符文石 ArmsStone*、装备碎片其他获取途径、`coreTotalCnt` 等仍 ⚠️。
7. 收尾恢复 `_save_before_r173.json` 干净存档（15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal 同前/total=42/hero_arms=[]/无 talents/无 211xxx、25031/25032/25034/25035），默认重启主城 r2760。

## 4. 证据与文档

- 实机日志：`analysis/r173_refining_live_log.txt`（31 行：21:03 修复前 3674/generic-empty 3675；21:17–21:23 四次 3674/Refining/3675/552；21:25 3659/ResetArms/3660；21:31 回归复验 3674/Refining 一次；各次 Login_C2S）。
- 截图（`docs/screenshots/`）：816–818 精炼页/弹窗/选碎片；819 修复前 generic-empty 本地成功对照；820–821 首次成功与图谱 HUD 59/1；822 重开详情“寻常二”；823–825 初锻解锁/仅同名碎片/成功；826–828 初锻一 57/2/混搭 2/2/成功；829–831 重置页培养消耗 5 碎片/确认弹窗/重置成功；832–833 重置后与重连后列表“寻常”；834 干净主城（首次收尾）；835 最终收尾干净主城（r2764）。
- 生成脚本：`analysis/r173_build_refining_config.py`、`analysis/r173_update_docs.py`。
- 文档：清单 D16 行/§CS Round 173、README §144、update-record §169、HEADER（保持 D10 R169 口径与 D16 重置口径原文）。
- 单测：`Round173RefiningTests` 3 项 → 全量 **217 OK**。

## 5. 下一批

- D16：**3655 拓印**（`PopupBox_EquipageChange` 已加载，入口在装备详情左下图标）或 `3607 ForgeArms`（入口明确且一轮可闭环时）→ D15 判定源（如需运行时打点）→ D10 剩余（连续招募常态入口待用户决策；10 连无入口）。
