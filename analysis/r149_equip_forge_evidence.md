# Round 149（2026-12-29）：D16 装备锻造实机闭环——装备锻造 UI 打开 + 492 武器池锻造（扣秘银/白云母 → 官方装备集 → heroArmsInfo(190) → 装备列表已拥有）

## 0. 结论

- **D16 装备锻造从「UI 打不开」推进到实机闭环**（图 668–680）：
  1. `Menu_EquipageMakeLottery`（装备锻造）成功打开并稳定停留：材料堆/火炉/NPC、左上「锻造方案 善工利器」、右侧转盘「震天白虹剑·随机获得各种装备」、右上礼盒 0/20、左下「打铁学徒1」、底部「材料需求 0/10 / 快速填充 / 锻造工艺」全部渲染。
  2. 顶栏 **秘银 / 白云母** 显示注入的 500 / 500；点「快速填充」→ 两堆材料 5 + 5、材料需求 **10/10**（绿）、中间按钮变「锻造」。
  3. 点「锻造」→ 客户端发 **492 RecruitHero_C2S**（`poolId=10001`，`poolType=20`，`payMode=4`，`field12 weaponCostInfo=[{25032 白云母:5},{25031 秘银:5}]`）→ 打铁过场动画 → `Menu_EquipageMakeSucc`（锻造台，可再次锻造）；**顶栏材料实时扣减 500→495→490**。
  4. 服务端新分支写入装备实例并 552 下发 `userAttr.heroArmsInfo(190)` → 铁匠铺「装备列表」(`Menu_Equipage`) 里 **凌天凤冠 / 百里剑 显示为已拥有**（彩色选中、其余四件灰色未拥有）；客户端冷启动重登后仍保留。
- **根因链（R148 未闭环 → R149 闭环）**：
  1. 1379 热更表（138 行、含 10001–10019）**需客户端冷启动才生效**（R148 只重连未冷启动）。
  2. `1288` 的 `WeaponRookiePoolInfo`（field9 常驻 / field10 限时）中 `openTimeSpePoint(3)` / `durationTime(4)` 必须与 `TimeLimitRecruitInfo` 同口径：**秒 / 小时**。R148 给 field10 填毫秒/秒、field9 缺时间 → 客户端判全部锻造池“未开放” → 仍报 `拉取奖池 服务器下发数据为空` 自关。R149 统一为 `open=now-3600(秒)`、`duration=720(小时)`，field9 同样补 3/4。
  3. 552 需同时下发 **`userAttr.heroArmsInfo(190)`** 与 **`heroWeaponInfo(152)`** 合法结构（R148 缺 → 开页即读空）。
- **回归教训（已修复并验证）**：把 10001–10019 混入 `1288 field1` 会污染**英雄招募页**（页签全变成「坐钓龙泉」、副标题错乱为“必得指定意向命定”、背景立绘空白，r2363/r2364）。field1 必须保持 46 条英雄池；装备锻造只依赖 field9/10 + 热更表 + 552。回退 field1 后：招募页恢复（r2365）、装备锻造仍正常打开（r2368）。

## 1. 材料定位（秘银 / 白云母）

- `CoinType`（`analysis/apk_net_pb/ResKeywords.pb`）：`CT_WeaponRecruitCoin=35`（武器打造币）、`CT_WeaponRecruitCommonCoin=36`（武器通用打造币）——注入 coins 35/36=1000 后顶栏仍 0/0 → **不是**锻造材料。
- `ItemConfData.pbin` 原始行（f10/f11/f12 名称、f13 描述）：
  - **25031 秘银**（type 198，q5，描述“锻造装备的材料之一”）
  - **25032 白云母**（type 198，q5，同描述）
  - （25033 玄铁精金，type 198，限时池 f76 的额外材料）
