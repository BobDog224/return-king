# Round 180（2026-12-30）：D16 符文石收尾——3682 分解 / 3686 锁定 / 3680 合成实机 ✅；3684 自动分解仅协议+单测 ⚠️（233 测试）

## 0. 结论

承接 R179（3678 MountStone 镶嵌/替换/卸下/12h 冷却实机），本轮把符文石「背包页 + 合成/分解/锁定」实机打通（23:52–00:28，r2913–r2963；图 899–921）：

1. **背包符文石页 `Menu_Package_Cameo` 实机 ✅**：主城菜单展开（r2917）→ 背包（r2918）→ 左侧页签下滑 →「符文石 4/300」(191,995) → r2920 列表 4 枚注入符石 + 右侧词条（英雄武力 0.5 / 枪兵武力攻击 0.50%）+ 顶部「筛选」「批量分解」+ 右下锁按钮 + 右上分享。
2. **3686 ChangeStoneLockState 锁定/解锁实机 ✅**：实抓 `3686 seq=57 body=4 10010802`（{1:stoneId=2, 2:state=true}）→ 实现后 `3686 seq=61 body=4 10010803` → `ChangeStoneLockState ok stoneId=3 locked=True` → 3687(空)+552，r2935 辉石·旭锁形+批量分解置灰；`3686 seq=68 body=4 10000803`（state=false）→ locked=False；新合成石 `3686 seq=81 body=4 10010808` → locked=True，**重启重登后 r2959 仍为锁形**；存档 `stones[].locked` 落盘。
3. **3682 DecomposeStone 批量分解实机 ✅**：`PopupBox_EquipageCameoResolve`（r2922 筛选「稀有符文石以下」/「全部放入」/获得材料 铜币/分解）；r2923「全部放入」选中 2 枚蓝石 → 获得材料 铜币 2000 → 点分解实抓 `3682 seq=65 body=4 0a020201`（field1 packed stoneIds=[2,1]）；实现后 `3682 seq=25 body=4 0a020201` → `DecomposeStone ok stoneIds=[1,2] num=2000 coin_key=2 coin_added=2000 stones_left=2` → 3683（`08d00f`=2000）+552，存档 stones=[3,4]、coins["2"] 376425→378425；**重进 r2934 列表 2/300 正确**（r2926 弹窗本身不自动刷新已分解条目：铜币归 0/按钮置灰，属客户端）。
4. **3682 排除锁定石实机 ✅**：重启后 r2959 锁形保持；进分解弹窗「全部放入」只选中未锁的砂金石·月、锁定辉石·晖不入列（r2960 获得材料 铜币 1000）→ 分解实抓 `3682 seq=26 body=3 0a0104`（[4]）→ `DecomposeStone ok stoneIds=[4] num=1000 coin_added=1000 stones_left=1` → 3683(`08e807`=1000)+552；重进 r2963 **1/300**（仅锁定的辉石·晖）。
5. **3680/3681 ComposeStone 合成实机 ✅**：铁匠铺 `Menu_EquipageIronShop` 第三入口「符文石合成」（r2939）→ `Menu_EquipageCameoSynthesis`（r2940：左侧列表仅列 rank≥1 的符石；右侧 2 个「+」槽+结果「?」；底部一键添加/添加/合成/快速合成；「合成后原符文石将消失」）。r2943 列出 2 枚辉石（辉石·旭/辉石·曦）；选中→添加×2 → r2947 预览（品质 ◆0%/◆3%/◆97%/◆0%；属性 英雄谋略/英雄武力 随机；词条 2/1/0 词条）；点合成实抓 `3680 seq=34 body=6 120408031006`（field2 {1:stoneId1=3, 2:stoneId2=6}）；实现后 `3680 seq=26 body=6 120408031006` → `ComposeStone ok consumed=[3,6] results=[(8,112011,showId=7,rank=1,[{'propId':2,'propVal':0.25}])] stones_left=2` → 552 先 + 3681（57B：`resItems{1:newStoneId=8, 2:desc="Equipment_Stone_ComposeResult0"}`）→ **r2951 结果页**：新石图标（辉石·晖）+ 状态「蒙尘」+ 基础属性「英雄谋略 0.25」+ 去镶嵌/继续合成；r2952「继续合成」列表仅剩新石（辉石·晖 英雄谋略 0.25）；r2957 背包符文石 2/300（辉石·晖 + 砂金石·月）。
6. **3684 SetAutoDecomposeStone ⚠️**：服务端已实现（`p.stone_auto_decompose` → 552 `userAttr.stoneInfo.autoDecompose(2)`）+单测；**未实机**——已加载 Lua 脚本（r180mem/r180mem2 全量）中未找到 `SetAutoDecomposeStone` 的 UI 调用，仅 C# 协议名 `Req_SetAutoDecomposeStone_A2S/_Async` 与红点键 `MCR_AutoDecomposeStone`；自动分解触发（新获得低品质符石自动分解）未做（获取途径未做）。

