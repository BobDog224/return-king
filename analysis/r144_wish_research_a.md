# Round 144 心愿招募（WishRecruit）调研 A：奖励包 / WishSelect 候选 / Lua 字段语义

> 只读调研：未修改 `server/` 任何文件、未停止/重启服务、未操作 adb/模拟器、未改存档。
> 脚本与中间产物均在 `analysis/`，以 `r144_` 前缀命名；本报告不含手机号/[已脱敏-redacted] 等敏感信息。
> 证据来源：`analysis/apk_story/*`（story-1004 pbin）、`analysis/story1004/*`、`analysis/decrypted_pbin/*`、APK `tools/official-1.28.0.66.apk` 内 `assets/res/main/protobuf/cfg/pb/{ResReward,ResItem,ResHero}.pb`、`assets/res/main/protobuf/net/pb/*`（协议描述符）、`analysis/mem23/arena.bin`（Lua 5.4 字节码内存镜像，base `0x4F14C000000`）。
> Lua 反汇编工具：`analysis/r144_lua.py`（修正了 `mem_lua.py` 的 JMP 25-bit sJ 与 iABC 立即数 `sB=B-127` 解码；`JMP` 目标 = 指令下标 + 1 + sJ，sJ 取 bits 7..31 减 16777215；经 Lua 5.4.9 源码 `lvm.c`/`lopcodes.h` 核对）。行号为 proto 的 `linedefined`（与 `mem_lua.py` 输出的 `line` 相同）。

---

## 0. 结论速览

1. **10 个档位奖励 rewardId 全部是“单物品、必得”包，不是随机/权重包**：
   - `2300222/2300223/2300224` → 物品 `30092 限时卡池招募券` ×1/×3/×5（RewardConfData_15 #168/#169/#170）；
   - `2300311/2300312` → `7003 帝国币` ×100；`2300313` → ×200（RewardConfData_15 #225/#226/#227）；
   - `2300326/2300327/2300328` → `7003 帝国币` ×100/×100/×100（RewardConfData_15 #240/#241/#242）；
   - `2500285` → `42123 30天祥云祈愿头像框` ×1（RewardConfData_17 #283，`absoluteProbability=1.0`）。
2. **WishSelect 的 83 个候选 rewardId 全部可在 `RewardConfData_12` 找到单物品包**：`2000xxx` → 物品 `1000+heroId`（ItemType=72 英雄解锁卡），`2020xxx` → 物品 `20000+skillId`（ItemType=70 技能道具）。`typeId=1` 对应英雄、`typeId=2` 对应技能（83/83 数据一致）。
   `rareId` **不是英雄/技能固有稀有度**：同一候选在不同 wishPoolId 中可为 2 或 3（如 2000053 张飞：wishPool 12/26/36/… 为 2，wishPool 88 为 3；2000037 吕布：2 在 81/86/89/91，3 在 88）。rareId=3 只出现在 wishPoolId `10,11,13,80,88`。已加载 Lua 脚本不读取 `rareId`，其确切 UI/概率用途**未确定**。
3. **`GetWishCfgByPoolId` 的查表链**：`poolId → HeroRecruitGeneralPool 行 → 行 f44 wishConfigIdx → WishRecruitControlConfig（按 id=wishConfigIdx）→ 取 wishPool[] 中 wishId == extro.wishControl.wishId 的那一项`；player 的 `extro.wishControl` 缺失或 wishId 对不上时返回 nil（客户端判 `wishDataMissing` / 点击报 `wishCfg is nil`）。1004 的 26 行 `wishConfigIdx == poolId` 且 `wishId == 1`。
4. **`WhetherToDisplayWishPool(poolId)` 只看池行**：`poolId ~= nil` 且 `cfg:GetHeroRecruitGeneralPoolById(poolId) ~= nil` 且 `pool.wishConfigIdx ~= nil`。它**不检查** `extro.wishControl`；后者由 `GetWishCfgByPoolId`/`OnClickWishBtn2` 检查。该函数决定 `m_PanWish` 等心愿面板显隐（Menu L1712），并影响 L1307 的场景状态事件。
5. **`guaranteed`（extro）= 官方阈值 `guaranteedCount`；`beforeGua` = 当前累计心愿积分**。`GetWishGuaValue` 返回 `(min(beforeGua, guaranteed)（若已满 intoLimit 则 0）, guaranteed)`，UI 以 `Lottery_Wish_Hero_Num = "{0}/{1}"` 显示为“当前/目标”。26 池 48 个槽位的 `guaranteedCount` **全部**能在对应池 f39 规则文本中找到同名阈值（脚本 `r144_check_thresholds.py` 校验 48/48）。
6. **`intoCount`/`intoLimit`**：`GetWishConvertNum(poolId, slotId)` 返回 `(intoCount or 0, intoLimit or 100)`（`intoCount` 取 extro slot，`intoLimit` 取 config slotInfo）；`CheckWishConvertIsMax = intoLimit <= intoCount`。`intoLimit` 与规则文本“共有 2 次许愿机会”（池 330）、“有 2 次许愿机会”（池 376 两槽各 1）一致。`intoCount` 达到 `intoLimit` 后：进度面板隐藏（Menu L1249 尾部）/ `m_Pan_Bottom` 对“无 rewardId 槽位”的容忍条件（Menu L1712 第二循环）/ Popup 标记翻转。
7. **`activeRewarded`（repeated int32）存的是已领取档位的 `recruitCnt` 阈值**（不是序号）：`GetWishRewardState(poolId, index)` 做 `activeRewarded[activeRewardInfo[index].recruitCnt] == true`（`index` 为 1-based）。`activeRewardInfo[index]` = `{recruitCnt, rewardId}`。
8. **`rewardIndex` 的真实含义**：客户端 `OnClickWishReawrd` 发 2205 时传的是 `activeRewardInfo[index].recruitCnt`（48/88/148/228/40/80/120/10/20/40/5/10/20/25/50/80/20/40/80/50/100/160 等阈值），**不是 0/1-based 序号**；`GetWishRewardState` 内部的 `index` 则是 1-based 列表下标；`nextWishRewardIndex` 也是 1-based（0 表示无可领/未达成项）。
9. **领奖条件**：客户端判断 `activeRewardInfo[index].recruitCnt <= extro.recruitIndex`（`extro.recruitIndex` 是 `proto_RecruitExtroInfo` 的每池累计招募数；当前服务端以 `extroByPool.totalRecruitCnt/poolTotal` 填充）。不是用顶层 `proto_HeroRecruit.totalRecruitCnt(5)`。`wishPoolRewardIdSet` 与 `resWishVersion` 均**未被已加载 Lua 读取**（仅 IL2CPP 元数据出现），不可作为客户端状态依据。
10. **`RecruitHero_S2C(493)` 有 field 14 `wishSlotInfo`（repeated `WishSlotInfo{1:slotId,2:rewardId}`）**，是心愿系统的一部分：`PopupBox_HeroLotteryShowReward`（L612-724）读取 `netInfo.wishSlotInfo` 做“许愿目标/进度/必得标记”；`ListItem_HeroLotteryShowRewardCell` 的 `InitHero/InitSkill` 调 `HeroLotteryUtil.CheckIfIsWish(lotteryId, heroId/nil, skillId/nil, wishSlotInfo)` 决定奖励卡是否显示“心愿英雄/心愿技能”框。**当前 `server/hero_recruit.py` 构建 493 时未写 field 14**（只读观察），建议补：本批招募中每完成/触发一个心愿位，追加 `{slotId, rewardId=该位所选目标 rewardId}`。
11. **心愿保底运作（据 f39 规则 + 字段语义）**：每抽 +1 积分（“一次高级招募视作 5 点积分”），积分逐步提升命中概率；当某未完成槽位 `beforeGua >= guaranteed` 后，**下一抽必得**该槽位所选目标；提前抽到目标同样视为完成（`isFinishWish=true`、`intoCount+1`、`finishWishReward=目标 rewardId`）；完成后仍可抽但不加积分；未完成前可随时切换目标。多槽位时每槽独立计分/阈值（100/200、25/50、50/200/100 等）。9 个赛季类池有“进入下赛季清空积分/每赛季 2 英雄/每英雄全赛季 1 次”的跨赛季规则（本次不实现）。
12. **`isFinishWish` 未被已加载 Lua 读取**、`addTimeSec` 未被已加载 Lua 读取；`finishWishReward` 仅被 `PopupBox`/`CheckIfIsWish` 作为“目标 rewardId 的兜底来源”读取。官方是否在完成时清空 `slots[].rewardId` 无法从现有数据确定；保留 `rewardId` 并写 `finishWishReward` 可同时满足两处客户端逻辑（当前服务端做法）。

---

## 1. 奖励包解析（RewardConfData）

### 1.1 表结构（来自 APK `ResReward.pb`）

`analysis/r144_desc.py` 解析 `assets/res/main/protobuf/cfg/pb/ResReward.pb` 得到：

- `RewardConf`（表 `table_RewardConfData` 行）：`1 id`、`2 minNum`、`3 maxNum`、`4 numWeight`（repeated int32）、`5 item`（repeated `RewardItem`）、`6 customizedOrder`（bool）、`12 chooseNum`。
- `RewardItem`：`1 id`、`2 num`、`3 relativeWeight`、`4 absoluteProbability`（double）、`5 expire`(int64)、`6 effect`、`7 sortIndex`、`8 openMileStone`、`9 isKeyItem`、`10 isDuplicateForbidden`、`11 lootGroupId`。

依据该 schema 解码原始行（`pbin_rows` 对 double/嵌套 bytes 需二次解析，脚本 `r144_build_data.py`/`r144_cand_decode.py`）：

| rewardId | 表/行(0-based) | 原始关键字段 | 解码结果 |
|---|---|---|---|
| 2300222 | `analysis/decrypted_pbin/RewardConfData_15.pbin` #168 | `{1:2300222,2:1,3:1,5:{1:30092,2:1,3:10000,6:0},6:1}` | 30092×1 |
| 2300223 | 同上 #169 | `{1:2300223,2:1,3:1,5:{1:30092,2:3,3:10000,6:0},6:1}` | 30092×3 |
| 2300224 | 同上 #170 | `{1:2300224,2:1,3:1,5:{1:30092,2:5,3:10000,6:0},6:1}` | 30092×5 |
| 2300311 | 同上 #225 | `{1:2300311,2:1,3:1,5:{1:7003,2:100,3:10000},6:1}` | 7003×100 |
| 2300312 | 同上 #226 | `{1:2300312,2:1,3:1,5:{1:7003,2:100,3:10000},6:1}` | 7003×100 |
| 2300313 | 同上 #227 | `{1:2300313,2:1,3:1,5:{1:7003,2:200,3:10000},6:1}` | 7003×200 |
| 2300326 | 同上 #240 | `{1:2300326,2:1,3:1,5:{1:7003,2:100,3:10000},6:1}` | 7003×100 |
| 2300327 | 同上 #241 | `{1:2300327,2:1,3:1,5:{1:7003,2:100,3:10000},6:1}` | 7003×100 |
| 2300328 | 同上 #242 | `{1:2300328,2:1,3:1,5:{1:7003,2:100,3:10000},6:1}` | 7003×100 |
| 2500285 | `analysis/decrypted_pbin/RewardConfData_17.pbin` #283 | `{1:2500285,5:08 8b c9 02 10 01 21 000000000000f03f}` | 42123×1（field4 double=1.0） |

- 2300222/223/224/311-313/326-328 的 `minNum=maxNum=1`、`customizedOrder=1`、每行仅 1 个 `RewardItem`，`relativeWeight=10000` 是唯一物品的权重 → **实际必得该物品 × num，无随机性**；未使用 `numWeight`/`chooseNum`。
- 2500285 行缺省 min/max/numWeight/chooseNum，单个 item 且 `absoluteProbability=1.0`（double 位模式 `0x3ff0000000000000`）→ **必得单个 42123×1**。
- 已核对 `analysis/base1004/RewardConfData_3.pbin/_7.pbin`、`analysis/story1004/RewardConfData_3_merge.pbin` 等其它表：10 个 rewardId 都不在其中，只命中上述 `_15` 与 `_17`（`r144_scan_rewards.py` 全表扫描；两文件也存在于 `analysis/decrypted_pbin`）。
- 物品名称来自 `ItemConfData.pbin` 的 `24`（display/src desc）与 `10/12/13`；`7003` 使用 `TE_` 文本键：`TextClientzh_CN.pbin` 中 `TE_11190599=帝国币`、`TE_11190598=1帝国币`、`TE_11190600=使用后获得帝国币`；`30092`/`42123` 的字段直接是中文。

### 1.2 物品明细

| itemId | 名称 | ItemConf type/subType/quality | 说明（ItemConf 13=desc） |
|---|---|---|---|
| 30092 | 限时卡池招募券 | type=118 quality=5 | 可以在荣耀之路解锁的限时招募卡池和英雄集结卡池中使用，跨赛季保留。 |
| 7003 | 帝国币（typeTxt=帝国币，显示名=1帝国币） | type=19 subType=15 quality=4 | 使用后获得帝国币 |
| 42123 | 30天祥云祈愿头像框 | type=91 subType=10052 quality=4 | 恭祝领主大人达成心愿！（如已拥有非限时的该装扮，自动转化为帝国币） |

> 注：2500285 是档位 228 的奖励，官方只给 322/326 两个“周年心愿/开拓心愿”池使用；它不是英雄/技能，是 30 天头像框（ ItemConf type=91 装扮类）。`30092` 的 ItemConf 名称直接为“限时卡池招募券”（并非“英雄招募券”）。

### 1.3 档位奖励 → 池/阈值 分布

见文末【表 A】。要点：
- `2300222/223/224`（招募券 ×1/3/5）：池 319（48/88/148）、322、326（48/88/148/228 中的前三档）、330（40/80/120）、368（25/50/80）。
- `2500285`（头像框）：仅 322、326 的第 4 档 228。
- `2300311/312/313`（帝国币 100/100/200）：345/351/361/367/373/376/377/385/433/451/456/463/478/481/549。
- `2300326/327/328`（帝国币 100/100/100，**注意 326-328 全是 100，并非 100/100/200**）：334/428/439/494/534/539。

---

## 2. WishSelect 候选解析