- `HeroArmsMiscConf` f43：“使用<color=#ffc766>秘银</color>和<color=#ffc766>白云母</color>两种装备材料，<color=#ffc766>调配配比</color>使总材料数达到<color=#ffc766>10个</color>时开启一次锻造，等待一段时间后即可收获一件随机装备”；f45 装备精炼/碎片；f46 雕纹（熔火石 25034/乌金陨铁 25035）；f47 符文石。
- 注入 `items[25031]=500、items[25032]=500` → 装备锻造顶栏 **秘银 500 / 白云母 500**（r2337），证明材料 ID 正确。

## 2. 官方奖池配置（`server/equip_forge_pools.json`，`analysis/r149_build_equip_pools.py` 生成）

数据源：`server/hotfix/HeroRecruitGeneralPool_replace.pbin` 10001–10019（type 20 常驻 / 21 限时）+ `analysis/decrypted_pbin/HeroArmsConf.pbin`。

| 池 | 名称 | type | f76 材料要求 | f78 装备集 |
|---|---|---|---|---|
| 10001 | 善工利器 | 20 | 25031/25032，总 10，单种 ≤50 | 200050 百里剑、200051 太阿剑、200052 凌天凤冠、200053 六韬讲义、200055 徐氏残虹、200056 丈八蛇矛辟岳（均 q4） |
| 10002 | 大匠用材 | 20 | 同上 | 同上（“30次必得随机命定”） |
| 10003–10019 | 断玉熔金…坐钓龙泉 | 21 | 25031/25032 + 25033（f76.4/5/6=5/25） | f78 为空（官方装备集在 `GeneralLotteryPoolConf` AOEPBIN 不可读） |

- 池 10001 其余字段：f8 `{1:15,3:198,4:928}`（官方货币成本原字段，R149 未使用；实机锻造只扣材料、不扣银币）、f11=1000、f15 展示 id、f19=`ui_n_menuequipage`、f20 框、f36=200、f80 说明。
- 概率/保底/命定/幸运值：`GeneralLotteryPoolConf/Control`、`LotteryMiscConf`、`OnlineLotteryConfData`、`WeaponLuckyModeConf`（部分可读 2 行）等官方逐件权重不可读 → R149 自建规则 ⚠️：
  - 常驻 10001/10002：从 f78 官方 6 件**等概率**（各 1/6）随机 1 件；
  - 限时池 10003–10019：官方装备集未还原 → **拒绝且不扣材料**；
  - 打铁学徒礼盒（`WeaponRecruitGiftData` 3 行：{1:1,2:20,3:3000116}/{2:25}/{3:30}）：552 field44/45/48 已按 `recruitCnt/total/gift=total%20` 下发并持久化；界面「礼盒 0/20」在 2 次锻造后**未观察到达标变化**（可能还依赖未还原字段/配置）⚠️。

## 3. 协议抓包与实机时间线（2026-12-29）

- 492 请求体（14:25:05、14:25:59、14:30:06、14:35:52 均同，33 字节）：
  `100158004004181462100a06100508c8c3010a06100508c7c30108914e68003800`
  解码：`{1: 10001, 2: 1, 3: 20, 7: 0, 8: 4, 11: 0, 12: [{1:25032, 2:5},{1:25031, 2:5}], 13: 0}`（field12=ItemArray weaponCostInfo）。
- 时间线（服务端日志 `analysis/r149_equip_forge_live_log.txt` 174 行；客户端 logcat 见 `r149_equip_forge_live_logcat.txt`，因 logcat 环形缓冲被大量 1879/性能日志冲刷，仅保留到 14:39 之后的 6 行关键项，其余为当时实机观察）：