## 1. 实机时间线（r2913–r2963）

| 时间 | 截图 | 事件 |
|---|---|---|
| 23:52–23:54 | r2917/r2918/r2920 | 主城菜单展开→背包→符文石页（4/300，r2920） |
| 23:54:31 | r2921 | 点锁 → `3686 seq=57 10010802`（当时未实现，generic-empty 3687；客户端乐观显锁形） |
| 23:55:10 | r2922/r2923/r2926 | 批量分解→全部放入（铜币 2000）→分解 → `3682 seq=65 0a020201`（当时 generic-empty 3683） |
| 23:57:02 | r2926 | 重启后重试：`3682 seq=25 0a020201` → `DecomposeStone ok ids=[1,2] num=2000 coin_added=2000 stones_left=2` → 3683+552；弹窗未刷新（r2926） |
| 00:04–00:07 | r2934 | 失败 Frida 转储后重拉客户端登录；重进符文石页 **2/300**（r2934，剩辉石·旭+锁定砂金石·月）→ 3682 生效 |
| 00:07:09 | r2935 | `3686 seq=61 10010803` → `ChangeStoneLockState ok stoneId=3 locked=True` → 3687+552；r2935 锁形、批量分解置灰 |
| 00:07:23 | r2936 | `3686 seq=68 10000803` → `ChangeStoneLockState ok stoneId=3 locked=False` → 3687+552 |
| 00:08–00:11 | r2939/r2940/r2943 | 铁匠铺「符文石合成」（r2939）→ `Menu_EquipageCameoSynthesis`（r2940）→ 重进列 2 枚辉石（r2943） |
| 00:12:04 | r2946/r2947/r2948 | 选中+添加×2 → 合成预览 r2947 → 点合成 → `3680 seq=34 120408031006`（当时 generic-empty 3681 → 结果页占位「?」，r2948） |
| 00:14 | r180mem | 重新定位 arena 基址 `0x31362000000` 成功转储 1GB（r180mem；22.5s，客户端存活）→ 反汇编 `Menu_EquipageCameoSynthesis` 等 |
| 00:16:30–00:17:13 | r2950/r2951/r2952 | 重启加载 3680 处理器 → 重选 2 石 → 合成 → `3680 seq=26 120408031006` → `ComposeStone ok consumed=[3,6] results=[(8,112011,7,1,[英雄谋略0.25])]` → 552+3681 → **r2951 结果页（辉石·晖/蒙尘/英雄谋略 0.25）**；r2952 列表仅 1 枚新石 |
| 00:17–00:20 | r2953–r2959 | 回主城途中误触开场视频（r2953 跳过）、世界地图（r2954/2955）、回城（r2956）；背包符文石页 2/300（r2957 新辉石·晖+砂金石·月） |
| 00:19:49 | r2958/r2959 | 新石点锁 → `3686 seq=81 10010808` → `ChangeStoneLockState ok stoneId=8 locked=True` → 3687+552；重启重登 r2959 **锁形保持** |
| 00:20:51 | r2960/r2961 | 批量分解「全部放入」仅选未锁砂金石·月（铜币 1000，r2960）→ 分解 → `3682 seq=26 0a0104` → `DecomposeStone ok ids=[4] num=1000 coin_added=1000 stones_left=1` → 3683+552；弹窗未刷新（r2961） |
| 00:21 | r180mem2 | 趁分解弹窗打开再次转储（得 `PopupBox_EquipageCameoResolve` 26 chunks） |
| 00:27–00:28 | r2962/r2963 | 重启重登，关闭残留弹窗 r2962 → 符文石页 **1/300** 仅锁定的辉石·晖（r2963） |

