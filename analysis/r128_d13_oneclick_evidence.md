# D13 Round 128（2026-12-29）：一键进阶 4739 实机闭环 + 1031/244/490 入口调查更新

> 接 Round 127（`3bbb3ab`）。上轮结论：246 将印优先（实机 1★→5★）、1004 碎片合成（实机）已通；490/1031/244 无已加载 UI 调用。
> 本轮发现真正的「一键进阶」入口与协议：**背包「信物」页 → 一键进阶 → `PopupBox_RapidAdvancement` → 4739 `OneClickLevelUp_C2S`**（不是旧 490）；已实现并实机闭环（英雄进阶 + 技能升阶两页签）。

## 1. 新发现：入口与协议

- **入口**：主城 → 展开菜单 → 背包（`Menu_Package`）→ 左侧「**信物**」页签（`12/800` 页面）→ 顶部「**一键进阶**」按钮（图 482/r1869）→ `PopupBox_RapidAdvancement`（图 483/r1876）→ 勾选英雄/技能 → 「确认进阶」→ 二次确认「是否消耗3个英雄信物/将印进阶2个英雄？未解锁的信物将不会消耗，需手动勾选才可被消耗」（图 484/r1871）→ 「确定」。
- **协议**：`analysis/pc_proto_ids.json`：**4739 `OneClickLevelUp_C2S_Msg` / 4740 `OneClickLevelUp_S2C_Msg`**（cs_hero.pb）：
  - `OneClickLevelUp_C2S_Msg {1: upType, 2: repeated HeroLevelUpgrade{1: heroId, 2: heroStar}, 3: repeated SkillLevelUpgrade{1: skillId, 2: skillLevel}}`
  - `OneClickLevelUp_S2C_Msg`（空）
- **实机抓到的请求**：
  - 英雄页：`0801120410040810120410020813` = upType=1, heroLevelUp=[{heroId:16, heroStar:4},{heroId:19, heroStar:2}]（腓力四世 3★→4★、大流士一世 1★→2★）；确认后第二次请求字节序为 `1204081010041204081310020801`（同内容，字段顺序变化）。
  - 技能页：`1a0608819b0c10030802` = upType=2, skillLevelUp=[{skillId:200065（0x0c9b81 变长）, skillLevel:3}]（避芒击惰 2阶→3阶）。
- **界面含义**：
  - 英雄页：列「英雄名称 / 进阶预览（星阶前后） / 消耗信物/将印」；实机列出 **腓力四世 3★→4★ 消耗 19016×2**、**大流士一世 1★→2★ 消耗 19019×1**（图 483/r1876）。
  - 技能页：列「技能名称 / 进阶预览（阶星） / 消耗信物/将印」；实机（staged 22065=1）列出 **避芒击惰 2阶→3阶，消耗 避芒击惰信物×1**（图 486/r1880）。
  - 故 `SkillLevelUpgrade.skillLevel` = **目标阶（1..5）**，走技能升阶（信物，22000+skillId%100000），**不是** 1024 技能等级（技能点+铜钱）。旧 `490 HeroOneKeyStarUp` 在本客户端不是「一键进阶」入口所用协议（客户端实际发 4739）；490 仍保留后台+单测，标注为旧/无调用方。

## 2. 服务端实现（Round 128）

- `server/player_data.py::one_click_level_up(p, hero_targets, skill_targets)`：
  - **先整体预校验**（不产生任何变更）：
    - 英雄：每个目标 `heroStar` 必须 > 当前星且 ≤5；逐级按 `HERO_STAR_SACRED_COST` 模拟 **将印优先(27000+heroId)、信物补足(19000+heroId)**；不足 → `SACRED_NOT_ENOUGH`；英雄不存在 → `HERO_NOT_FOUND`；越界/回退 → `BAD_AIM_STAR`。
    - 技能：每个目标 `skillLevel`（阶）必须 > 当前阶且 ≤5；逐级按 `SKILL_STAGE_SACRED_COST` 模拟技能信物（`22000+skillId%100000`）；不足 → `SACRED_NOT_ENOUGH`；不存在 → `SKILL_NOT_FOUND`；越界/回退 → `BAD_AIM_LEVEL`。
  - **再应用**：英雄逐级 `star_up_hero`（记录 `cost_sacred`/`base_star`）；技能逐级 `stage_up_skill`（记录 `skill_cost_sacred`）；支持英雄+技能同请求。
  - 返回 `{heroes:[{heroId,from,to,steps}], skills:[{skillId,from,to,steps}]}`。