| 时间 | 事件 | 截图 |
|---|---|---|
| 14:12:51 | 冷启动客户端；1379 推 hotfix 79,228B（设备覆盖文件 md5 `60c5bf5c17b83a855ea52f4192de77af` = 本地 138 行表，含 10001–10019） | — |
| 14:15:34 | 冷启动后首次开装备锻造：仍 `拉取奖池 数据为空` 自关（此时 field9 缺时间、field10 毫秒/秒） | — |
| 14:17:22 | 552 补 190/152 空结构后仍为空 | — |
| 14:19:52 | **field9/10 改秒/小时** → `Menu_EquipageMakeLottery` 打开不再关闭 | 668/r2334 |
| 14:20:44 | 注入 25031/25032=500 → 重连；顶栏秘银/白云母 500/500 | 669/r2337 |
| 14:24:59 | 点「快速填充」(945,1015) → 材料 5+5、需求 10/10、按钮「锻造」 | 670/r2339 |
| 14:25:05 | 点「锻造」(955,965) → 492（旧服务端误走普通招募，扣 198 银币）；打铁过场 | 671/r2340 |
| 14:25:17 | `Open stack UI Menu_EquipageMakeSucc`（锻造台） | 672/r2341 |
| 14:30:06 | **equip_forge 上线后**：492 → `EquipForge pool=10001(善工利器) spent={25032:5,25031:5} -> arm uniqueId=1 confId=200052(凌天凤冠) totalWeaponRecruitCnt=1 giftCount=1`；493(23B)+552(10942B) | — |
| 14:30:19 | `Menu_EquipageMakeSucc` 锻造台，顶栏 **495/495**（材料已扣） | 673/r2346 |
| 14:32:45 | 冷启动客户端；14:33:05 重登（552 带 hero_arms） | — |
| 14:34:29 | 铁匠铺「装备列表」→ `Menu_Equipage`：**凌天凤冠 已拥有**（金色选中；百里剑/太阿剑/六韬讲义/徐氏残虹灰色未拥有） | 675/r2357 |
| 14:35:52 | 第二次锻造：492 → `arm uniqueId=2 confId=200050(百里剑) totalWeaponRecruitCnt=2 giftCount=2` | — |
| 14:36:04 | 锻造台（顶栏 **490/490**，打铁锤击动画帧） | 674/r2360 |
| 14:36:38 | 装备列表：**百里剑 + 凌天凤冠 均已拥有**，其余四件灰色 | 676/r2362 |
| 14:37:25 | 招募页（field1=65 时）：页签全变「坐钓龙泉」、副标题“必得指定意向命定”、背景空白（回归证据） | 677/r2365 前为 r2363/r2364 |
| 14:38:20 | field1 回退 46 后重开招募页 → 恢复（传奇英杰/起航特选/周年心愿/新服心愿/神策心愿/赛季心愿，背景立绘正常） | 677/r2365 |
| 14:39:56 | field1=46 时装备锻造仍正常打开（490/490、材料 10/10 保留） | 678/r2368 |
| 14:41:46 | 恢复干净存档 `analysis/_save_before_r149_equip.json` 并重连 → 装备锻造 0/0、需求 0/10 | 679/r2369 |
| 14:42:21 | 退出铁匠铺回主城（金币 1,000,013,746 干净值） | 680/r2370 |

- 14:35:44 点「锻造工艺 >」弹出三项：**快速锻造 / 自动分解稀有碎片 / 锻造五次**（r2359 观察，R149 未实现）。
- 14:37:19 退出铁匠铺回主城时客户端 `ReturningPlayerMgr.lua:60 nil` 与聊天 `Panel_Chat.lua:336 nil` 为既有客户端日志，不影响流程。

## 4. 服务端实现（R149）

- `server/equip_forge.py`（新增）：
  - `load_pools()` 读 `server/equip_forge_pools.json`（`analysis/r149_build_equip_pools.py` 从官方表生成，非手写）。
  - `forge(p, fields, rng=None)`：解析 492 `field12 weaponCostInfo` → 校验池/材料（只允许池 f76 材料、总数=10、单种≤50、库存足够）→ 扣材料（`player_data.add_item(..., -n)`）→ 从池 f78 官方装备集等概率随机 `confId` → 生成 `{"uniqueId", "confId", "equippedHeroId": 0, "createdAt"}` 写入 `p.hero_arms`（`p.arms_next_uid` 递增）→ 更新 `p.hero_recruit.weaponRecruit[pool] = {recruitCnt, rewardIdSet}`、`totalWeaponRecruitCnt`、`weaponRecruitGiftCount = total % 20` → 返回 493 body（field10 payMode）+ 新装备信息。
  - 错误（不扣材料、不改存档）：`ITEM_NOT_ENOUGH` / `MATERIAL_TOTAL_MISMATCH` / `BAD_MATERIAL` / `MATERIAL_OVER_LIMIT` / `NO_MATERIAL` / `UNKNOWN_POOL` / `LIMITED_POOL_NOT_RESTORED`。