## 2. 协议与抓包（proto 已确认）

- `3682 DecomposeStone_C2S{1: repeated int64 stoneId（packed）}` → `3683 DecomposeStone_S2C{1: int64 num}`；
  实抓 `3682 seq=65 body=4 0a020201` → stoneIds=[2,1]（`0a 02 02 01` = field1 packed 2 bytes）；`0a0104` → [4]。
  实现后 `3683` 体 `08 d0 0f`=2000 / `08 e8 07`=1000（field1 varint）。+552（`userAttr.stoneInfo` 全量快照，`stones` 移除已分解）。
- `3686 ChangeStoneLockState_C2S{1: int64 stoneId, 2: bool state}` → `3687 ChangeStoneLockState_S2C{}`（空）；
  实抓 `3686 seq=57 body=4 10010802`（{1:2,2:true}）；`10010803`（{1:3,2:true}）；`10000803`（{1:3,2:false}）；`10010808`（{1:8,2:true}）。+552。
- `3684 SetAutoDecomposeStone_C2S{1: bool autoDecompose}` → `3685 SetAutoDecomposeStone_S2C{}`（空）。未实机 ⚠️。
- `3680 ComposeStone_C2S{2: repeated ComposeStoneItem{1: int64 stoneId1, 2: int64 stoneId2}}` → `3681 ComposeStone_S2C{3: repeated ComposeStoneResItem{1: int64 newStoneId, 2: string desc}}`；
  实抓 `3680 seq=34 body=6 120408031006` → field2 `{1:3, 2:6}`；实现后 `3680 seq=26` 同体。
  3681 体：`1a220808121e` + `Equipment_Stone_ComposeResult0`（field3 len34：{1:newStoneId=8, 2:desc key}）。
- 客户端处理（r180mem 反汇编）：`Menu_EquipageCameoSynthesis` chunk 918–948：`OnClickBtnSynthesis` 组 `{stoneId1, stoneId2}` 调 `RequsetCameoComposeA2S`，回包回调 `resItems[1].newStoneId` → `mgr.weapon.Data:GetUserStoneDataById(newStoneId)` 取新石；`desc` 可选（缺省 `Equipment_Stone_ComposeResult0`）作结果页状态文本 key → chunk 640–689 `RefreshSuc` 用新石 `showId`（名称/图标）、`tid`（rank→品质角标）、`properties`（基础属性/宝石属性）渲染，`m_LabState` 显示 `ComposeResult0`=「蒙尘」。**因此 3681 必须晚于含新石的 552**（本轮回包顺序 `[552, 3681]`）。
- 3684：r180mem 全量 Lua 脚本中未见 `SetAutoDecomposeStone` 调用（仅 C# 名 + 红点键 `MCR_AutoDecomposeStone`）→ 无 UI 入口实机 ⚠️。

## 3. 配置与自建规则