### 2.1 表结构与数据概况

`analysis/story1004/WishSelectPoolConfig_replace.pbin`，表头 `table_WishSelectPoolConfig`，27 行；schema（ResHero.pb）：

- `WishSelectPoolConfig {1 wishPoolId, 2 repeated WishSelectSinglePoolConfig rewardInfo}`
- `WishSelectSinglePoolConfig {2 rewardId, 3 typeId, 4 rareId, 5 needRedDot(bool)}`（字段 1 未定义/保留；pbin 实际行中也没有字段 1/5）

27 个 wishPoolId：`10,11,12,13,26,27,32,36,37,48,49,56,57,64,65,70,71,80,81,82,86,87,88,89,90,91,92`；其中 **11 未被 1004 的 26 个心愿池引用**（它含 3 个技能候选：2020072 弱点进攻、2020005 怒火猛攻、2020159 沸腾战吼，均 typeId=2/rareId=3；可能供 story-65535 其他池使用）。26 池实际用到 `10,12,13,26,27,32,36,37,48,49,56,57,64,65,70,71,80,81,82,86,87,88,89,90,91,92`（共 26 个 wishPoolId；`11` 不用）。

83 个唯一候选 rewardId：71 个英雄（2000xxx）+12 个技能（2020xxx）。全部在 `RewardConfData_12.pbin` 找到 reward 行（#0.. 全表 576 行），每行单物品；`rewardId → itemId`：

- 英雄：`2000xxx` → item `1000 + heroId`；如 `2000058 → 1058 → 廉颇`（ItemConf `subType=58`, `type=72`）；`2000040 → 1040 → 孙尚香`；`2000048 → 1048 → 李广`；`2000053 → 1053 → 张飞`；`2000052 → 1052 → 芈月`。即 heroId = ItemConf `subType` = `rewardId - 2000000`。
- 技能：`2020xxx` → item `20000 + (rewardId - 2020000)`；如 `2020072 → 20072 → 弱点进攻`（`subType=200072`, `type=70`）；`2020012 → 20012 → 沉默誓言`。ItemConf `subType=200072`（=200000+72）是技能配置 ID，**不是** 72；不要把 `rewardId-2020000` 直接当技能 ID 用。
- 因此 **`rewardId` 与目标 ID 的可靠转换方式**与 `RecruitCommonRewardToId`（HeroLotteryUtil L211）一致：`rewardId → RewardConfData_12 行 → itemId → ItemConf.subType`（英雄得 heroId；技能得技能配置 ID 2000xx/200xxx 形式）。英雄恰好满足 `rewardId-2000000==heroId`，技能不满足。
- ItemConf 中所有候选物品 `quality=17` 都是 5（金），所以 **quality 不能解释 rareId=2/3**。

### 2.2 typeId / rareId 语义核实

- **typeId = 1 → 英雄、typeId = 2 → 技能**：83 个候选中 typeId=1 的 71 个其 ItemConf type=72（`IT_Hero`），typeId=2 的 12 个其 ItemConf type=70（`IT_HeroSkillItem`）；0 例外。对照 `HeroLotteryUtil`：
  - `CheckIfIsWishByItemId`（L392-401）用 `IT_Hero` / `IT_HeroSkillItem` 分派到 `CheckIfIsWish(poolId, heroId, nil, ...)` / `(poolId, nil, skillId, ...)`；`RecruitCommonRewardToId`（L211 起，名称据调用点）把 rewardId 转为 `(heroId, skillId)` 二元组（英雄→`(item.subType, nil)`，技能→`(nil, item.subType)`）。
  - `HeroLotteryUtil` L335 起用 `GetWishSelectPoolConfigByWishPoolId` 取候选，并按 typeId 调用 `SetTextKey('Lottery_Wish_Hero'/'Lottery_Wish_Skill')`（TextClient：`心愿英雄`/`心愿技能`）——typeId 1/2 就是英雄/技能类别。
- **rareId 不是固有稀有度**：同一 rewardId 在不同池可取 2 或 3：
  - 2000053 张飞：12/26/36/48/56/64/70/81/86/89/91 → rareId 2；88 → rareId 3；
  - 2000037 吕布：81/86/89/91 → 2；88 → 3；
  - 2000083 孙权：26/56/64/70/81/86/89/91 → 2；80 → 3；
  - 2000088 荆轲：26/56/64/70/81/86/89/91 → 2；88 → 3；等等。
  - rareId=3 只出现在 wishPoolId `10,11,13,80,88`（10/13/80/88 为英雄池，11 为未引用的技能池）；其余 wishPoolId 全为 2。rareId=3 的候选并不全是一种“固有品质”（张飞、吕布等既有 2 也有 3）。
  - 已加载 Lua 脚本的常量/引用中**没有** `rareId`（`rareId` 字符串只在 IL2CPP 元数据 `0x4f14d4ad0f8` 出现 1 次；`needRedDot` 在 arena 出现 0 次；27 行配置里字段 5 全部缺省）。因此 rareId 的具体用途（展示档位/概率档位/选愿页排序等）**未确定**；只能确定它是“每池每候选的档位标记”，不是英雄/技能固有稀有度。
- `needRedDot`：全 27 行未配置（无字段 5），Lua 无引用 → 可忽略。

### 2.3 逐 wishPoolId 候选与全映射

见文末【表 C】（wishPoolId → 候选 rewardId:名称(typeId/rareId)）与【表 D】（rewardId → itemId/名称/类别/rareId/ItemType/出现池）。要点摘录（英雄池）：
- 10（3）：廉颇 2000058、孙尚香 2000040、李广 2000048（rare3）
- 12（2）：张飞 2000053、芈月 2000052（rare2）
- 13（22）：曹操 2000018、李广、鬼谷子 2000054、廉颇、夏侯惇 2000068、李靖 2000082、孙尚香、李牧 2000086、勾践 2000090、SP花木兰 2000096、程咬金 2000097、项楚 2000007、萨拉丁 2000012、列奥尼达 2000013、孙武 2000014、汉尼拔 2000023、穆桂英 2000025、兰陵王 2000027、白起 2000029、诸葛亮 2000033、屋大维 2000034、韩信 2000035（全 rare3）
- 26（6）：芈月、张飞、张良 2000059、黄忠 2000081、孙权 2000083、荆轲 2000088
- 27（25）：曹操、李广、鬼谷子、廉颇、夏侯惇、李靖、孙尚香、李牧、勾践、SP花木兰、程咬金、项楚、萨拉丁、列奥尼达、孙武、汉尼拔、穆桂英、兰陵王、白起、诸葛亮、屋大维、韩信、钟无艳 2000101、夫差 2000100、狄仁杰 2000111
- 32（9 技能）：沉默誓言 2020012、孤注一掷 2020022、狂怒血脉 2020023、胜利军规 2020029、敏锐洞察 2020046、胜利的代价 2020064、侵蚀之焰 2020073、波澜攻势 2020079、伏虎定邦 2020201
- 36（3）：芈月、张飞、黄忠；37（23）：同 27 但去掉 2000100/2000111，加钟无艳；48（3）：芈月、张飞、黄忠；49（24）：同 49 列表见【表 C】；56/64/70（8）：芈月、张飞、张良、黄忠、孙权、荆轲、SP关羽 2000070、上官婉儿 2000084
- 57/65/71（26）：同 27 + 王翦 2000072；80（6, rare3）：孙权、上官婉儿、小乔 2000089、张辽 2000099、孙策 2000109、大乔 2000095；81（14）：前 8 + 吕布 2000037、平阳昭公主 2000067、大乔、小乔、张辽、孙策
- 82（27）：同 27 + 王翦 + 貂蝉 2000038；86（16）：同 81 + SP吕布 2000112、陆逊 2000154；87（31）：同 82 + 卫子夫 2000114、薛仁贵 2000120、卓文君 2000129、太平公主 2000156；88（6, rare3）：荆轲、张飞、黄忠、SP关羽、吕布、张良
- 89（23）：同 86 + 张角 2000186、公孙昔 2000183、奢香夫人 2000163、卫青 2000162、扁鹊 2000155、甄姬 2000135、姬发 2000160；90（8）：嬴政 2000079、刘彻 2000094、刘备 2000087、李世民 2000108、刘邦 2000117、观星·诸葛亮 2000126、霍去病 2000153、周瑜 2000065
- 91（28）：含吕布、李白 2000039、芈月、张飞、张良、平阳昭公主、SP关羽、黄忠、孙权、上官婉儿、SP孙武 2000085、荆轲、小乔、大乔、张辽、孙策、SP吕布、甄姬、陆逊、扁鹊、卫青、奢香夫人、公孙昔、姬发、张角、马超 2000045、SP赵云 2000057、美人·虞姬 2000188
- 92（35）：同 87 + 太史慈 2000168、谢道韫 2000184、郑和 2000189、马云禄 2000303

> 完整列表务必以【表 C】为准（此处为便于速览的摘录，尤其 49/57/65/71/87/91/92 等长列表）。

### 2.4 池 → 槽 → wishPoolId → 候选

见文末【表 B】。关键结构：
- 单槽池：319(g160/wp10)、330(g60/wp32/lim2)、368(g100/wp80)、377(g50/wp88)、549(g100/wp91)。
- 双槽池：多数为 slot1(g25/wp27 或 wp57/82/87/92, lim1) + slot2(g50/wp26 或 wp56/81/86/91, lim1)；322/326 为 slot1(g100/wp13)+slot2(g200/wp12)；334(g50/wp37)+(g100/wp36)；376(g90/wp88)+(g180/wp88)（同候选池，两次许愿）；428(g50/wp49)+(g100/wp48)；478(g12/wp82)+(g25/wp81)。
- 三槽池：539 slot1(g50/wp89) + slot2(g200/wp90) + slot3(g100/wp89)。
- 26 池 `wishId` 全为 1、`zoneInfo` 全为 `"0"`、`slotCount = len(slotInfo)`（1/2/3）；`activeRewardInfo` 按 recruitCnt 升序（539 之外基本升序；539 为 20/40/80）。所有 `f44 wishConfigIdx == poolId`。

> 交叉验证：池 539 的 3 个槽共 3 个英雄列表（slot1/slot3 均用 wp89 的 23 位英雄列表，slot2 用 wp90 的 8 位），规则文本“分别从三个英雄列表中各选一个…积分达到 50 与 100 与 200”；池 376 “有 2 次许愿机会…达到 90 获得第一位…达到 180 获得第二位”对应两个槽各 intoLimit=1、g90/g180。

---

## 3. Lua 语义（核心）

### 3.0 HeroLotteryUtil 函数地址/行号（mem23）

| 行号(proto linedefined) | 地址 | 结论函数 | 依据 |
|---|---|---|---|
| 184-194 | `0x4f14ca66a00` | `GetHeroLotteryExtroInfoByPoolId(poolId)` | 遍历 `extroInfo`，返回 `v.poolId == poolId` 的条目；找不到返回 nil |
| 197-208 | `0x4f14ca66b00` | `WhetherToDisplayWishPool(poolId)` | `poolId~=nil` 且 `cfg:GetHeroRecruitGeneralPoolById(poolId)` 存在且其 `wishConfigIdx ~= nil` |
| 211-232 | `0x4f14ca66b80` | `RecruitCommonRewardToId(rewardId)`（按调用点对应） | `GetHeroRecruitGeneralConfigByPackageId(rewardId).itemId → GetItemConfDataById → (heroId, skillId)` |
| 236-253 | `0x4f14ca66c00` | `GetWishCfgByPoolId(poolId)` | poolId→pool.wishConfigIdx→GetWishRecruitControlConfigById→wishPool[] 中 wishId==extro.wishControl.wishId |
| 256-282 | `0x4f14ca66c80` | `GetWishConvertNum(poolId, slotId)` | 返回 `(intoCount or 0, intoLimit or 100)` |
| 285-289 | `0x4f14ca66e00` | `CheckWishConvertIsMax(poolId, slotId)` | `GetWishConvertNum` 两返回值比较：`intoLimit <= intoCount` |
| 292-316 | `0x4f14ca66e80` | `GetWishGuaValue(poolId, slotId)` | 返回 `(min(beforeGua, guaranteed)（满 intoLimit 时 0）, guaranteed)` |
| 319-331 | `0x4f14ca66f80` | `GetWishRewardState(poolId, index)` | `activeRewarded[activeRewardInfo[index].recruitCnt] == true` |
| 335-346 | `0x4f14ca67100` | 候选列表文案辅助 | `GetWishSelectPoolConfigByWishPoolId` + `RecruitCommonRewardToId` + SetTextKey(`Lottery_Wish_Hero/Skill`) |
| 350-388 | `0x4f14ca67180` | `CheckIfIsWish(poolId, heroId, skillId, [slots], [slotId])` | 遍历 slots（缺省=extro.wishControl.slots）；rewardId→(heroId,skillId) 匹配；也匹配 `finishWishReward` |
| 392-401 | `0x4f14ca67200` | `CheckIfIsWishByItemId(poolId, itemId, [wishSlotInfo], [slotId])` | 按 ItemConf.type 分派 IT_Hero/IT_HeroSkillItem → CheckIfIsWish |

对应调用点（Menu）：`WhetherToDisplayWishPool` L1307、L1712；`GetWishCfgByPoolId` L607、L1712；`GetWishConvertNum` L1712；`CheckWishConvertIsMax` L1249、L1712；`GetWishGuaValue` L503、L1249；`GetWishRewardState` L1712、L2711、L3639；`GetHeroLotteryExtroInfoByPoolId` L607、L1712、L2711、L3639；`CheckIfIsWish*` 在 ListItem_HeroLotteryShowRewardCell（L92-178 的 InitSkill）与 PopupBox。

### 3.1 `WhetherToDisplayWishPool`（L197-208）

