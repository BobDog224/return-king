# E4 手动分解：背包技能卡「转换技能点」（1211 扩展技能卡 + 1022/1023 协议补齐）实机证据（Round 108）

> 结论：**手动分解技能卡功能实机 ✅**（入口：背包→技能卡→右侧「转换技能点」→ `PopupBox_HeroSkillResolve`；
> 客户端实际发 **1211 TransSacredObject2SkillPoint**，`SacredObject{1:itemId=2000n,2:num}` + `2:coinType`）。
> 服务端把 1211 的可分解道具从“信物 19000+/22000+”扩展到 **技能卡 2000n（ItemConfData type=70）**，与信物同表：
> 每张铜币 50 → q2=10 / q4=40；每张帝国币 5 → ×2（q2=20 / q4=80）。
> 独立协议 `1022 DecomposeHeroSkill → 1023` 一并补齐（只接受技能卡，单测通过）；**客户端已加载脚本未见调用 1022，
> 实机入口走 1211**，故 1022 标“协议实现+单测，未实机”。

## 1. 客户端入口与抓包（实机）

- 背包列表点未分解技能卡（如 20059 铁壁 / 20043 剑盾突击）→ 右侧详情：
  “获得后，将解锁技能铁壁。如果已经解锁，将获得铁壁信物。”+ 底部按钮 **「转换技能点」**（图 363/r1450）。
- 点击后打开 `PopupBox_HeroSkillResolve`（与 R104 信物兑换同一个弹窗，图 364/r1451）：
  - 左侧列表按稀有度筛选，默认「稀有信物以下」（4★/5★ 需切到「全部信物」才显示，r1469→r1470）；
  - 选中技能卡后右侧「可获得 技能点」与底部按钮金额实时按品质显示：
    - 铁壁 q2：可获得 **10**；帝国币分解 **5**（双倍获取）；铜币分解 **50**（图 365/r1452）；
    - 剑盾突击 q4：可获得 **40**；帝国币分解 5；铜币分解 50（图 370/r1471）；
  - 点「帝国币分解」→ `PopupBox_CommonDiamondConfirm_UGUI`：“是否消耗 [帝国币] 5帝国币 分解信物?”（图 367/r1462）；
  - 点「铜币分解」：q2/q3 直接发送；**q4/q5 先弹高品确认**：
    “传说信物和史诗信物十分珍贵，可用于激活英雄天赋。是否确认分解?”（图 371/r1472）。
- **修复前抓包（19:33:42）**：选 20059 铁壁点铜币分解 → 客户端发 1211
  `body=10 0a0608db9c0110011002` = `{1:{1:20059,2:1}, 2:2}`；服务端当时仅认 `SACRED_ITEM_QUALITY`（19000+/22000+）→
  `TransSacredObject2SkillPoint rejected objs=[(20059, 1)] coin=2: NOT_SACRED_OBJECT` → 1212 error →
  客户端弹 `protoId: 1211 errorCode: 1`（图 366/r1453）。
- **修复后抓包**：
  - 帝国币：19:36:23 `1211 body=10 100f 0a0608db9c011001`（coinType=15、20059×1）→
    `TransSacredObject2SkillPoint coin=15 count=1 cost=5 gain=20 consumed={20059: 1} skillPoints=600`；
  - 铜币：19:38:41 `1211 body=10 1002 0a0608cb9c011001`（coinType=2、20043×1）→
    `TransSacredObject2SkillPoint coin=2 count=1 cost=50 gain=40 consumed={20043: 1} skillPoints=650`。

## 2. 数值规则（与 E4a 信物同表）

- 每张消耗（官方 `MiscConf.heroConf`，R107 已核）：**铜币 50** / **帝国币 5**；
- 技能点：`5*2^(q-1)`（q2=10、q3=20、q4=40、q5=80）；**帝国币分解 ×2**（自建还原值，官方
  `SacredObjectTransferSkillPointConfData` 为 AOEPBIN 不可读，与 R104 一致）；
- 技能卡品质 `hero_collect_data.SKILL_ITEM_QUALITY`（ItemConfData type=70，85 张：q2×6/q3×6/q4×25/q5×48）。

## 3. 服务端实现

- `server/player_data.py` `trans_sacred_to_skill_point`（1211 处理核心）：
  - 品质查找改为 `SACRED_ITEM_QUALITY.get(item_id)` → 若空再 `SKILL_ITEM_QUALITY.get(item_id)`；
    其余校验/扣费/加技能点逻辑不变（铜币走 `_spend_copper` 同步资源 #7；帝国币扣 `p.coins['15']`；失败不改档）；
  - 错误口径：`COIN_TYPE_INVALID` / `NUM_INVALID` / `NOT_SACRED_OBJECT`（20000 技能点道具、6003 等仍拒绝）/
    `ITEM_NOT_ENOUGH` / `EMPTY` / `COIN_NOT_ENOUGH`。
- `server/game_logic.py` 新增 `t == 1022`：
  `DecomposeHeroSkill_C2S {1: repeated SkillItemInfo{1:skillItemId,2:cnt}, 2:coinType}` → `1023`（空 S2C）+ `552`；
  只接受 `SKILL_ITEM_QUALITY` 内技能卡（非技能卡 → `NOT_SKILL_ITEM`），币种非法 → `COIN_TYPE_INVALID`，
  空列表 → `EMPTY`；成功复用 `trans_sacred_to_skill_point` 并记录 `DecomposeHeroSkill` 日志。