- `StoneDecomposeConfData`：rank 0→1000、1→2000、2→5000、3→10000 铜币；铜币=`coins["2"]`（`player_data.COIN_COPPER=2`；`COIN_SILVER=15`）。`StoneMiscConfData{2:43200}`（12h 冷却）、`{10..14: 蒙尘/传承/衍变/粹炼/点石成金}`（合成结果状态文本）。
- `ArmsStoneConfData`：`112001/112002/112003`=方/六角/圆 rank0；`112011/112012/112013` rank1；`112021/112022/112023` rank2；`112031` 特殊 rank3。
- `ArmsStoneShowConfData` 40：按 f2=rank 分组（rank0 1–4/13–16/25–28 砂金石·星/辰/月/曜；rank1 5–8/17–20/29–32 辉石·旭/曦/晖/炽；rank2 9–12/21–24/33–36 弈石·风/水/山/林；rank3 37–40 补天石·青龙/白虎/玄武/朱雀）。
- `ArmsStoneComposeConfData` 7 行按输入两石 rank 排序对 (f3,f4) 给结果 rank 权重（subs 索引 0..3→结果 rank）：
  (0,0) 9500/500/0/0；(0,1) 7000/3000/0/0；(0,2) 4000/4000/2000/0；(1,1) 0/9700/300/0；(1,2) 0/5000/5000/0；(2,2) 0/0/9700/300；(3,3) 0/0/0/10000。
  实机 r2947 预览 (1,1) 显示「◆3% ◆97%」与 300/9700 吻合。
- `ArmsStoneEntriesComposeConfData` 9 行按 (rank1,rank2) 给词条数权重 f5/f6/f7：本轮按 **f5=P(0 词条)、f6=P(1 词条)、f7=P(2 词条)**（(0,0) 6000/4000/0、(0,1) 2000/8000/0、(0,2) 1000/8000/1000、(1,1) 1000/8000/1000、(1,2) 500/7000/2500、(2,2) 0/2000/8000 等）。
- 自建规则 ⚠️（官方服务端 3680/3682/3684/3686 处理均未抓到）：
  - 分解（3682）：仅未锁定且未镶嵌；一次可多枚（packed）；按 conf rank 累计铜币；3683 num=合计铜币；从 `p.stones` 移除；失败回 3683 `{1:0}` errorCode=1（STONE_NOT_FOUND/STONE_LOCKED/STONE_MOUNTED/BAD_STONE）。
  - 锁定（3686）：直接改 `st["locked"]`；未知石 STONE_NOT_FOUND。
  - 自动分解（3684）：仅记录 `p.stone_auto_decompose`；552 的 `stoneInfo.autoDecompose(2)` 下发。
  - 合成（3680）：两石须同类型、均 rank≥1、未锁定、未镶嵌；同一次多对批量（原子校验，任一非法整体拒绝不改档）；结果 rank 按 compose 权重；结果 tid=112000+rank*10+(type+1)（rank3→112031）；showId 取该 rank 首组 4 个随机；词条从两石 `properties` 并集随机取 k 个、propVal 取较大者；`productScore` 100+100*rank；新石 id 自增入包；desc 固定 `Equipment_Stone_ComposeResult0`；回包 `[552, 3681]`；失败回 3681 errorCode=1（BAD_STONE/STONE_NOT_FOUND/STONE_LOCKED/STONE_MOUNTED/STONE_CONF_MISSING/STONE_RANK_TOO_LOW/STONE_TYPE_MISMATCH）。

## 4. 服务端改动

- `server/equip_stone.py`：新增 `_varints_from_field`（packed/逐 varint）、`decompose_stone`、`change_lock_state`、`set_auto_decompose`、`_show_ids_of_rank`、`_parse_compose_items`、`_weighted`、`compose_stone`；模块 docstring 仍为 R179 头部（R180 细节见函数 docstring 与本文件）。
- `server/game_logic.py`：新增 `3680`（失败 3681 errorCode=1；成功 `[552, 3681]`，日志 `ComposeStone ok consumed=… results=…`）、`3682`（失败 3683{1:0} errorCode=1；成功 `[3683{1:num}, 552]`，日志 `DecomposeStone ok …`）、`3684`（`[3685 空, 552]`）、`3686`（失败 3687 errorCode=1；成功 `[3687 空, 552]`）分支，均位于 `3678` 之前。
- `server/tests/test_protocol.py`：`Round179StoneTests` +`test_decompose_lock_auto_round180`、`test_compose_stone_round180` → **232→233 OK**（全量 `python -m unittest discover -s server\tests`）。
- `analysis/r180_dump_mem2.py`（arena 基址改为从 `/proc/<pid>/maps` 定位的 `0x31362000000`；R179 旧基址在新进程已失效，原 `r180_dump_mem.py` 失败原因）。