反汇编（修正 JMP 后）：
```
0  EQK  R0 == nil k=0 ; if nil -> 2 LOADFALSE -> 3 RETURN1
4  R1 = mgr; 5 R1 = R1.cfg; 6 R1 = R1:GetHeroRecruitGeneralPoolById(R0)
9  TEST R1 k=0 ; 假 -> 16 LOADFALSE
11 R2 = R1.wishConfigIdx
12 TEST R2 k=0 ; 真 -> 14 LOADTRUE
15 RETURN1 R2
```
→ `return poolId ~= nil and mgr.cfg:GetHeroRecruitGeneralPoolById(poolId) ~= nil and pool.wishConfigIdx ~= nil`。
**不检查 wishControl**。客户端 `Menu L1712` 开头把它作为 `m_PanWish/m_PanWish3D/m_Pan_Bottom/m_NamePan` 显隐的总开关；为 false 时直接隐藏并返回。`L1307` 用它计算 `SetHeroLotterSceneState` 事件参数。因此“心愿面板/页签”要出现：①`HeroRecruitGeneralPool` 对应行必须带 f44 `wishConfigIdx`（且 DataCtrl 配置校验要求 f45-f48 `wishBgId*` 非 nil，见 §4）；②服务端必须让该池进入下发的池列表；③`extro.wishControl` 存在且 `wishId` 匹配（否则虽显示面板，数据缺失/按钮失败）。

### 3.2 `GetHeroLotteryExtroInfoByPoolId`（L184-194）

```
R2 = mgr.userAttr:query().heroInfo.heroRecruit.extroInfo
for k,v in pairs_safe(extroInfo) do if v.poolId == poolId then return v end end
return nil
```
`extroInfo` 是 `proto_HeroRecruit` field 26 repeated `proto_RecruitExtroInfo`；每个 pool 一条，`poolId` 字段用于匹配。服务端必须为 26 个心愿池（至少玩家打开/抽到的池）提供 extro 条目；否则 `GetWishCfgByPoolId` 返回 nil、`OnClickWishBtn2` 报 `wish data is nil`。

### 3.3 `GetWishCfgByPoolId`（L236-253）与 `wishId`

```
if not WhetherToDisplayWishPool(poolId) then return nil end
local pool = mgr.cfg:GetHeroRecruitGeneralPoolById(poolId)
local ctrl = mgr.cfg:GetWishRecruitControlConfigById(pool.wishConfigIdx)
local extro = HeroLotteryUtil.GetHeroLotteryExtroInfoByPoolId(poolId)
if extro and extro.wishControl then
  for _, wishPool in pairs_safe(ctrl.wishPool) do
    if wishPool.wishId == extro.wishControl.wishId then return wishPool end
  end
end
return nil
```
（关键指令：L236 0-17 取 pool/ctrl；22-26 `TEST extro.wishControl`，假则 40 LOADNIL；31-34 比较 `wishPool.wishId == extro.wishControl.wishId`，相等 36 RETURN 该 wishPool。）
- **按 poolId 查，不是直接按 wishConfigIdx 查**：先 `GetHeroRecruitGeneralPoolById(poolId)` 取行的 `f44 wishConfigIdx`，再 `GetWishRecruitControlConfigById(wishConfigIdx)`；对 1004 这 26 行 `f44 == poolId`，所以两种说法在数据上等价，但代码路径是 `poolId → wishConfigIdx`。若服务端/热更把 `f44` 设成别的值，客户端仍按 `f44` 查控制配置。
- `wishId` 是 **WishRecruitControlConfig 行内 wishPool[] 的变体 ID**，不是 poolId、不是 wishConfigIdx。1004 26 行每行只有 1 个 `wishPool`，`wishId=1`、`zoneInfo="0"`。65535 表存在一行多 wishPool 的样例：`s65535_WishRecruitControlConfig_replace.pbin` row `5201` 含 `{wishId:1, zoneInfo:"0", slotCount:2, ...}` 与 `{wishId:2, zoneInfo:"200", slotCount:1, ...}`；正好解释 `extro.wishControl.wishId` 的用途（按玩家的 wish 变体/zone 选当前生效的配置）。对 1004：服务端必须下发 `extro.wishControl.wishId = 1`，否则 `GetWishCfgByPoolId` 遍历不到匹配项返回 nil（客户端报 `wishCfg is nil`，L607；L1712 判 `wishDataMissing`）。
- `zoneInfo` 未被已加载 Lua 读取；可忽略。

### 3.4 `GetWishConvertNum` / `CheckWishConvertIsMax` / `intoLimit` / `intoCount`

`GetWishConvertNum(poolId, slotId)`（L256-282）：
```
local extro = GetHeroLotteryExtroInfoByPoolId(poolId)
local wc = extro and extro.wishControl
local r4, r5 = 0, 100
local wishCfg = GetWishCfgByPoolId(poolId)
local slotCfg = wishCfg and wishCfg.slotInfo[slotId]
if slotCfg then r5 = slotCfg.intoLimit end
local slot = wc and wc.slots[slotId]
if slot then r4 = slot.intoCount or 0 end
return r4 or 0, r5
```
- 入参 `slotId` 直接作为 Lua 表下标同时索引 `wishCfg.slotInfo` 与 `wc.slots`（1-based 数组；1004 各槽 `slotId=1..N` 连续且按序）。**服务端必须按 slotId 升序、从 1 开始连续、完整下发每个槽**，否则索引错位/取不到。
- 默认值：`intoCount` 缺省 0；`intoLimit` 缺省 **100**（config 缺字段时）。
- `CheckWishConvertIsMax`（L285-289）：`GetWishConvertNum` 返回 R2=intoCount、R3=intoLimit；`LE R3,R2 k=1`，true→JMP 到 8 LOADTRUE；即 **`intoLimit <= intoCount`** 为 true（已满/达到上限）。
- `intoLimit` 语义：官方 config 的“每个槽可完成/许愿次数上限”。池 330 `intoLimit=2` 对应规则“共有 2 次许愿机会”；池 376 两个槽各 `intoLimit=1` 但规则“有 2 次许愿机会/达到 90 第一位、180 第二位”；其余池槽 `intoLimit=1`。`intoCount` 在每次“许愿完成”时 +1（见 §3.11 规则“获得许愿英雄后视为许愿完成”）。当 `intoCount >= intoLimit` 后：Menu L1249 尾部 `m_Pan_WishValue1..` 的 `SetVisible(not CheckWishConvertIsMax)`；Menu L1712 第二循环仅对“已满上限”的槽容忍 `rewardId` 缺省；Popup L245-267 翻转 `m_PicFinish`/`m_PicAccomp`/`m_WishBtn`/`m_PicFrame`。`intoCount`/`intoLimit` 官方精确状态机无官方抓包，只能据此强推断；当前自建实现（完成即 intoCount+1、达到上限禁止再选/重开）与所有客户端判断自洽。

### 3.5 `GetWishGuaValue`（L292-316）与 `beforeGua`/`guaranteed`

反汇编要点：
```
if not (wc and wc.slots[slotId]) then return 0, 0 end
r4 = wc.slots[slotId].beforeGua or 0
r5 = wc.slots[slotId].guaranteed or 0
r4 = math.min(r4, r5)
if CheckWishConvertIsMax(poolId, slotId) then r4 = 0 end
return r4, r5
```
- 返回 `(当前进度, 目标阈值)`；`guaranteed` 即 config `guaranteedCount`（见 §0 第 5 点：48/48 槽位阈值与 f39 文本数值一致）。
- 客户端用法：Menu L1249 给 `wishItem:InitData(..., GetWishGuaValue 两返回值 ...)` 再用 `Lottery_Wish_Hero_Num="{0}/{1}"` `SetDataNumber(0, cur)`、`(1, target)`；Menu L503 进度条动画同样取两返回值；Popup L269-298 取 `(R25,R26)` 并 `ShowWishProgressAni(i, R25, R26)`。若服务端不填 `guaranteed`，客户端会显示 `0/0`；不填 `beforeGua` 为 0。
- `beforeGua` 的语义由 f39 规则文本确认：每招募一次 +1 心愿积分、高级招募视作 5 点；积分达到 `guaranteedCount` 后“**下抽**必得”（即该抽结算后积分到阈值，下一抽强制命中）。**注意是“达到阈值后的下一抽”**：当前 `beforeGua` 可等于 `guaranteed`（`min` 显示满格），此时下一抽强制给目标。
- `guaCntFluctuation`（config slotInfo 字段 5）：1004 的 26 行全部未配置（无字段 5）；65535 中可能存在。其语义（保底计数随机浮动？）**未确定**，本 26 池无需处理。

### 3.6 `GetWishRewardState`、`activeRewarded`、`rewardIndex`、领奖流程、`nextWishRewardIndex`

**`GetWishRewardState(poolId, index)`（L319-331）**：
```
local extro = GetHeroLotteryExtroInfoByPoolId(poolId)
if not extro then return false end
local wc = extro.wishControl
if not wc then return false end
local ar = wc.activeRewarded
if not ar then return false end   -- 实际指令: 11-12 判 activeRewarded 真值
local wishCfg = GetWishCfgByPoolId(poolId)
local cnt = wishCfg.activeRewardInfo[index].recruitCnt   -- index 1-based
return ar[cnt] == true
```
关键指令：GETTABLE `activeRewardInfo[index]` (19-20)、取 `.recruitCnt` (20)、`activeRewarded[recruitCnt]` (21-22)、`EQK ... K[True]` (23-26)。`proto_WishRecruitInfo.activeRewarded` 是 `repeated int32`（field 3），而 Lua 以 `activeRewarded[recruitCnt] == true` 访问 → C# 桥接层把它呈现为按阈值索引的集合/布尔表；**服务端只需发送已领取档位的 recruitCnt 阈值列表**（升序/去重）。空/缺省时返回 false。

**`rewardIndex`/领奖流程**：
- `Menu L3623-3633`（奖励列表项点击）：`idx = self:GetIndex()+1`（竖屏）或 `#activeRewardInfo - (GetIndex()+1) + 1`（横屏，即倒序）；调用 `ui:OnClickWishReawrd(idx)`。→ 列表下标 **1-based**。
- `Menu L2711-2731` 方法体（`OnClickWishReawrd(self, index)`）：
  ```
  info = self.wishCfg.activeRewardInfo[index]
  if HeroLotteryUtil.GetWishRewardState(self.showCfg.id, index) then
      UIUtil.ShowCommonListByRewardID(info.rewardId)         -- 已领：查看奖励
  else
      extro = GetHeroLotteryExtroInfoByPoolId(self.showCfg.id)
      if info.recruitCnt <= extro.recruitIndex then
          local ok = mgr.herolottery.Net:RequestGetWishRecruitActiveReward(self.showCfg.id, info.recruitCnt)
          if ok then self:RefreshUI() end
          return
      end
      UIUtil.ShowCommonListByRewardID(info.rewardId)         -- 未达标：预览
  end
  ```
  证据：L2711 23 `LE R6(recruitCnt), R5(recruitIndex) k=0`（true→跳过 JMP 24 进入 25-32 请求；false→JMP 24→38 UIUtil 预览）；31 `R8 = info.recruitCnt`；32 `CALL RequestGetWishRecruitActiveReward(poolId, R8)`；33-36 成功→RefreshUI。
- `HeroLotteryNet L176-193`：`Req_GetWishRecruitActiveReward_A2S(poolId, rewardIndex)` 组包 `{poolId=..., rewardIndex=...}` 调 `mgr.net.game:Req_GetWishRecruitActiveReward_A2S`，返回 `errorCode==0`；收到回包 `resp.items[1]` 后 `UIUtil.ShowGetItem2List(resp.items[1])`。因此 **2205 的 field 2 `rewardIndex` 实际收到的是 `recruitCnt` 阈值**（48/88/148/228/40/80/120/10/20/40/5/10/20/25/50/80/20/40/80/50/100/160），而非 0/1-based 序号。服务端应按 `recruitCnt` 匹配档位；兼容 1-based 下标可选（本服务端实现已兼容）。
- 2206 S2C 为 `{1: repeated ItemArray items}`；客户端取 `items[1]` 交给 `ShowGetItem2List`，服务端应发 `field 1 = ItemArray{1: repeated ItemInfo{1:itemId,2:num}}`。当前 `game_logic.py` 2205 分支用 `_mail_reward_info(granted)` 组 body，符合该形状（`_mail_reward_info` = `proto_ItemArray{1:items,2:time}`）。
- **领奖条件总结**：客户端/服务端都应以 **`extro.recruitIndex >= activeRewardInfo[index].recruitCnt`** 为准；`extro.recruitIndex` 是每池累计招募次数（不是顶层 field 5 `totalRecruitCnt`）。当前服务端 `extro.recruitIndex = extroByPool.totalRecruitCnt`、`claim` 用 `total_recruit_count` 判定，方向正确；需确保每次招募后该 per-pool 计数已 +count（已在 hero_recruit L1179-1251 更新）。
- 重复领：`activeRewarded` 已含该阈值时，客户端按钮不显示可领（GetWishRewardState=true）；服务端应拒绝重复（当前已做）。

**`nextWishRewardIndex`（Menu L1712 `RefreshWishInfo`，指令 356-403）**：
- `nextWishRewardIndex` 是 Menu 的字段（`SETFIELD self.nextWishRewardIndex`，K[50]），初值 0；计算逻辑：
  1. `activeRewardInfo = wishCfg.activeRewardInfo`；`current = math.min(lastTier.recruitCnt, extro.recruitIndex or 0)`（先取最后一档阈值为上界）；
  2. `for index, tier in pairs_safe(activeRewardInfo)`：
     - 若 `current < tier.recruitCnt`（未达该档阈值）→ `nextWishRewardIndex = index`，选中该 tier，break；
     - 否则若 `not GetWishRewardState(showCfg.id, index)`（已达阈值但未领）→ `nextWishRewardIndex = index`，选中该 tier，break；
     - 否则继续（已领）。
  3. 之后 `activeRewardInfo[self.nextWishRewardIndex].recruitCnt` 显示到底部 `m_LabNumber1`，并 `GetWishRewardState(showCfg.id, nextWishRewardIndex)` 控制 `m_PicReceive` 显示；计算进度条 `R15 = min(1, ...)`。
  4. 若全部已领/无未达项 → `nextWishRewardIndex` 保持 0（客户端未在此分支保护 `activeRewardInfo[0]`，正常数据下至少应存在未领项）。