- `server/game_logic.py` 新增 `4739` 分支：解析 upType / heroLevelUp / skillLevelUp → `one_click_level_up` → 失败回 `4740` error_code=1 + error_msg；成功 **先推 552 RootAttrNtf 再回 4740**（客户端随后打开 `PopupBox_AdvancementSuccess`），并存档。
- 测试：新增 `test_one_click_level_up_4739`（英雄 16→4★+19→2★ 实机同款；多星 1★→3★ 将印优先；3★→5★ 预校验失败不扣；多目标一可一不可整体失败；补足后 3★→5★ `cost_sacred={"27052":3,"19052":3}`；技能 2阶→3阶 信物 22065×1；越界/回退/不存在；不足不扣；英雄+技能混合；持久化重载）→ **153 项全绿**。

## 3. 实机时间线（2026-12-29，日志摘录 `analysis/r128_d13_oneclick_server_log.txt`）

1. **08:57:26** 背包「信物」页点「一键进阶」→ `PopupBox_RapidAdvancement`（图 482/483）；此时服务端是 Round 127 代码（无 4739 处理）。
2. **08:57:46** 第一次「确认进阶→确定」：客户端发 `4739 body 0801120410040810120410020813`；旧服务端回 `4740 generic-empty`。客户端仍打开 `PopupBox_AdvancementSuccess`（图 r1872），但**存档未变**（`heroes[16].star_level=3`、`19016=2`）→ 证明旧服务端只弹窗不生效。
3. **08:59:23** 服务端重启（新 4739 代码）；08:59:52 客户端冷启动 pid 23683。
4. **09:01:32** 再次 背包「信物」→「一键进阶」→ 英雄页（腓力四世 3★→4★、大流士一世 1★→2★，图 483–484）→ 确定：
   - 客户端 `CSHeader type=4739 body=14 1204081010041204081310020801`
   - 服务端 `OneClickLevelUp upType=1 heroes=[(16, 4), (19, 2)] skills=[] -> {'heroes': [{'heroId': 16, 'from': 3, 'to': 4, 'steps': [... item 19016 need 2 used 19016×2]}, {'heroId': 19, 'from': 1, 'to': 2, ... item 19019 need 1 ...}]}`
   - 回 `552 RootAttrNtf` + `4740 one-click-level-up`；客户端 `PopupBox_AdvancementSuccess`「**进阶成功**」（图 485/r1877；腓力四世 4 红、大流士一世 2 红）。
   - 存档：`heroes[16].star_level=4`、`cost_sacred={"19016":2}`、`base_star=3`；`heroes[19].star_level=2`、`cost_sacred={"19019":1}`、`base_star=1`；`items 19016/19019` 删除；`19014=1/19052=2/27052=2` 未动。
5. **09:03:01** 为测技能页：停服→stage `items['22065']=1`→重启；客户端点「重试」重连（`[login.reconn] OnBtn_TryReconnect`，图 r1879），已保存的英雄星级保持；重开「一键进阶」→ 技能页（图 486/r1880）列出 **避芒击惰 2阶→3阶，避芒击惰信物×1**。
6. **09:03:29** 确定：客户端 `CSHeader type=4739 body=10 1a0608819b0c10030802`（upType=2, skill 200065→3）→ 服务端 `OneClickLevelUp upType=2 heroes=[] skills=[(200065, 3)] -> stage 2→3, item 22065 need 1 used` → 552 + 4740 → `PopupBox_AdvancementSuccess`「进阶成功」（3 红星，图 487/r1881）。
   - 存档：`skills[200065].stage=3`、`level=1` 未变；`items 22065` 删除；`skill_cost_sacred["200065"]={"22065":2}`（含此前升阶累计）；技能点 1350 未动（技能升阶不用技能点）。
7. **重登/重连保持**：09:03 重连后英雄 16=4★/19=2★ 保持；技能 200065=3 阶、items 22065 已扣保持；存档由服务端每次请求写盘。

## 4. 1031 / 244 入口调查（本轮继续，仍未定位）