- `1211` 路径（客户端实机入口）无需改协议：加上技能卡品质表后直接通过。

## 4. 单测（138 项）

新增 `test_skill_card_convert_to_skill_points_1211_and_1022`：
- 1211 铜币 20059(q2) → +10 技能点、-50 铜币/资源 #7、卡 2→1；
- 1211 帝国币 20048(q3) → +40（20×2）、-5 帝国币、铜币不动、卡 1→0；
- 1211 帝国币 20054(q2) → +20、-5 帝国币；
- 1211 拒绝：20000（技能点道具）/6003 → `NOT_SACRED_OBJECT`；20059×5 → `ITEM_NOT_ENOUGH`；
  铜币 10 → `COIN_NOT_ENOUGH`（均不改档）；
- 1022 铜币 20059(q2) → +10、-50 铜币、卡 1→0；1022 非技能卡（19014）→ `NOT_SKILL_ITEM`；
  空 → `EMPTY`；coinType=99 → `COIN_TYPE_INVALID`；
- 存档重载：技能点 `sp0+80`、三张卡均 0、铜币 `cu0-100`。
- `python -m unittest discover -s server\tests` → **Ran 138 tests … OK**（连跑 3 次均 OK）。

## 5. 实机时间线（2026-12-28 19:33–19:39；服务端 19:34:47 重启含修复；客户端 19:35:46 冷启动 pid 51267）

| 时间 | 操作 | 结果 / 证据 |
| --- | --- | --- |
| 19:33:23 | 背包点 铁壁(20059) → 转换技能点 | 打开 `PopupBox_HeroSkillResolve`（图 364/r1451）；列表 冲击×2、激怒×1、铁壁×1 |
| 19:33:31 | 选铁壁 | 可获得 10；帝国币分解 5、铜币分解 50（图 365/r1452） |
| 19:33:42 | 点铜币分解（修复前） | 1211 `{1:{1:20059,2:1},2:2}` → `NOT_SACRED_OBJECT` → 客户端报错 `protoId: 1211 errorCode: 1`（图 366/r1453） |
| 19:34:47 | 服务端重启（1211 接受 SKILL_ITEM_QUALITY + 1022 处理器） | 日志 `CFDG local backend starting` |
| 19:35:46 | 客户端冷启动（pid 51267） | 背包仍显示 铁壁（图 363/r1450 时点；重启后 r1460） |
| 19:36:03–19:36:23 | 铁壁 → 转换技能点 → 选铁壁 → 帝国币分解 → 确定 | 1211 coin=15；`cost=5 gain=20 consumed={20059:1} skillPoints=600`；弹窗刷新 **信物背包 7/800**、铁壁消失、可获得 0；顶栏 获得技能点 **600**、帝国币 **1000002079**（图 367/r1462 确认框、图 368/r1463）；存档 `skill_points=600, silver=1000002079, 20059 不在背包` |
| 19:36:51 | 未设置自动分解下单抽（池 600） | 抽到 **4★ 剑盾突击(20043)**；`autoDecompose=[] autoCost={}`、`skillPoint+10`；结果页「未设置自动分解 / 获得技能点 10 / 新」（图 369/r1464）；顶栏 技能点 610；20043 入包 |
| 19:37:52–19:38:33 | 背包点 剑盾突击 → 转换技能点 → 筛选「全部信物」→ 选剑盾突击 | 默认「稀有信物以下」不显示 4★（r1468），切「全部信物」后可见（r1470）；选中后 **可获得 40**、帝国币 5、铜币 50（图 370/r1471）；点铜币分解弹史诗确认“传说信物和史诗信物十分珍贵…”（图 371/r1472） |
| 19:38:41 | 点确定 | 1211 coin=2；`cost=50 gain=40 consumed={20043:1} skillPoints=650`；弹窗刷新 **信物背包 7/800**（剑盾突击消失）、可获得 0；顶栏 获得技能点 **650**（图 372/r1473）；存档 `skill_points=650, copper=297512 (-50), silver=1000002079 不变, 20043 不在背包` |
| — | 最终存档 | `skill_points=650`、`coins['2']=297512`、`coins['15']=1000002079`、`lord_settings={'78':0,'79':0,'128':0,'129':0}`；20043/20059 均不在背包；19003 信物仍在 |

## 6. 口径与残留

- **E4 口径**：E4a（1211 信物兑换，R104 实机 ✅）、E4b（自动分解，R107 实机 ✅）、**E4c 手动分解技能卡（1211，R108 实机 ✅）**；
  `1022/1023 DecomposeHeroSkill` 协议实现+单测（客户端未走，未实机）；自动进阶 `isBlue/PurpleAutoStageUp`（492 field9/10）未做。
- 手动分解实机覆盖：q2×帝国币（+20/-5）、q4×铜币（+40/-50）；q2×铜币、q3×铜币/帝国币、q4×帝国币、q5 由同公式/单测覆盖，未逐一实机。
- 「全部放入」多张一次分解、混合信物+技能卡一次 1211 未实机（单测/公式覆盖）；高品确认（q4/q5）与帝国币确认弹窗已见。
- 客户端「切换稀有度筛选」等 UI 细节已记录（默认稀有信物以下不显示 4★/5★ 技能卡）。