- `Menu L395-397` 是底部领奖按钮回调闭包：`function() self:OnClickWishReawrd(self.nextWishRewardIndex) end`（UV0=self；`GETUPVAL R0; SELF R0=R0:OnClickWishReawrd; GETTABUP R2=self.nextWishRewardIndex; CALL`）。所以 L395 不“计算” nextWishRewardIndex；计算在 L1712，L395 只读取它并转调 L2711 方法（`nextWishRewardIndex` 为 1-based；0 表示无）。
- 列表项显示（L3639-3701）：`m_LabNumber = tostring(info.recruitCnt)`；`m_PicReceive:SetVisible(GetWishRewardState(poolId, idx))`；`m_eff_getreward_remind:SetVisible(false)`；若未领且 `info.recruitCnt <= extro.recruitIndex` → `m_eff_getreward_remind:SetVisible(true)`（红点）；进度条按 `recruitIndex` 在相邻档位阈值间插值、`0.8`（横屏）等 UI 细节。

### 3.7 槽位字段在 UI 刷新中的用法（Menu L1712 / L1249 / L3639）

`RefreshWishInfo`（L1712-1989，726 指令）前半段：
1. `display = WhetherToDisplayWishPool(showCfg.id)`；设置 `m_PanWish/m_PanWish3D/m_Pan_Bottom/m_NamePan` 显隐（`m_NamePan` 可见性 = not display）。false → 直接结束。
2. `wishCfg = GetWishCfgByPoolId(showCfg.id)` 存 `self.wishCfg`；`self.wishInfo = nil`；
3. `extro = GetHeroLotteryExtroInfoByPoolId(showCfg.id)`；若 `extro == nil` → `self.wishDataMissing = true` 并 return（**服务端不发 extro 会导致整块心愿面板数据缺失**）。
4. `self.wishInfo = extro.wishControl`；然后两个循环遍历 `pairs_safe(wishInfo.slots)`：
   - 循环1（63-81）：`intoCount, intoLimit = GetWishConvertNum(poolId, key)`；`R4 = true` if `slot.rewardId > 0` 或（rewardId 缺省/≤0 时）`intoCount > 0`；否则继续。R4=`hasWishData`（已选过心愿或已有完成记录）。
   - 循环2（82-105）：`CheckWishConvertIsMax(poolId,key)`；若 `slot.rewardId` 为 nil 或 0：仅当 `CheckWishConvertIsMax` 为 true 才继续，否则 `R5=false`。即 **无 rewardId 的槽位必须已满上限，否则 m_Pan_Bottom 隐藏**（“还有槽位未选心愿”→ 底部领奖/进度面板不显示）。
5. `m_Pan_Bottom:SetVisible(R5)`；若 `R4` 为真（已选/已抽过心愿）→ 跳过“新手引导”设置；否则 `showWishGuide[showCfg.id] = not showCfg.isSkipWishPoolId`。然后按 `showWishGuide`/`showCfg.isSkipWishPoolId` 调整背景图 alpha、按钮/`m_PanStart_P2` 显隐；`TblUtil.GetTableLength(wishCfg.slotInfo)` 与 `ctrlData.wishDataMissing` 等参与状态。
6. 后半段：遍历 `wishCfg.slotInfo` 调用 `RefreshWishItem(i)`（L1249），再计算 `nextWishRewardIndex`、`GetWishRewardState`、`m_PicReceive`、`m_ListWishBox`、`showWishDetail`、`m_eff_getreward_remind_1` 等（指令 208-725；`m_ListWishBox` 添加 `showWishList` 档位项；`m_ListWishBoxPan:SetIndex`、`SetScrollIndex` 等）。

`RefreshWishItem`（L1249-1304，每槽）：
- `slotCfg = wishCfg.slotInfo[slotId]`；若 `slotCfg` 存在且 `wishPoolId > 0` → 显示 `m_Pan_WishHeroN`/`m_Pan_WishValueN` 对应 cell（按 slotId 偏移）；否则隐藏并返回。
- `slot = wishInfo.slots[slotId]`；若存在且 `slot.rewardId` 非空且 >0 → `RecruitCommonRewardToId(slot.rewardId)` 得 `(heroId, skillId)`；否则 heroId/skillId=nil（图标隐藏）。
- 取 `GetWishGuaValue(showCfg.id, slotId)` 两返回值；调用 `wishItem:InitData(slotId, heroId, skillId, ..., slotCfg, slot, ...)`；`m_LabNumValueN:SetTextKey('Lottery_Wish_Hero_Num')` → `"{0}/{1}"`，`SetDataNumber(0, cur)`、`(1, target)`；进度条 `cur/target`、`m_eff_progress_headN`、`m_eff_wish_shape_light_fullN`；尾部 `m_Pan_WishValueN:SetVisible(not CheckWishConvertIsMax(poolId, slotId))`。→ **每槽奖励/英雄/进度均由 `slots[slotId].rewardId`、`beforeGua`、`guaranteed` 驱动**。
- 若 `slot.rewardId` 为 0（未选），该槽图标不显示、进度 0/guaranteed，但仍可显示待选面板（由 slotCfg 控制）。

`Menu L503` 进度条动画同样调 `GetWishGuaValue` 并按 `showWishProgressLastNum` 做 Lerp。`Menu L607 OnClickWishBtn2`：
```
if showCfg == nil then log return end
extro = GetHeroLotteryExtroInfoByPoolId(showCfg.id)
if extro == nil or extro.wishControl == nil then
    self.wishDataMissing = true
    log("[Menu_HeroLotteryMain_UGUI] OnClickWishBtn2 fail: wish data is nil, poolId=%s")
    return
end
wishCfg = GetWishCfgByPoolId(showCfg.id)
if wishCfg == nil then log("... wishCfg is nil ...") return end
JumpUtil.JumpToChooseWishHero(self.wishControl, self.showCfg, wishCfg, true, false)
```
→ 打开选择心愿界面的前置：`extro.wishControl` 非空 + `wishId` 匹配 → `wishCfg` 非空。注意它要求 **即使玩家尚未选过任何心愿，extro.wishControl 也必须已下发**（`wishId=1`、slots 全量 `rewardId=0`）；否则按钮只打日志不跳转。当前服务端 `build_wish_control` 已按此下发。

### 3.8 2199 / 2205 网络封装（HeroLotteryNet L162-193）

- `Req_ChooseRecruitWish_A2S(poolId, slots)`：
  ```
  req = { poolId = poolId, slots = slots }   -- NEWTABLE/SETFIELD K[0],K[1]
  result, errorCode = mgr.net.game:Req_ChooseRecruitWish_A2S(req)
  return errorCode == 0
  ```
  由调用方（未加载的 `Menu_ChooseWishHero` 等）组 `slots`（repeated `WishSlotInfo{slotId, rewardId}`）。2200 S2C 空包；客户端只判 errorCode。
- `Req_GetWishRecruitActiveReward_A2S(poolId, rewardIndex)`：
  ```
  req = { poolId = poolId, rewardIndex = rewardIndex }
  result, errorCode = mgr.net.game:Req_GetWishRecruitActiveReward_A2S(req)
  if errorCode ~= 0 then return false end
  if result.items ~= nil then UIUtil.ShowGetItem2List(result.items[1]) end
  return true
  ```
  与 §3.6 一致；`rewardIndex` 传入即 `recruitCnt`。
- 两个请求均由通用网络/属性层处理，`HeroLotteryMgr`/`HeroLotteryDataCtrl` 中无 wish 字段读取：Mgr 不出现 `wish*` 常量；DataCtrl 只在配置校验处引用 `wishConfigIdx/wishBgId*`（L410-477）并在 `CfgCheck` 要求：行有 `wishConfigIdx` 时 `wishBgId/wishBgId2/wishBgIdV/wishBgId2V` 必须非 nil，否则 log `wishBgId == nil` 并判配置失败。26 池 f45-f48 官方行均已填（18/19/20/21 等），服务端热更必须保留这 4 个字段。

### 3.9 PopupBox、493 `wishSlotInfo`、`finishWishReward`、`isFinishWish`

- 协议：`RecruitHero_S2C_Msg`（proto id 493）field 14 = `repeated WishSlotInfo wishSlotInfo`（`WishSlotInfo{1:slotId,2:rewardId}`）；field 15 = `weaponWishSlotInfo`（武器池，另一系统）。
- `PopupBox_HeroLotteryShowReward` L612-724（地址 `0x4f156236600`）：
  - `for i = 1, 2 do`（`LOADI 1/2/1; FORPREP A=3`；**只处理前 2 个 slot**，池 539 的第 3 槽不会在此弹窗显示——客户端限制）读取 `wishControl.slots[i]`，取 `R11 = slot.rewardId`（>0）否则 `slot.finishWishReward`（>0）；`R10 = netInfo.wishSlotInfo` 中 `slotId == i` 的第一项；
  - `R8 = (R11 > 0) or (R10 ~= nil)`；为 false 跳过；
  - 若 `R11 > 0` 用 `RecruitCommonRewardToId(R11)` 得 `(heroId, skillId)` 显示目标卡（`m_PicHero1..`/`m_PicSKill1..`）；否则用 `R10.rewardId` 转换（兜底）；`SetVisible` 取决于 heroId/skillId 非 nil；
  - 对 `showData` 中每个 pulled item 调 `CheckIfIsWishByItemId(lotteryId, item.itemId, netInfo.wishSlotInfo, i)` → `R22`；
  - `CheckWishConvertIsMax(lotteryId, i)` → `m_PicFinish` 可见 = maxed；`m_PicAccomp`/`m_WishBtn`/`m_PicFrame` 可见 = not maxed；`R22==false && guaranteed <= current` → `m_PicMust`/`m_eff_growup_full` 可见（“下抽必得”提示）；
  - `GetWishGuaValue(lotteryId, i)` → `(cur,target)`，首次（`wishProgressRecord[i]` 未记录）调用 `ShowWishProgressAni(i, cur, target)`。
- `ListItem_HeroLotteryShowRewardCell`（L92-178，`0x4f15623c180`）`InitSkill` 尾部（约 200-210 指令）调 `HeroLotteryUtil.CheckIfIsWish(lotteryId, nil, skillId, R7)`（`R7` 为传入的 `wishSlotInfo`）；为 true → `m_PicWishFrame`/`m_LabWish` 显示 `Lottery_Wish_Skill=心愿技能`（`InitHero` 同理 `Lottery_Wish_Hero=心愿英雄`）。
- `CheckIfIsWish`（L350-388）：若第 4 参（slots/wishSlotInfo）非 nil 则遍历它（可用第 5 参 slotId 过滤），否则遍历 `extro.wishControl.slots`；对每个 `slot.rewardId` 调 `RecruitCommonRewardToId` 得 `(heroId,skillId)`，与入参 heroId 或 skillId 匹配→true；未命中再检查 `slot.finishWishReward`（>0）同样匹配→true。
- **因此 `RecruitHero_S2C.wishSlotInfo` 是官方“本次招募触发/完成的心愿位”清单**。若服务端不发（当前 `hero_recruit.py` L1262-1297 的 493 构建无 field 14），客户端在 `CheckIfIsWish(..., nil)` 下会**回退到全部已选 slots**，导致：①心愿已完成后的后续抽到同一目标/信物仍被标成“心愿英雄/技能”（UI 残留）；②`PopupBox` 在 `slots[i].rewardId=0` 且 `finishWishReward=0` 时无法从 `wishSlotInfo.rewardId` 兜底显示目标。其余主要显示（目标卡、进度、必得提示）仍可从 extro slots 工作。
- **`finishWishReward`**：PopupBox 作为 `rewardId` 缺省时的目标 rewardId 兜底；`CheckIfIsWish` 也单独匹配它。协议为 int32（rewardId 量级）。**`isFinishWish`** 在已加载 Lua 中无任何读取（字符串只在 IL2CPP 元数据 `0x4f14d7a0a98` 出现），其“当前轮已完成/全部完成”只能由服务端自建。当前服务端在完成时写 `finishWishReward=所选rewardId`、保留 `rewardId`，两条客户端兜底/匹配都能工作。
- 官方是否在完成时清空 `slots[].rewardId`：**未确定**。若按“清空”设计：PopupBox 在 `rewardId<=0` 时用 `finishWishReward`（>0）仍可显示；Menu L1712 第二循环对满上限槽位（intoLimit=1）允许 rewardId=0；但 `Menu L1249` 的槽位图标会在完成后消失，且池 330（intoLimit=2、intoCount=1 未满）会令 `m_Pan_Bottom` 隐藏直到重选。两种设计都能被客户端渲染；当前“保留 rewardId + 写 finishWishReward”风险更小。

### 3.10 `resWishVersion` / `wishPoolRewardIdSet` / `activeRewardStates` / `addTimeSec` / `isFinishWish`

- `proto_HeroRecruit`：field 39 `resWishVersion`(int64)、field 43 `wishPoolRewardIdSet`(repeated int32)、field 5 `totalRecruitCnt`、field 26 `extroInfo`。
- 内存检索（`analysis/r144_mem_strings.py`/`r144_mem_ctx*.py`）：
  - `resWishVersion` 在整个 arena 仅 1 次，位于 IL2CPP 元数据字段名区（`0x4f14d762ea8`，相邻 `repeatablePending/reservered/rookieWeaponPoolInfo/...`），**没有 Lua 常量引用**；
  - `wishPoolRewardIdSet` 3 次，均在 IL2CPP 元数据（`0x4f14d753818/858` 等，伴随 `_deleted/_is_cleared`），**无 Lua 常量引用**；
  - 全量 Menu/HeroLotteryUtil/Mgr/DataCtrl/Net/Popup/ListItem 常量中也均无 `wishPoolRewardIdSet`/`resWishVersion`/`wishVersion`。
  - 结论：**已加载 Lua 不读取这两个字段**；客户端心愿 UI 只依赖 `extro.wishControl{wishId, slots, activeRewarded}` 与 `extro.recruitIndex`。`resWishVersion` 可能是服务端版本号/缓存失效用途（未确定），可置 0 或不发；`wishPoolRewardIdSet` 语义未确定（见 §5），当前服务端按“已领档位 rewardId 集合”填充属自建假设，因 Lua 不读，暂不会影响本客户端 UI。