- 全 Proto 常量扫描（`analysis/mem_find_users.py`，mem13/mem22）：`Req_HeroSurmount_A2S`/`Req_ComposeHero_A2S` 仅 HeroNet.lua L221/L6 定义；`RequestHeroSurmount`/`RequestComposeHero` 无已加载脚本引用；`Menu_HeroSurmountSuccess_UGUI`/`Menu_HeroDetails` 未加载。
- 本轮新覆盖的 UI 路径（均无 1031/244）：
  - 背包「全部/信物」页：英雄卡（1009/1011/1041）详情无「使用」；长按卡片仅选中；将印详情无按钮；「一键进阶」= 4739（非 1031/490）。
  - 英雄列表普通视图 + 卡片网格视图（左下「全部」切换，图 1883–1887）：选卡仅展示/切换模型；未拥有英雄详情仅星级「+」→ 打开 `Menu_HeroUpStarN` 并提示「请先获得英雄」（r1860）。
  - `Menu_HeroUpStarN`（35 Protos）：仅 `RequestHeroUpStar`（246）；5★ 满阶+持有将印 2 仍只有「已进阶」（R127 图 478/r1857）；长按「进阶」1.5s 仍 246（R127）。
  - `PopupBox_RapidAdvancement`：英雄页用 4739 heroLevelUp；技能页用 4739 skillLevelUp（升阶），无 1031/244。
  - 传奇殿堂 `Menu_AdvancedSkillHallofLegends` → 卡片点击 `PopupBox_AdvancedHeroPalace`（非 Detail/Compose）。
  - 英雄列表「筛选」= 排序（品质/阶级/风格/名称）+ 品质/专精/风格/技能筛选，无合成/升红项。
- 结论：本客户端当前可进入的 UI 中未发现 1031/244 调用；1031（HeroSurmount）与 244（ComposeHero）继续保持「后台+单测、实机入口未定位」，不写实机通过。后续可尝试：`Menu_NewHero_UGUI`/`Menu_HeroFullScr`/`Menu_HeroDetails` 的未加载脚本（需解 TBA 或找到加载它们的入口）、限定/赛季英雄（花朝/将印高阶英雄）是否有独立升红 UI。

## 5. 截图与日志

| 图 | 内容 |
|---|---|
| 482（r1869） | 背包「信物」页 + 顶部「一键进阶」按钮；芈月将印详情 |
| 483（r1876） | `PopupBox_RapidAdvancement` 英雄页：腓力四世 3★→4★（信物×2）、大流士一世 1★→2★（信物×1） |
| 484（r1871） | 二次确认「是否消耗3个英雄信物/将印进阶2个英雄？」 |
| 485（r1877） | 英雄一键进阶成功（腓力四世 4★、大流士一世 2★） |
| 486（r1880） | 技能页：避芒击惰 2阶→3阶（避芒击惰信物×1） |
| 487（r1881） | 技能一键升阶成功（避芒击惰 3 红星） |

日志：`analysis/r128_d13_oneclick_server_log.txt`（12 行，含 4739 实机请求、OneClickLevelUp 摘要、4740+552）。
（R127 图 472–481 见 `analysis/r127_d13_evidence.md`。）

## 6. 测试与复现

- `python -m unittest discover -s server\tests` → **Ran 153 tests OK**（Round 127 的 152 + 本轮 `test_one_click_level_up_4739`）。
- 实机 staged：`items['22065']=1`（技能信物，仅技能页用）；英雄页用存档已有 19016=2、19019=1。
- 复现：背包 → 信物 → 一键进阶 → 选英雄/技能 → 确认进阶 → 确定 → 4739 → `PopupBox_AdvancementSuccess`。

## 7. 残留（如实）

- 1031 HeroSurmount / 244 ComposeHero 实机入口仍未定位；仅后台+单测。
- 490 `HeroOneKeyStarUp` 本客户端「一键进阶」实际使用 4739；490 无调用方（后台保留、单测）。
- 4739 的「技能页」= 技能升阶（信物），不是 D12 的技能等级升级 1024/1025；D12 入口另查。
- 4739 错误路径（材料不足/越界/不存在）仅单测（正常 UI 只列出可进阶项，无法在实机触发错误请求）。
- 4739 的 **将印优先** 与 246 共用 `star_up_hero`；本轮实机 4739 用信物（腓力四世/大流士一世无将印），将印优先的实机证据为 R127 的 246 芈月 1★→5★；4739 将印路径另有单测。
- `HeroStarConfigData`(AOEPBIN) 未解密；`SkillLevelUpgrade.skillLevel` 语义按实机「2阶→3阶」确认为目标阶。