- `server/player_data.py`：
  - `Player` 新增 dataclass 字段 `hero_arms: list[dict]`、`arms_next_uid: int`（旧存档缺字段自动默认，`Player(**data)` 兼容）。
  - `build_user_attr`：`190` 由 R149 空结构改为 `_hero_arms_info(p)`（`arms_is_cleared(4001)=true` + 逐条 `proto_HeroArms{1:uniqueId,2:confId[,3:equippedHeroId]}`）；`152` 保持空 `weapons_is_cleared`。
  - 552 既有 `field44/45/48` 直接读 `weaponRecruit/totalWeaponRecruitCnt/weaponRecruitGiftCount`（R148 已实现，R149 由锻造写入）。
- `server/game_logic.py`：`492` 分支先判断 `equip_forge.is_weapon_pool(poolId)` 或带 `field12` → 走 `equip_forge.forge`；错误回 493 空 body（`error_code=1`，不保存）；成功保存并回 `493 + 552(RootAttrNtf)`，日志 `EquipForge pool=... spent=... -> arm uniqueId=... confId=...(名) totalWeaponRecruitCnt=... giftCount=...`。
- `server/hero_recruit.py`：`build_time_limit_pool_s2c` 修正 field9/10 时间单位为秒/小时；field1 保持 46 条。
- 数据：`server/equip_forge_pools.json`（19 池 + 6 件装备信息）；`server/hotfix/HeroRecruitGeneralPool_replace.pbin` 维持 R148 的 138 行。

## 5. 单测（180 → 184 项 OK）

- `Round148WeaponEquipPoolTests`（更新）：field9 增 `3=now-3600/4=720`；field10 `3=now-3600/4=720`（旧 `now*1000`/30 天秒数）；field1=46 + 不混入武器池（R149 回归教训写入注释）。
- `Round149EquipForgeTests`（新增 4 项）：
  1. `test_pool_config_round149`：19 池；10001/10002 type20/材料 25031,25032/总数 10/上限 50/装备集 6 件；10003 type21 断玉熔金 f78 空；装备名 凌天凤冠/百里剑。
  2. `test_forge_success_consumes_materials_adds_arm_and_552`：492 → [493,552]；493 payMode=4；扣 5+5、不扣 7003/银币；arm uniqueId=1/confId∈六件；552 190 清缓存+arm、152 存在、heroRecruit 44/45/48；存档重载 + 重登 552 仍带装备。
  3. `test_forge_second_arm_and_ratios`：第一次 5+5（10001）、第二次 10+0（10002，单种 10 合法）；uniqueId 1→2；552 44 两池各 1、45=2、48=2、190 两条。
  4. `test_forge_rejections_do_not_deduct`：7 种拒绝（ITEM_NOT_ENOUGH / MATERIAL_TOTAL_MISMATCH / BAD_MATERIAL / MATERIAL_OVER_LIMIT / LIMITED_POOL_NOT_RESTORED / UNKNOWN_POOL / NO_MATERIAL）→ 493 error、仅 1 条回复、材料/装备/游标不变。
- 全量 `python -m unittest discover -s server\tests` → **Ran 184 tests … OK**；`run-tests.cmd` → **All tests passed**。

## 6. 边界与未完成（如实）