- `proto_RecruitExtroInfo.activeRewardStates`(field 15 repeated int32)：Menu L2319/2325 有读取（`GetCurPoolRecruitIndex` 取 `recruitIndex`、`GetCurPoolActiveRewardStates` 取 `activeRewardStates`），但调用者用于 `RecruitActiveRewardCommonConf`（普通招募累计奖励）逻辑，**不是心愿档位**；心愿 UI 用 `wishControl.activeRewarded`。心愿池可不发 `activeRewardStates`。
- `proto_WishSlotInfo.addTimeSec`(field 4)：已加载 Lua 无读取（仅 IL2CPP 元数据 `0x4f14d694ce8`）；语义推测为选择/锁定时间戳；发 0 或 now 均可，本客户端不显示/不校验。
- `proto_WishSlotInfo.isFinishWish`(field 7)：无已加载 Lua 读取；发 true/false 不影响本客户端显示；建议按当前轮完成状态维护。
- `proto_WishSlotInfo.guaranteed`(field 3)：见 §3.5；客户端 `GetWishGuaValue` 强依赖（缺省 0 → `0/0`）。
- `proto_WishSlotInfo.beforeGua`(field 5)、`intoCount`(field 6)、`rewardId`(field 2)、`slotId`(field 1)：见 §3.4/3.5/3.7。
- `proto_WishRecruitInfo.wishId`(1)、`slots`(2)、`activeRewarded`(3)：见 §3.3/3.6。

### 3.11 官方 f39 规则文本与保底运作

26 池 `HeroRecruitGeneralPool` field 39 均为 UTF-8 中文规则文本（部分带 `<color>` 标签；脚本 `r144_rules.py` 可全部导出）。各池措辞/槽位数略异，主体均为以下 7 条要点：
1. 从 N 个英雄/技能列表中选一个/多个许愿（单槽=任意选一位/技能；双槽=分别从两个列表各选一；三槽 539=三个列表各选一）；
2. 每招募一次积攒 1 点心愿积分，一次高级招募视作 5 点积分；
3. 招募到许愿道具概率逐步提升，当积分达到 X（多槽为 X 与 Y…）后，下抽必得许愿英雄/技能；
4. 心愿积分越高获得许愿道具机会越大，积分满后的下一抽必得；获得后视为许愿完成；
5. 未招募到许愿英雄前可随时切换许愿英雄；
6. 若提前招募到许愿英雄，同样视为许愿完成；
7. 许愿完成后仍可继续招募，但不会再增加心愿积分。
补充：
- 330 技能心愿：“共有 2 次许愿机会”，`intoLimit=2`（单槽）；376 起航特选：“有 2 次许愿机会…达到 90 获得第一位、达到 180 获得第二位”，`slotCount=2, 两槽 g90/g180, 同 wp88, 各 intoLimit=1`；539 神策心愿：“三个英雄列表…达到 50 与 100 与 200”，`3 槽 g50(g89)/g200(g90)/g100(g89)`。
- 赛季类池（351/361/367/373/385，名称“赛季心愿”，cost `{1:1,3:198,4:928}`）：追加“如果没有招募到许愿英雄，当前心愿积分会在进入下赛季后清空”“**赛季心愿每赛季仅可获得 2 个英雄，每个心愿英雄所有赛季仅可获得 1 次**”。本次 1004 单赛季环境无法验证跨赛季约束，建议标注未实现/自建。
- 高级招募：“一次高级招募视作 5 点积分”——本次未定位“高级招募”对应的具体按钮/抽数；当前服务端按“每抽 +1（5 连=+5，10 连=+10）”实现，与“每招募一次 +1”及“5 点/高级招募”在常见五连语义下等价；若官方“高级招募”另指单抽高档模式，则存在偏差（未确定）。
- 官方概率提升曲线：未在 `WishRecruitControlConfig` 中找到；26 池行 f50+ 或其他表未定位到；当前“从候选并集等概率抽”为自建（官方对照 ⚠️）。

### 3.12 服务端赋值/更新建议（按字段）

| 字段 | 初始化 | 2199 选择/切换 | 抽卡推进 | 完成时 | 领奖 |
|---|---|---|---|---|---|
| extro.wishControl.wishId | = control.wishPool[].wishId（1004=1） | 不变 | 不变 | 不变 | 不变 |
| slots[].slotId | 1..slotCount，按序全量下发 | 按请求 slotId 匹配 | 不变 | 不变 | 不变 |
| slots[].rewardId | 0 | 设为所选 rewardId（须 ∈ WishSelect[slotCfg.wishPoolId]）；未完成前可切换；满上限不可改 | 不变 | 是否清 0 未确定（建议保留） | 不变 |
| slots[].guaranteed | = config.guaranteedCount（**必填**） | 不变 | 不变 | 不变 | 不变 |
| slots[].beforeGua | 0 | 切换目标未完成时不重置（规则只说可切换；自建保留） | 未完成且已选槽位每抽 +1（封顶 guaranteed） | 完成槽位停止累加 | 不变 |
| slots[].intoCount | 0 | 满上限后拒绝再选；未满但已完成时重选可重置本轮 | 不变 | 每次完成 +1 | 不变 |
| slots[].isFinishWish | false | 重开新一轮时 false | — | 命中目标→true | 不变 |
| slots[].finishWishReward | 0 | 重开新一轮时 0 | — | = 目标 rewardId（自建） | 不变 |
| slots[].addTimeSec | 0/now | 选择/切换时 now（Lua 不读） | 不变 | 不变 | 不变 |
| extro.recruitIndex | 0 | 不变 | 每抽 +1（每池累计，含保底抽） | 照常 | 领奖判定用 |
| activeRewarded | [] | 不变 | 不变 | 不变 | 领取成功后加入该档 `recruitCnt` 阈值 |
| 493.wishSlotInfo(14) | — | — | 本批每触发/完成一个槽位追加 `{slotId, rewardId=目标rewardId}`（建议） | 同左 | — |
| 552.wishPoolRewardIdSet(43) | [] | — | — | — | 可选：加入已领档 rewardId（Lua 不读，语义未确认） |
| 552.resWishVersion(39) | 0 | — | — | — | 可不发（Lua 不读） |

---

## 4. 与当前 `server/wish_recruit.py` / `hero_recruit.py` 的只读对照与自建建议

> 以下为只读观察（快照时间约 2026-12-29 12:20，本轮不修改 `server/`）；`server/wish_recruit.py`、`server/wish_recruit.json`、`analysis/r144_build_wish_config.py` 是并行工作产物，不是本报告生成。对照目的：把 Lua/协议证据与本服务端实现对齐、指出可补点；行号以该快照为准。

**一致/已对齐**：
- `wish_recruit.json` 的 26 池/wishConfigIdx/slots/activeRewardInfo 与我的 `r144_wish_data.json` 数值一致（reward 包映射也一致：2300222-224→30092×1/3/5、2300311-313→7003×100/100/200、2300326-328→7003×100×3、2500285→42123×1）。
- `choose_wish` 按池/槽/候选校验、未完成前可切换、满 `intoLimit` 拒绝、完成后重开（`isFinishWish` 且 intoCount<cap）与 §3.4/3.11 自洽。
- `build_wish_control` 按 slotId 升序全量下发（含 rewardId=0 未选槽）、`wishId` 取配置（=1）、`activeRewarded` 按阈值打包、`recruitIndex=totalRecruitCnt`、`claim_active_reward` 按 recruitCnt 阈值匹配且兼容 1-based 索引、2206 用 ItemArray → 与客户端 `GetWishRewardState`/L2711/L176-193 对齐。
- `_wish_draw_batch`：“每抽 +1（封顶 guaranteed），抽前 beforeGua>=guaranteed 强制目标；命中目标→isFinishWish、intoCount+1、finishWishReward=rewardId；完成后不再加积分；未选/已完成槽位不推进”——与 f39 规则及 §3.5/3.11 一致（除官方概率曲线为自建）。

**建议核对/补齐（按影响排序）**：
1. **493 field 14 `wishSlotInfo` 未下发**（`hero_recruit.py` L1262-1297 只见 field1/3/4/5/10/12/13）。建议在 `_wish_draw_batch` 返回 `triggered`（本批完成的槽位 `(slotId, rewardId)`），493 组包时追加：
   `out += proto.message(14, proto.vint(1, slotId) + proto.vint(2, rewardId))`
   （`rewardId` 用该槽所选目标 rewardId；若完成时清空 rewardId，则用 finishWishReward）。这样 PopupBox 与 `ListItem_HeroLotteryShowRewardCell` 的 `CheckIfIsWish(..., wishSlotInfo)` 使用官方清单，避免完成后同目标/信物被误标“心愿英雄/技能”。注意 PopupBox 仅循环 i=1..2，池 539 第 3 槽的弹窗标记客户端本身不显示（客户端限制，可在报告中注明）。
2. **`WhetherToDisplayWishPool` 注释表述**：`wish_recruit.py` 顶部注释写“WhetherToDisplayWishPool：extroInfo.wishControl ~= nil 且 wishControl.wishId 等于 …”，与反汇编不符：`WhetherToDisplayWishPool`（L197）只判池行 `wishConfigIdx`；`extro.wishControl`/wishId 匹配在 `GetWishCfgByPoolId`（L236）。功能上两条件都需满足，但文档/日志归因建议修正（排障时“面板不显示”查池行/1288；“按钮报 wish data is nil / wishCfg is nil”查 extro.wishControl/wishId）。
3. **`wishPoolRewardIdSet(43)` 语义未确认**：Lua 不读；当前按“已领档位 rewardId 集合”填充是自建假设。保留无妨（客户端忽略），但不要用它驱动任何客户端状态；若后续发现在 C# 层有用途，再核对应是“已领 rewardId”还是“当前许愿目标 rewardId 集合”。
4. **`guaranteed` 必填**：`build_wish_control` 已从 `_slot_state` 取 `guaranteed=guaranteedCount`；确保所有 26 池（尤其 `wishConfigIdx` 查表后）不会因缺 config 导致 0（否则 UI 0/0）。
5. **`wishControl` 必须随 552 对每个心愿池下发**（哪怕玩家未抽过/未选过）；当前 `build_wish_control` 基于 config 生成默认 slot 状态，即使 `wishState` 不存在也返回完整 wishControl（`get_wish_state(create=False)` 返回 fresh），方向正确；需确认 `player_data` 的 extroInfo 循环确实覆盖全部 26 个心愿池（`_epid` 集合）；若只覆盖已抽过的池，首次打开心愿池会 `wishDataMissing`。
6. **26 池必须真正进入客户端池列表**（1288/ROOT_ATTR 的 poolInfo/entry）且热更 `HeroRecruitGeneralPool_replace.pbin` 保留 f44-f48；DataCtrl L410-477 校验：有 `wishConfigIdx` 则 f45-f48 必须非 nil。另 `WhetherToDisplayWishPool` 仅依赖池行 f44；若池行没进客户端配置，页签不会出现（此点属池配置/1288 范围，非本报告重点；可与 wish-research-b 结论合并）。
7. **`finishWishReward`/`isFinishWish` 官方语义未确定**：当前自建（完成时写目标 rewardId、isFinishWish=当前轮已完成、重开时清零）与已加载 Lua 不冲突；如实标注官方对照 ⚠️。
8. **`activeRewardInfo` 领奖的“累计抽数”**：当前 `total_recruit_count` 用 `extroByPool.totalRecruitCnt`（per-pool），与客户端 `extro.recruitIndex` 一致；**不要**改用顶层 `totalRecruitCnt`。检查 `extro.recruitIndex` 在 552 中对心愿池也写入了 per-pool 值（`player_data` L3690 已用 `_st.totalRecruitCnt`）。
9. **多槽同目标/多槽同时命中**：当前 `_wish_draw_batch` 会令所有命中的未完成槽位同抽完成；官方是否只允许一抽完成一个槽位（尤其 539 三槽/376 两槽同 wp88）未确定；若实机 UI 出现双完成异常，可改为按 slotId 顺序择一。当前“多槽并行计分、一抽最多保底一个位”的自建规则已注明，风险可接受。
10. **选愿 UI 未加载**：`Menu_ChooseWishHero`/`Pan_WishHeroItemS`/`ListItem_ChooseWishHero_UGUI_CtrlData` 在 mem10..mem23 均无脚本（仅类型名/引用 `JumpToChooseWishHero`，L607/L1277）。2199 的 `slots` 是否必须一次性包含全部槽位、是否允许只传部分/0 清空、候选页如何按 rareId/redDot 排序，无法直读；当前服务端“非空 pairs、逐槽校验、允许部分槽位”为自建。建议实机点击“心愿”按钮验证：未选状态下 extro.wishControl 已下发 → 能进入选愿页；选完确认 → 2200 → RefreshUI 图标与进度出现。
11. **Popup/奖励弹出**：心愿完成时 `PopupBox` 依赖 552 已更新 extro.slots（`isFinishWish`/`finishWishReward`）与 `recruitIndex`；`game_logic` 在 493 后紧跟 `ROOT_ATTR_NTF(552)`，顺序正确（客户端先处理 493 还是 552 未实测；若弹窗读不到新 finishWishReward，可确认 552 先于/随 493 推送）。`RecruitHero_S2C.wishSlotInfo` 若补发，Popup 的 `CheckIfIsWish` 立即使用它，不依赖 552 先后。
12. **`4 个赛季池`**：`351/361/367/373/385` 的跨赛季积分清空与“每赛季 2 英雄/每英雄全赛季 1 次”未实现（当前仅单赛季自建）；若测试服不切赛季可忽略，但报告/清单应如实标 ⚠️。

---

## 5. 未确定项清单