## 5. 单测覆盖

- `test_decompose_lock_auto_round180`：3686 锁定 id2 → 3687+552/locked+552 field7；锁石分解 STONE_LOCKED；解锁；mount c→arm2 slot2；拆已镶 STONE_MOUNTED；`3682 0a020201` → 3683 num=3000（id2 rank1 2000 + id1 rank0 1000）+ 铜币 +3000 + stones 剩 [3,4] + 552/落盘；未知/空/未知锁错误；3684 true/false → 3685+552、`stoneInfo field2` 有/无。
- `test_compose_stone_round180`：确定性 rng 直接调 `compose_stone`（(1,1) rank 权重→rank1、1 词条、词条取并集首项、showId=5、tid=112011、desc、newStoneId=7、consumed=[2,5]）；完整协议 `send(3680)` 回 `[552, 3681]`、3681 解出 `{1:9, 2:"Equipment_Stone_ComposeResult0"}`、stored；失败：STONE_LOCKED / STONE_TYPE_MISMATCH / BAD_STONE / STONE_NOT_FOUND / STONE_RANK_TOO_LOW / 空体 / STONE_MOUNTED；多对批量原子拒绝与两对成功（resItems 14,15）。

## 6. 边界 ⚠️（如实标注，不称全闭环）

- **3684 自动分解**：协议+单测已实现；**无实机**（已加载脚本找不到 UI 入口；自动分解触发未做）。
- **合成规则自建**：结果 rank/词条数权重来自官方配置，但类型限制、tid/showId 映射、词条并集取值、productScore、desc 状态选择均为自建；仅下发 `ComposeResult0`（显示「蒙尘」），其余状态 `传承/衍变/粹炼/点石成金` 未实现。
- **客户端现象（非服务端）**：① 合成预览 r2947 词条概率显示 10%/10%/10%（配置 (1,1)=1000/8000/1000），且「属性名字 9.99~99.99」+ `RefreshRight` line 561 Lua 报错（不影响合成）；② 分解弹窗在 3683+552 后不自动移除已分解条目（铜币归 0/按钮置灰，r2926/r2961），退出重进/重启列表正确（r2934/r2963）；③ 合成结果页只显示状态「蒙尘」而非石名（石名在列表显示 辉石·晖）。
- **未实机**：批量合成 `PopupBox_EquipageCameoBatch`、快速合成 `m_FastFlag`、合成界面「上锁」按钮（`m_BtnLock`→3686）、结果页「去镶嵌」、分享 `Menu_Share`。
- **获取途径未做** → 符石仍为测试档注入/测试辅助 `add_stone`；词条→英雄/部队属性、战力、评分/拍卖未验证。
- 本轮曾有一次 Frida 转储失败（旧 arena 基址已失效 + 误杀服务端），已定位并改用新基址成功；实机期间服务器/客户端多次重启，均已恢复。

## 7. 证据

- 日志：`analysis/r180_stone_live_log.txt`（37 行，2026-12-29 23:54:31–2026-12-30 00:27:33）
- 截图：`docs/screenshots/899-r180-…` … `921-r180-cameo-1of300-locked-after-restart-r2963.png`（23 张）+ `922-r180-clean-maincity-r2965.png`（收尾干净主城，势力 2,675/领地 0/0）
- 内存转储：`analysis/r180mem/arena.bin`（合成界面加载时，1024MB）、`analysis/r180mem2/arena.bin`（分解弹窗加载时，1024MB）——本地不入库
- 取证脚本：`analysis/r180_dump_mem2.py`、`analysis/r180_dump_mem3.py`