- **自建规则 ⚠️**：官方逐件概率/保底/命定（AOEPBIN）未还原 → 10001/10002 等概率 6 件；`giftCount` 采用 total % 20 的循环语义（WeaponRecruitGiftData 三档 20/25/30 的解锁与发奖未实现）；“打铁学徒 I/II…”等级推进与礼盒在界面上的变化未验证到（552 字段已发且持久化）。
- **限时池 10003–10019**：可显示在 1288 field10（开放时间自建），但 f78 装备集在 AOEPBIN → 服务端明确拒绝（`LIMITED_POOL_NOT_RESTORED`，不扣材料），未做假成功。
- **锻造工艺**：快速锻造 / 自动分解稀有碎片 / 锻造五次（r2359 弹窗）未实现。
- **装备系统其余**：装备穿戴/卸下（2966/2968、2628/2630 属武器）、精炼、符文石合成、重置、分解、拓印、雕纹、装备碎片、`heroWeaponInfo`（神兵）、坐骑/皮肤/觉醒/将印均未实现；`Menu_EquipageMakeSucc` 成功界面仅播打铁动画+可再次锻造，未观察到独立“获得装备”卡片（装备结果以 552 190 + 装备列表已拥有体现）。
- **材料测试注入**：测试期间注入 `25031/25032=500`（及 R148 遗留的 25012/25015/25034–25037=100、coins 35/36=1000、误走普通招募产生的 22065/22068 与 198×3 银币消耗）；**测试后已恢复** `analysis/_save_before_r149_equip.json` 并核对：15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / 无 talents / 无 weaponRecruit / 无 hero_arms / 无 coins 35/36 / 无 25031/25032，`wish_season.json=10087`。干净态截图 679/680。
- **客户端缓存边界**：field1=65 时已打开的招募页在重连后仍显示旧数据，关闭重开才刷新（r2365 验证）；铁匠铺在 `锻造台` 退场后偶发黑底简化版（仅「装备锻造」图标），冷启动恢复 3D 场景（r2352→r2356）。
- **logcat 轮转**：大量 1879/性能日志把 logcat 环形缓冲冲掉，14:12–14:38 的客户端关键行未全量落盘；以截图 + 服务端日志（174 行）+ 实机观察为准。

## 7. 证据文件

- 截图：`docs/screenshots/` **668–680**（13 张）：
  668 装备锻造 UI 打开（r2334）、669 秘银/白云母 500/500（r2337）、670 快速填充 10/10（r2339）、671 打铁过场（r2340）、672 锻造台 MakeSucc（r2341）、673 锻造后 495/495（r2346）、674 锤击动画 490/490（r2360）、675 装备列表 凌天凤冠已拥有（r2357）、676 装备列表 百里剑+凌天凤冠已拥有（r2362）、677 招募页恢复（r2365）、678 field1=46 装备锻造仍可开（r2368）、679 干净态装备锻造 0/0（r2369）、680 干净态回主城（r2370）。
- 日志：`analysis/r149_equip_forge_live_log.txt`（174 行服务器关键行：1379 热更、1287/1288、492 请求体、EquipForge、493/552）、`analysis/r149_equip_forge_live_logcat.txt`（6 行客户端关键行：14:39 之后 Open stack IronShop/MakeLottery、552）。
- 脚本/数据：`analysis/r149_build_equip_pools.py` → `server/equip_forge_pools.json`；`server/equip_forge.py`；`analysis/r149_update_docs.py`。
- 干净存档备份：`analysis/_save_before_r149_equip.json`（仅本地，不入镜像）。

## 8. 下一批

D16 续：装备穿戴/卸下（2966/2968）与装备列表详情、精炼/符文石合成/重置/分解、限时池装备集（若可从内存/热更还原）、锻造工艺（快速锻造/五次/自动分解）、打铁学徒礼盒与进度；→ 奖池推荐/复刻日历 → D13 1031/244/490 入口 → D17 剩余（1948/2936/1219/1905/1346/5999）→ D15 后续。