| # | 未确定项 | 已知证据 | 影响 | 自建建议 |
|---|---|---|---|---|
| U1 | 官方逐抽概率/权重提升曲线 | `WishRecruitControlConfig` 无概率字段；26 池 f39 仅文字“概率逐步提升”；未定位到概率表 | 候选等概率抽取为自建，官方逐抽分布无法还原 | 保持等概率（当前）并标注 ⚠️；若后续找到概率表再替换 |
| U2 | 完成时是否清空 `slots[].rewardId`；`finishWishReward` 精确写入值/时机 | PopupBox L90-106 用 `rewardId` 优先、`finishWishReward` 兜底；`CheckIfIsWish` L49-73 同时匹配两者；`isFinishWish` 无 Lua 读取 | 影响“完成后槽位图标/底栏是否显示”的展现 | 保留 `rewardId` + 写 `finishWishReward=目标rewardId`（当前）；如实机出现异常再尝试清空 rewardId |
| U3 | `isFinishWish` 语义（当前轮完成 vs 全部轮完成） | 无已加载 Lua 读取（仅 C# 元数据）；`intoLimit` 由 `CheckWishConvertIsMax` 单独判 | 仅服务端状态展示/潜在未加载 UI；不影响已加载客户端逻辑 | 当前轮完成=true；重开=false；如实标 ⚠️ |
| U4 | `activeRewarded` 在 C#→Lua 的具体数据形态 | proto 为 repeated int32，Lua 却做 `activeRewarded[recruitCnt] == true` | 服务端只需发阈值列表；若底层是数组则客户端行为可能不同，但无法改客户端 | 发阈值列表（当前）；实机确认 `GetWishRewardState` 生效（已领档不再可领/按钮变查看） |
| U5 | `wishPoolRewardIdSet(43)` 真实语义 | 仅 IL2CPP 元数据；无 Lua 读取；字段名/类型为 repeated int32 | 当前填“已领 rewardId 集合”属猜测；客户端不读 | 可继续按自建填但标注未确定；不要依赖它 |
| U6 | `resWishVersion(39)` 用途 | 仅 IL2CPP 元数据；无 Lua 读取 | 可能用于客户端缓存/校验（未见） | 置 0/不发；如实标注 |
| U7 | `rareId` 的用途/语义 | 同一候选在不同池 2/3 变化；rare3 仅池 10/11/13/80/88；Lua 不读；`needRedDot` 全缺省且无引用 | 仅影响未加载的选愿 UI/配置展示，可能影响候选排序/分档 | 原样透传配置为数据，不据此做概率/资格判断；标未确定 |
| U8 | `needRedDot` 语义 | 全 27 行缺省；arena 0 引用 | 无 | 忽略 |
| U9 | 选愿 `Menu_ChooseWishHero` 如何构造 2199 slots、是否要求全量/能否清空 | 脚本未加载（mem10..23 无）；仅 L607 跳转引用、协议 C2S | 影响 2199 校验宽松度 | 服务端宽松：允许部分槽位/0 清空；拒绝非法 rewardId；实机验证 |
| U10 | `guaCntFluctuation` 语义 | 1004 26 行均未配置；65535 有样例 | 本 26 池不涉及 | 忽略/透传；标未确定 |
| U11 | 2205 `rewardIndex` 是否所有版本都是 recruitCnt | 1004 客户端 L2711 确证；协议字段名 rewardIndex 易误解 | 服务端按阈值匹配即可；1-based 兼容可选 | 当前按阈值匹配 + 1-based 兼容 |
| U12 | 493 `wishSlotInfo` 精确下发时机/每抽或整批 | PopupBox/ListItem 读；协议 repeated；无官方抓包 | 不补发时客户端回退，可能出现完成后误标 | 每批完成槽位各一条 `{slotId, 目标rewardId}`；如实标推断 |
| U13 | 心愿池页签/池列表的显示条件（本报告仅确认 `WhetherToDisplayWishPool` + DataCtrl 校验） | 该函数只判池行 wishConfigIdx；DataCtrl 要求 f45-f48 非 nil；池是否进入 1288 属于另一调研线 | 若 1288 不下发 26 池则无入口 | 与 wish-research-b/服务端池列表对齐；确保 26 池进入 1288 且热更含 f44-f48 |
| U14 | 赛季清空/每赛季 2 英雄/每英雄全赛季 1 次 | f39 规则文本（351/361/367/373/385） | 跨赛季/长期行为未实现 | 标注 ⚠️/后续实现；单赛季测试不影响 |
| U15 | “一次高级招募视作 5 点积分”的准确触发条件 | f39 文本；未找到“高级招募”按钮映射 | 当前按每抽 +1（五连=5）自建 | 实机核对单抽/五连积分递增；如 5 连只加 1 点则修正 |
| U16 | PopupBox 只处理 slotId 1、2（池 539 第 3 槽） | Popup L612 循环 `for i=1,2` | 池 539 第 3 槽完成时弹窗标记/进度动画不显示；记录/槽本身不受影响 | 记录为客户端限制；无需服务端改（可实机确认） |
| U17 | `recruitCommonRewardToId` 函数名 | L211 proto 无自名；调用点与行为吻合；L211 名称按调用关系推断 | 仅命名，不影响结论 | 报告以行为描述为准 |

---

## 6. 产物与复现

- 本报告：`analysis/r144_wish_research_a.md`（含文末表 A-D）
- 数据集（机器可读）：`analysis/r144_wish_data.json`（26 池、control、select、83 候选、10 奖励包）
- 生成脚本：`analysis/r144_build_data.py`（pbin→JSON）、`analysis/r144_gen_tables.py`（表 A-D）、`analysis/r144_summary2.py`、`analysis/r144_rules.py`、`analysis/r144_rules2.py`、`analysis/r144_check_thresholds.py`、`analysis/r144_textkeys.py`
- 奖励包/物品验证：`analysis/r144_scan_rewards.py`、`r144_cand_decode.py`、`r144_cand_out.txt`、`r144_desc.py`（ResReward/ResItem schema）、`r144_ResReward.pb`、`r144_ResItem.pb`
- Lua 反汇编：`analysis/r144_lua.py`（修正解码器）、`r144_lua_util_a.txt`/`r144_lua_util_b.txt`/`r144_util_350.txt`/`r144_util_consts_full.txt`、`r144_menu_wishinfo.txt`（L1712 全量 726 指令）、`r144_menu_slot.txt`（L1249）、`r144_menu_b.txt`（L2711）、`r144_menu_c.txt`（L3623/3639 + L395）、`r144_menu_a.txt`（L395-549）、`r144_menu_consts_full.txt`、`r144_popup_wish.txt`（Popup L612-724）、`r144_popup_init.txt`（L979-988）、`r144_cell.txt`（ListItem L92-178）、`r144_consts_*.txt`、`r144_lua_mgr_consts.txt`/`r144_lua_datactrl_consts.txt`/`r144_lua_net_consts.txt`
- 内存字符串检索：`analysis/r144_mem_strings.py`、`r144_mem_strings2.py`、`r144_mem_ctx.py`、`r144_mem_ctx2.py`、`r144_mem_ctx3.py`、`r144_mem_wsi.py`
- 复现关键命令（PowerShell，`$env:PYTHONIOENCODING='utf-8'`）：
  - `python analysis/r144_build_data.py`
  - `python analysis/r144_gen_tables.py`
  - `python analysis/r144_lua.py mem23 dis '@./Module/Hero/Util/HeroLotteryUtil.lua.bytes' 184 401`
  - `python analysis/r144_lua.py mem23 dis '@./Module/HeroLottery/UI/Menu_HeroLotteryMain_UGUI.lua.bytes' 1712 1989`
  - `python analysis/r144_lua.py mem23 dis '@./Module/HeroLottery/HeroLotteryNet.lua.bytes' 162 193`
  - `python analysis/r144_lua.py mem23 dis '@./Module/HeroLottery/UI/PopupBox_HeroLotteryShowReward.lua.bytes' 612 724`

---

## 附表

## 表 A：奖励包（RewardConfData）解析

| rewardId | 来源表/行(0-based) | minNum/maxNum | 物品(itemId×num) | 物品名称 | ItemType/quality | 权重/概率字段 |
|---|---|---|---|---|---|---|
| 2300222 | RewardConfData_15 #168 | 1/1 | 30092×1 | 限时卡池招募券 | 118/5 | relativeWeight=10000 |
| 2300223 | RewardConfData_15 #169 | 1/1 | 30092×3 | 限时卡池招募券 | 118/5 | relativeWeight=10000 |
| 2300224 | RewardConfData_15 #170 | 1/1 | 30092×5 | 限时卡池招募券 | 118/5 | relativeWeight=10000 |
| 2300311 | RewardConfData_15 #225 | 1/1 | 7003×100 | 1帝国币 | 19/4 | relativeWeight=10000 |
| 2300312 | RewardConfData_15 #226 | 1/1 | 7003×100 | 1帝国币 | 19/4 | relativeWeight=10000 |
| 2300313 | RewardConfData_15 #227 | 1/1 | 7003×200 | 1帝国币 | 19/4 | relativeWeight=10000 |
| 2300326 | RewardConfData_15 #240 | 1/1 | 7003×100 | 1帝国币 | 19/4 | relativeWeight=10000 |
| 2300327 | RewardConfData_15 #241 | 1/1 | 7003×100 | 1帝国币 | 19/4 | relativeWeight=10000 |
| 2300328 | RewardConfData_15 #242 | 1/1 | 7003×100 | 1帝国币 | 19/4 | relativeWeight=10000 |
| 2500285 | RewardConfData_17 #283 | 缺省(单物品必得) | 42123×1 | 30天祥云祈愿头像框 | 91/4 |  absoluteProbability=1.0(0x3ff0000000000000) |

补充物品信息：

- **30092 限时卡池招募券**：ItemConf type=118 subType=None quality=5；desc=「可以在荣耀之路解锁的限时招募卡池和英雄集结卡池中使用，跨赛季保留。」。
- **7003 1帝国币**：ItemConf type=19 subType=15 quality=4；desc=「使用后获得帝国币」。
- **42123 30天祥云祈愿头像框**：ItemConf type=91 subType=10052 quality=4；desc=「恭祝领主大人达成心愿！
（如已拥有非限时的该装扮，自动转化为帝国币）」。

奖励包使用分布（来自 WishRecruitControlConfig）：

| rewardId | 物品 | 使用该档位奖励的池（阈值 recruitCnt） |
|---|---|---|
| 2300222 | 限时卡池招募券×1 | 319(48)、322(48)、326(48)、330(40)、368(25) |
| 2300223 | 限时卡池招募券×3 | 319(88)、322(88)、326(88)、330(80)、368(50) |
| 2300224 | 限时卡池招募券×5 | 319(148)、322(148)、326(148)、330(120)、368(80) |
| 2500285 | 30天祥云祈愿头像框×1 | 322(228)、326(228) |
| 2300311 | 1帝国币×100 | 345(10)、351(10)、361(10)、367(10)、373(10)、376(50)、377(10)、385(10)、433(10)、451(10)、456(10)、463(10)、478(5)、481(10)、549(10) |
| 2300312 | 1帝国币×100 | 345(20)、351(20)、361(20)、367(20)、373(20)、376(100)、377(20)、385(20)、433(20)、451(20)、456(20)、463(20)、478(10)、481(20)、549(20) |
| 2300313 | 1帝国币×200 | 345(40)、351(40)、361(40)、367(40)、373(40)、376(160)、377(40)、385(40)、433(40)、451(40)、456(40)、463(40)、478(20)、481(40)、549(40) |
| 2300326 | 1帝国币×100 | 334(40)、428(40)、439(40)、494(20)、534(20)、539(20) |
| 2300327 | 1帝国币×100 | 334(80)、428(80)、439(80)、494(40)、534(40)、539(40) |
| 2300328 | 1帝国币×100 | 334(120)、428(120)、439(120)、494(80)、534(80)、539(80) |

## 表 B：26 个心愿池（HeroRecruitGeneralPool + WishRecruitControlConfig）

| poolId | 名称 | f8 cost | f44 wishConfigIdx | wishId | slotCount | slotInfo: slotId/guaranteedCount/wishPoolId/intoLimit | activeRewardInfo: recruitCnt→rewardId |
|---|---|---|---|---|---|---|---|
| 319 | 心愿招募 | {'1': 15, '3': 198, '4': 928} | 319 | 1 | 1 | 1:g160/wp10/lim1 | 48→2300222; 88→2300223; 148→2300224 |
| 322 | 周年心愿 | {'1': 15, '3': 198, '4': 928} | 322 | 1 | 2 | 1:g100/wp13/lim1; 2:g200/wp12/lim1 | 48→2300222; 88→2300223; 148→2300224; 228→2500285 |
| 326 | 开拓心愿 | {'1': 15, '3': 198, '4': 928} | 326 | 1 | 2 | 1:g100/wp13/lim1; 2:g200/wp12/lim1 | 48→2300222; 88→2300223; 148→2300224; 228→2500285 |
| 330 | 技能心愿 | {'1': 1, '3': 198, '4': 928} | 330 | 1 | 1 | 1:g60/wp32/lim2 | 40→2300222; 80→2300223; 120→2300224 |
| 334 | 心愿招募 | {'1': 15, '3': 198, '4': 928} | 334 | 1 | 2 | 1:g50/wp37/lim1; 2:g100/wp36/lim1 | 40→2300326; 80→2300327; 120→2300328 |
| 345 | 新春心愿 | {'1': 1, '3': 198, '4': 928} | 345 | 1 | 2 | 1:g25/wp27/lim1; 2:g50/wp26/lim1 | 10→2300311; 20→2300312; 40→2300313 |
| 351 | 赛季心愿 | {'1': 1, '3': 198, '4': 928} | 351 | 1 | 2 | 1:g25/wp27/lim1; 2:g50/wp26/lim1 | 10→2300311; 20→2300312; 40→2300313 |
| 361 | 赛季心愿 | {'1': 1, '3': 198, '4': 928} | 361 | 1 | 2 | 1:g25/wp57/lim1; 2:g50/wp56/lim1 | 10→2300311; 20→2300312; 40→2300313 |
| 367 | 赛季心愿 | {'1': 1, '3': 198, '4': 928} | 367 | 1 | 2 | 1:g25/wp82/lim1; 2:g50/wp81/lim1 | 10→2300311; 20→2300312; 40→2300313 |
| 368 | 起航心愿 | {'1': 15, '3': 198, '4': 928} | 368 | 1 | 1 | 1:g100/wp80/lim1 | 25→2300222; 50→2300223; 80→2300224 |
| 373 | 赛季心愿 | {'1': 1, '3': 198, '4': 928} | 373 | 1 | 2 | 1:g25/wp87/lim1; 2:g50/wp86/lim1 | 10→2300311; 20→2300312; 40→2300313 |
| 376 | 起航特选 | {'3': 1, '4': 5, '5': 99103} | 376 | 1 | 2 | 1:g90/wp88/lim1; 2:g180/wp88/lim1 | 50→2300311; 100→2300312; 160→2300313 |
| 377 | 起航心愿 | {'1': 15, '3': 198, '4': 928} | 377 | 1 | 1 | 1:g50/wp88/lim1 | 10→2300311; 20→2300312; 40→2300313 |
| 385 | 赛季心愿 | {'1': 1, '3': 198, '4': 928} | 385 | 1 | 2 | 1:g25/wp92/lim1; 2:g50/wp91/lim1 | 10→2300311; 20→2300312; 40→2300313 |
| 428 | 周年心愿 | {'1': 15, '3': 198, '4': 928} | 428 | 1 | 2 | 1:g50/wp49/lim1; 2:g100/wp48/lim1 | 40→2300326; 80→2300327; 120→2300328 |
| 433 | 仲夏心愿 | {'1': 1, '3': 198, '4': 928} | 433 | 1 | 2 | 1:g25/wp65/lim1; 2:g50/wp64/lim1 | 10→2300311; 20→2300312; 40→2300313 |
| 439 | 周年心愿 | {'1': 15, '3': 198, '4': 928} | 439 | 1 | 2 | 1:g50/wp71/lim1; 2:g100/wp70/lim1 | 40→2300326; 80→2300327; 120→2300328 |
| 451 | 开拓心愿 | {'1': 1, '3': 198, '4': 928} | 451 | 1 | 2 | 1:g25/wp57/lim1; 2:g50/wp56/lim1 | 10→2300311; 20→2300312; 40→2300313 |
| 456 | 金秋心愿 | {'1': 1, '3': 198, '4': 928} | 456 | 1 | 2 | 1:g25/wp57/lim1; 2:g50/wp56/lim1 | 10→2300311; 20→2300312; 40→2300313 |
| 463 | 狂欢心愿 | {'1': 1, '3': 198, '4': 928} | 463 | 1 | 2 | 1:g25/wp57/lim1; 2:g50/wp56/lim1 | 10→2300311; 20→2300312; 40→2300313 |
| 478 | 感恩心愿 | {'1': 1, '3': 198, '4': 928} | 478 | 1 | 2 | 1:g12/wp82/lim1; 2:g25/wp81/lim1 | 5→2300311; 10→2300312; 20→2300313 |
| 481 | 启程心愿 | {'1': 1, '3': 198, '4': 928} | 481 | 1 | 2 | 1:g25/wp82/lim1; 2:g50/wp81/lim1 | 10→2300311; 20→2300312; 40→2300313 |
| 494 | 新春心愿 | {'1': 15, '3': 198, '4': 928} | 494 | 1 | 2 | 1:g50/wp87/lim1; 2:g100/wp86/lim1 | 20→2300326; 40→2300327; 80→2300328 |
| 534 | 周年心愿 | {'1': 15, '3': 198, '4': 928} | 534 | 1 | 2 | 1:g50/wp87/lim1; 2:g100/wp86/lim1 | 20→2300326; 40→2300327; 80→2300328 |
| 539 | 神策心愿 | {'1': 1, '3': 198, '4': 928} | 539 | 1 | 3 | 1:g50/wp89/lim1; 2:g200/wp90/lim1; 3:g100/wp89/lim1 | 20→2300326; 40→2300327; 80→2300328 |
| 549 | 新服心愿 | {'1': 15, '3': 198, '4': 928} | 549 | 1 | 1 | 1:g100/wp91/lim1 | 10→2300311; 20→2300312; 40→2300313 |

## 表 C：wishPoolId → 候选列表（WishSelectPoolConfig；格式 rewardId:名称(typeId/rareId)）

- **wishPoolId 10**（3 项）：2000058:廉颇(1/3)、2000040:孙尚香(1/3)、2000048:李广(1/3)
- **wishPoolId 11**（3 项）  **(1004 的 26 池未引用)**：2020072:弱点进攻(2/3)、2020005:怒火猛攻(2/3)、2020159:沸腾战吼(2/3)
- **wishPoolId 12**（2 项）：2000053:张飞(1/2)、2000052:芈月(1/2)
- **wishPoolId 13**（22 项）：2000018:曹操(1/3)、2000048:李广(1/3)、2000054:鬼谷子(1/3)、2000058:廉颇(1/3)、2000068:夏侯惇(1/3)、2000082:李靖(1/3)、2000040:孙尚香(1/3)、2000086:李牧(1/3)、2000090:勾践(1/3)、2000096:SP花木兰(1/3)、2000097:程咬金(1/3)、2000007:项楚(1/3)、2000012:萨拉丁(1/3)、2000013:列奥尼达(1/3)、2000014:孙武(1/3)、2000023:汉尼拔(1/3)、2000025:穆桂英(1/3)、2000027:兰陵王(1/3)、2000029:白起(1/3)、2000033:诸葛亮(1/3)、2000034:屋大维(1/3)、2000035:韩信(1/3)
- **wishPoolId 26**（6 项）：2000052:芈月(1/2)、2000053:张飞(1/2)、2000059:张良(1/2)、2000081:黄忠(1/2)、2000083:孙权(1/2)、2000088:荆轲(1/2)
- **wishPoolId 27**（25 项）：2000018:曹操(1/2)、2000048:李广(1/2)、2000054:鬼谷子(1/2)、2000058:廉颇(1/2)、2000068:夏侯惇(1/2)、2000082:李靖(1/2)、2000040:孙尚香(1/2)、2000086:李牧(1/2)、2000090:勾践(1/2)、2000096:SP花木兰(1/2)、2000097:程咬金(1/2)、2000007:项楚(1/2)、2000012:萨拉丁(1/2)、2000013:列奥尼达(1/2)、2000014:孙武(1/2)、2000023:汉尼拔(1/2)、2000025:穆桂英(1/2)、2000027:兰陵王(1/2)、2000029:白起(1/2)、2000033:诸葛亮(1/2)、2000034:屋大维(1/2)、2000035:韩信(1/2)、2000101:钟无艳(1/2)、2000100:夫差(1/2)、2000111:狄仁杰(1/2)
- **wishPoolId 32**（9 项）：2020012:沉默誓言(2/2)、2020022:孤注一掷(2/2)、2020023:狂怒血脉(2/2)、2020029:胜利军规(2/2)、2020046:敏锐洞察(2/2)、2020064:胜利的代价(2/2)、2020073:侵蚀之焰(2/2)、2020079:波澜攻势(2/2)、2020201:伏虎定邦(2/2)
- **wishPoolId 36**（3 项）：2000052:芈月(1/2)、2000053:张飞(1/2)、2000081:黄忠(1/2)
- **wishPoolId 37**（23 项）：2000018:曹操(1/2)、2000048:李广(1/2)、2000054:鬼谷子(1/2)、2000058:廉颇(1/2)、2000068:夏侯惇(1/2)、2000082:李靖(1/2)、2000040:孙尚香(1/2)、2000086:李牧(1/2)、2000090:勾践(1/2)、2000096:SP花木兰(1/2)、2000097:程咬金(1/2)、2000007:项楚(1/2)、2000012:萨拉丁(1/2)、2000013:列奥尼达(1/2)、2000014:孙武(1/2)、2000023:汉尼拔(1/2)、2000025:穆桂英(1/2)、2000027:兰陵王(1/2)、2000029:白起(1/2)、2000033:诸葛亮(1/2)、2000034:屋大维(1/2)、2000035:韩信(1/2)、2000101:钟无艳(1/2)
- **wishPoolId 48**（3 项）：2000052:芈月(1/2)、2000053:张飞(1/2)、2000081:黄忠(1/2)
- **wishPoolId 49**（24 项）：2000018:曹操(1/2)、2000048:李广(1/2)、2000054:鬼谷子(1/2)、2000058:廉颇(1/2)、2000068:夏侯惇(1/2)、2000082:李靖(1/2)、2000040:孙尚香(1/2)、2000086:李牧(1/2)、2000090:勾践(1/2)、2000096:SP花木兰(1/2)、2000097:程咬金(1/2)、2000007:项楚(1/2)、2000012:萨拉丁(1/2)、2000013:列奥尼达(1/2)、2000014:孙武(1/2)、2000023:汉尼拔(1/2)、2000025:穆桂英(1/2)、2000027:兰陵王(1/2)、2000029:白起(1/2)、2000033:诸葛亮(1/2)、2000034:屋大维(1/2)、2000035:韩信(1/2)、2000101:钟无艳(1/2)、2000111:狄仁杰(1/2)
- **wishPoolId 56**（8 项）：2000052:芈月(1/2)、2000053:张飞(1/2)、2000059:张良(1/2)、2000081:黄忠(1/2)、2000083:孙权(1/2)、2000088:荆轲(1/2)、2000070:SP关羽(1/2)、2000084:上官婉儿(1/2)
- **wishPoolId 57**（26 项）：2000018:曹操(1/2)、2000048:李广(1/2)、2000054:鬼谷子(1/2)、2000058:廉颇(1/2)、2000068:夏侯惇(1/2)、2000082:李靖(1/2)、2000040:孙尚香(1/2)、2000086:李牧(1/2)、2000090:勾践(1/2)、2000096:SP花木兰(1/2)、2000097:程咬金(1/2)、2000007:项楚(1/2)、2000012:萨拉丁(1/2)、2000013:列奥尼达(1/2)、2000014:孙武(1/2)、2000023:汉尼拔(1/2)、2000025:穆桂英(1/2)、2000027:兰陵王(1/2)、2000029:白起(1/2)、2000033:诸葛亮(1/2)、2000034:屋大维(1/2)、2000035:韩信(1/2)、2000101:钟无艳(1/2)、2000100:夫差(1/2)、2000111:狄仁杰(1/2)、2000072:王翦(1/2)
- **wishPoolId 64**（8 项）：2000052:芈月(1/2)、2000053:张飞(1/2)、2000059:张良(1/2)、2000081:黄忠(1/2)、2000083:孙权(1/2)、2000088:荆轲(1/2)、2000070:SP关羽(1/2)、2000084:上官婉儿(1/2)
- **wishPoolId 65**（26 项）：2000018:曹操(1/2)、2000048:李广(1/2)、2000054:鬼谷子(1/2)、2000058:廉颇(1/2)、2000068:夏侯惇(1/2)、2000082:李靖(1/2)、2000040:孙尚香(1/2)、2000086:李牧(1/2)、2000090:勾践(1/2)、2000096:SP花木兰(1/2)、2000097:程咬金(1/2)、2000007:项楚(1/2)、2000012:萨拉丁(1/2)、2000013:列奥尼达(1/2)、2000014:孙武(1/2)、2000023:汉尼拔(1/2)、2000025:穆桂英(1/2)、2000027:兰陵王(1/2)、2000029:白起(1/2)、2000033:诸葛亮(1/2)、2000034:屋大维(1/2)、2000035:韩信(1/2)、2000101:钟无艳(1/2)、2000100:夫差(1/2)、2000111:狄仁杰(1/2)、2000072:王翦(1/2)
- **wishPoolId 70**（8 项）：2000052:芈月(1/2)、2000053:张飞(1/2)、2000059:张良(1/2)、2000081:黄忠(1/2)、2000083:孙权(1/2)、2000088:荆轲(1/2)、2000070:SP关羽(1/2)、2000084:上官婉儿(1/2)
- **wishPoolId 71**（26 项）：2000018:曹操(1/2)、2000048:李广(1/2)、2000054:鬼谷子(1/2)、2000058:廉颇(1/2)、2000068:夏侯惇(1/2)、2000082:李靖(1/2)、2000040:孙尚香(1/2)、2000086:李牧(1/2)、2000090:勾践(1/2)、2000096:SP花木兰(1/2)、2000097:程咬金(1/2)、2000007:项楚(1/2)、2000012:萨拉丁(1/2)、2000013:列奥尼达(1/2)、2000014:孙武(1/2)、2000023:汉尼拔(1/2)、2000025:穆桂英(1/2)、2000027:兰陵王(1/2)、2000029:白起(1/2)、2000033:诸葛亮(1/2)、2000034:屋大维(1/2)、2000035:韩信(1/2)、2000101:钟无艳(1/2)、2000100:夫差(1/2)、2000111:狄仁杰(1/2)、2000072:王翦(1/2)
- **wishPoolId 80**（6 项）：2000083:孙权(1/3)、2000084:上官婉儿(1/3)、2000089:小乔(1/3)、2000099:张辽(1/3)、2000109:孙策(1/3)、2000095:大乔(1/3)
- **wishPoolId 81**（14 项）：2000052:芈月(1/2)、2000053:张飞(1/2)、2000059:张良(1/2)、2000081:黄忠(1/2)、2000083:孙权(1/2)、2000088:荆轲(1/2)、2000070:SP关羽(1/2)、2000084:上官婉儿(1/2)、2000037:吕布(1/2)、2000067:平阳昭公主(1/2)、2000095:大乔(1/2)、2000089:小乔(1/2)、2000099:张辽(1/2)、2000109:孙策(1/2)
- **wishPoolId 82**（27 项）：2000018:曹操(1/2)、2000048:李广(1/2)、2000054:鬼谷子(1/2)、2000058:廉颇(1/2)、2000068:夏侯惇(1/2)、2000082:李靖(1/2)、2000040:孙尚香(1/2)、2000086:李牧(1/2)、2000090:勾践(1/2)、2000096:SP花木兰(1/2)、2000097:程咬金(1/2)、2000007:项楚(1/2)、2000012:萨拉丁(1/2)、2000013:列奥尼达(1/2)、2000014:孙武(1/2)、2000023:汉尼拔(1/2)、2000025:穆桂英(1/2)、2000027:兰陵王(1/2)、2000029:白起(1/2)、2000033:诸葛亮(1/2)、2000034:屋大维(1/2)、2000035:韩信(1/2)、2000101:钟无艳(1/2)、2000100:夫差(1/2)、2000111:狄仁杰(1/2)、2000072:王翦(1/2)、2000038:貂蝉(1/2)
- **wishPoolId 86**（16 项）：2000052:芈月(1/2)、2000053:张飞(1/2)、2000059:张良(1/2)、2000081:黄忠(1/2)、2000083:孙权(1/2)、2000088:荆轲(1/2)、2000070:SP关羽(1/2)、2000084:上官婉儿(1/2)、2000037:吕布(1/2)、2000067:平阳昭公主(1/2)、2000095:大乔(1/2)、2000089:小乔(1/2)、2000099:张辽(1/2)、2000109:孙策(1/2)、2000112:SP吕布(1/2)、2000154:陆逊(1/2)
- **wishPoolId 87**（31 项）：2000018:曹操(1/2)、2000048:李广(1/2)、2000054:鬼谷子(1/2)、2000058:廉颇(1/2)、2000068:夏侯惇(1/2)、2000082:李靖(1/2)、2000040:孙尚香(1/2)、2000086:李牧(1/2)、2000090:勾践(1/2)、2000096:SP花木兰(1/2)、2000097:程咬金(1/2)、2000007:项楚(1/2)、2000012:萨拉丁(1/2)、2000013:列奥尼达(1/2)、2000014:孙武(1/2)、2000023:汉尼拔(1/2)、2000025:穆桂英(1/2)、2000027:兰陵王(1/2)、2000029:白起(1/2)、2000033:诸葛亮(1/2)、2000034:屋大维(1/2)、2000035:韩信(1/2)、2000101:钟无艳(1/2)、2000100:夫差(1/2)、2000111:狄仁杰(1/2)、2000072:王翦(1/2)、2000038:貂蝉(1/2)、2000114:卫子夫(1/2)、2000120:薛仁贵(1/2)、2000129:卓文君(1/2)、2000156:太平公主(1/2)
- **wishPoolId 88**（6 项）：2000088:荆轲(1/3)、2000053:张飞(1/3)、2000081:黄忠(1/3)、2000070:SP关羽(1/3)、2000037:吕布(1/3)、2000059:张良(1/3)
- **wishPoolId 89**（23 项）：2000052:芈月(1/2)、2000053:张飞(1/2)、2000059:张良(1/2)、2000081:黄忠(1/2)、2000083:孙权(1/2)、2000088:荆轲(1/2)、2000070:SP关羽(1/2)、2000084:上官婉儿(1/2)、2000037:吕布(1/2)、2000067:平阳昭公主(1/2)、2000095:大乔(1/2)、2000089:小乔(1/2)、2000099:张辽(1/2)、2000109:孙策(1/2)、2000112:SP吕布(1/2)、2000154:陆逊(1/2)、2000186:张角(1/2)、2000183:公孙昔(1/2)、2000163:奢香夫人(1/2)、2000162:卫青(1/2)、2000155:扁鹊(1/2)、2000135:甄姬(1/2)、2000160:姬发(1/2)
- **wishPoolId 90**（8 项）：2000079:嬴政(1/2)、2000094:刘彻(1/2)、2000087:刘备(1/2)、2000108:李世民(1/2)、2000117:刘邦(1/2)、2000126:观星·诸葛亮(1/2)、2000153:霍去病(1/2)、2000065:周瑜(1/2)
- **wishPoolId 91**（28 项）：2000037:吕布(1/2)、2000039:李白(1/2)、2000052:芈月(1/2)、2000053:张飞(1/2)、2000059:张良(1/2)、2000067:平阳昭公主(1/2)、2000070:SP关羽(1/2)、2000081:黄忠(1/2)、2000083:孙权(1/2)、2000084:上官婉儿(1/2)、2000085:SP孙武(1/2)、2000088:荆轲(1/2)、2000089:小乔(1/2)、2000095:大乔(1/2)、2000099:张辽(1/2)、2000109:孙策(1/2)、2000112:SP吕布(1/2)、2000135:甄姬(1/2)、2000154:陆逊(1/2)、2000155:扁鹊(1/2)、2000162:卫青(1/2)、2000163:奢香夫人(1/2)、2000183:公孙昔(1/2)、2000160:姬发(1/2)、2000186:张角(1/2)、2000045:马超(1/2)、2000057:SP赵云(1/2)、2000188:美人·虞姬(1/2)
- **wishPoolId 92**（35 项）：2000018:曹操(1/2)、2000048:李广(1/2)、2000054:鬼谷子(1/2)、2000058:廉颇(1/2)、2000068:夏侯惇(1/2)、2000082:李靖(1/2)、2000040:孙尚香(1/2)、2000086:李牧(1/2)、2000090:勾践(1/2)、2000096:SP花木兰(1/2)、2000097:程咬金(1/2)、2000007:项楚(1/2)、2000012:萨拉丁(1/2)、2000013:列奥尼达(1/2)、2000014:孙武(1/2)、2000023:汉尼拔(1/2)、2000025:穆桂英(1/2)、2000027:兰陵王(1/2)、2000029:白起(1/2)、2000033:诸葛亮(1/2)、2000034:屋大维(1/2)、2000035:韩信(1/2)、2000101:钟无艳(1/2)、2000100:夫差(1/2)、2000111:狄仁杰(1/2)、2000072:王翦(1/2)、2000038:貂蝉(1/2)、2000114:卫子夫(1/2)、2000120:薛仁贵(1/2)、2000129:卓文君(1/2)、2000156:太平公主(1/2)、2000168:太史慈(1/2)、2000184:谢道韫(1/2)、2000189:郑和(1/2)、2000303:马云禄(1/2)

## 表 D：候选 rewardId → 英雄/技能 全映射（83 项）

| rewardId | itemId | 名称 | 类别(typeId) | rareId | ItemType/quality | 出现的 wishPoolId |
|---|---|---|---|---|---|---|
| 2000007 | 1007 | 项楚 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000012 | 1012 | 萨拉丁 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000013 | 1013 | 列奥尼达 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000014 | 1014 | 孙武 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000018 | 1018 | 曹操 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000023 | 1023 | 汉尼拔 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000025 | 1025 | 穆桂英 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000027 | 1027 | 兰陵王 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000029 | 1029 | 白起 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000033 | 1033 | 诸葛亮 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000034 | 1034 | 屋大维 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000035 | 1035 | 韩信 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000037 | 1037 | 吕布 | 英雄(typeId=1) | 2/3 | 72/5 | 81,86,88,89,91 |
| 2000038 | 1038 | 貂蝉 | 英雄(typeId=1) | 2 | 72/5 | 82,87,92 |
| 2000039 | 1039 | 李白 | 英雄(typeId=1) | 2 | 72/5 | 91 |
| 2000040 | 1040 | 孙尚香 | 英雄(typeId=1) | 2/3 | 72/5 | 10,13,27,37,49,57,65,71,82,87,92 |
| 2000045 | 1045 | 马超 | 英雄(typeId=1) | 2 | 72/5 | 91 |
| 2000048 | 1048 | 李广 | 英雄(typeId=1) | 2/3 | 72/5 | 10,13,27,37,49,57,65,71,82,87,92 |
| 2000052 | 1052 | 芈月 | 英雄(typeId=1) | 2 | 72/5 | 12,26,36,48,56,64,70,81,86,89,91 |
| 2000053 | 1053 | 张飞 | 英雄(typeId=1) | 2/3 | 72/5 | 12,26,36,48,56,64,70,81,86,88,89,91 |
| 2000054 | 1054 | 鬼谷子 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000057 | 1057 | SP赵云 | 英雄(typeId=1) | 2 | 72/5 | 91 |
| 2000058 | 1058 | 廉颇 | 英雄(typeId=1) | 2/3 | 72/5 | 10,13,27,37,49,57,65,71,82,87,92 |
| 2000059 | 1059 | 张良 | 英雄(typeId=1) | 2/3 | 72/5 | 26,56,64,70,81,86,88,89,91 |
| 2000065 | 1065 | 周瑜 | 英雄(typeId=1) | 2 | 72/5 | 90 |
| 2000067 | 1067 | 平阳昭公主 | 英雄(typeId=1) | 2 | 72/5 | 81,86,89,91 |
| 2000068 | 1068 | 夏侯惇 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000070 | 1070 | SP关羽 | 英雄(typeId=1) | 2/3 | 72/5 | 56,64,70,81,86,88,89,91 |
| 2000072 | 1072 | 王翦 | 英雄(typeId=1) | 2 | 72/5 | 57,65,71,82,87,92 |
| 2000079 | 1079 | 嬴政 | 英雄(typeId=1) | 2 | 72/5 | 90 |
| 2000081 | 1081 | 黄忠 | 英雄(typeId=1) | 2/3 | 72/5 | 26,36,48,56,64,70,81,86,88,89,91 |
| 2000082 | 1082 | 李靖 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000083 | 1083 | 孙权 | 英雄(typeId=1) | 2/3 | 72/5 | 26,56,64,70,80,81,86,89,91 |
| 2000084 | 1084 | 上官婉儿 | 英雄(typeId=1) | 2/3 | 72/5 | 56,64,70,80,81,86,89,91 |
| 2000085 | 1085 | SP孙武 | 英雄(typeId=1) | 2 | 72/5 | 91 |
| 2000086 | 1086 | 李牧 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000087 | 1087 | 刘备 | 英雄(typeId=1) | 2 | 72/5 | 90 |
| 2000088 | 1088 | 荆轲 | 英雄(typeId=1) | 2/3 | 72/5 | 26,56,64,70,81,86,88,89,91 |
| 2000089 | 1089 | 小乔 | 英雄(typeId=1) | 2/3 | 72/5 | 80,81,86,89,91 |
| 2000090 | 1090 | 勾践 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000094 | 1094 | 刘彻 | 英雄(typeId=1) | 2 | 72/5 | 90 |
| 2000095 | 1095 | 大乔 | 英雄(typeId=1) | 2/3 | 72/5 | 80,81,86,89,91 |
| 2000096 | 1096 | SP花木兰 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000097 | 1097 | 程咬金 | 英雄(typeId=1) | 2/3 | 72/5 | 13,27,37,49,57,65,71,82,87,92 |
| 2000099 | 1099 | 张辽 | 英雄(typeId=1) | 2/3 | 72/5 | 80,81,86,89,91 |
| 2000100 | 1100 | 夫差 | 英雄(typeId=1) | 2 | 72/5 | 27,57,65,71,82,87,92 |
| 2000101 | 1101 | 钟无艳 | 英雄(typeId=1) | 2 | 72/5 | 27,37,49,57,65,71,82,87,92 |
| 2000108 | 1108 | 李世民 | 英雄(typeId=1) | 2 | 72/5 | 90 |
| 2000109 | 1109 | 孙策 | 英雄(typeId=1) | 2/3 | 72/5 | 80,81,86,89,91 |
| 2000111 | 1111 | 狄仁杰 | 英雄(typeId=1) | 2 | 72/5 | 27,49,57,65,71,82,87,92 |
| 2000112 | 1112 | SP吕布 | 英雄(typeId=1) | 2 | 72/5 | 86,89,91 |
| 2000114 | 1114 | 卫子夫 | 英雄(typeId=1) | 2 | 72/5 | 87,92 |
| 2000117 | 1117 | 刘邦 | 英雄(typeId=1) | 2 | 72/5 | 90 |
| 2000120 | 1120 | 薛仁贵 | 英雄(typeId=1) | 2 | 72/5 | 87,92 |
| 2000126 | 1126 | 观星·诸葛亮 | 英雄(typeId=1) | 2 | 72/5 | 90 |
| 2000129 | 1129 | 卓文君 | 英雄(typeId=1) | 2 | 72/5 | 87,92 |
| 2000135 | 1135 | 甄姬 | 英雄(typeId=1) | 2 | 72/5 | 89,91 |
| 2000153 | 1153 | 霍去病 | 英雄(typeId=1) | 2 | 72/5 | 90 |
| 2000154 | 1154 | 陆逊 | 英雄(typeId=1) | 2 | 72/5 | 86,89,91 |
| 2000155 | 1155 | 扁鹊 | 英雄(typeId=1) | 2 | 72/5 | 89,91 |
| 2000156 | 1156 | 太平公主 | 英雄(typeId=1) | 2 | 72/5 | 87,92 |
| 2000160 | 1160 | 姬发 | 英雄(typeId=1) | 2 | 72/5 | 89,91 |
| 2000162 | 1162 | 卫青 | 英雄(typeId=1) | 2 | 72/5 | 89,91 |
| 2000163 | 1163 | 奢香夫人 | 英雄(typeId=1) | 2 | 72/5 | 89,91 |
| 2000168 | 1168 | 太史慈 | 英雄(typeId=1) | 2 | 72/5 | 92 |
| 2000183 | 1183 | 公孙昔 | 英雄(typeId=1) | 2 | 72/5 | 89,91 |
| 2000184 | 1184 | 谢道韫 | 英雄(typeId=1) | 2 | 72/5 | 92 |
| 2000186 | 1186 | 张角 | 英雄(typeId=1) | 2 | 72/5 | 89,91 |
| 2000188 | 1188 | 美人·虞姬 | 英雄(typeId=1) | 2 | 72/5 | 91 |
| 2000189 | 1189 | 郑和 | 英雄(typeId=1) | 2 | 72/5 | 92 |
| 2000303 | 1303 | 马云禄 | 英雄(typeId=1) | 2 | 72/5 | 92 |
| 2020005 | 20005 | 怒火猛攻 | 技能(typeId=2) | 3 | 70/5 | 11 |
| 2020012 | 20012 | 沉默誓言 | 技能(typeId=2) | 2 | 70/5 | 32 |
| 2020022 | 20022 | 孤注一掷 | 技能(typeId=2) | 2 | 70/5 | 32 |
| 2020023 | 20023 | 狂怒血脉 | 技能(typeId=2) | 2 | 70/5 | 32 |
| 2020029 | 20029 | 胜利军规 | 技能(typeId=2) | 2 | 70/5 | 32 |
| 2020046 | 20046 | 敏锐洞察 | 技能(typeId=2) | 2 | 70/5 | 32 |
| 2020064 | 20064 | 胜利的代价 | 技能(typeId=2) | 2 | 70/5 | 32 |
| 2020072 | 20072 | 弱点进攻 | 技能(typeId=2) | 3 | 70/5 | 11 |
| 2020073 | 20073 | 侵蚀之焰 | 技能(typeId=2) | 2 | 70/5 | 32 |
| 2020079 | 20079 | 波澜攻势 | 技能(typeId=2) | 2 | 70/5 | 32 |
| 2020159 | 20159 | 沸腾战吼 | 技能(typeId=2) | 3 | 70/5 | 11 |
| 2020201 | 20201 | 伏虎定邦 | 技能(typeId=2) | 2 | 70/5 | 32 |

