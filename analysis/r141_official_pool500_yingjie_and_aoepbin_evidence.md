# Round 141（2026-12-29）：官方英杰池 500 纠错/对齐（D18b，实机）+ AOEPBIN 阻塞复核（D9/D18b）

## 1. 关键发现：官方英杰招募池 = 500（此前“官方无 type=8 池”系误判）

- 官方 `assets/res/main/protobuf/cfg/pbin_story/data_story_65535/HeroRecruitGeneralPool_replace.pbin`（330 行，155248B，APK 与设备副本一致）含 **type=8（HRPT_YingJieRecruit）** 行：
  `{1:500, 2:8, 8:{3:1, 4:5, 5:2055}, 11:1000, 12:'传奇英杰', 13:'每次普通招募获得10点技能点，并赠送随机英雄或技能', 15:4997, 16:26, 18:10, 19:'ui_n_menuhero', 20:'legend', 28:3, 36:200, 38:1, 40:99999, 50:1026}`
  → 官方池 id **500**、名称 **传奇英杰**、消耗 **2055 券单抽 1 / 五连 5**（f8 的 3=单抽价、4=五连价、5=道具 2055）、featured **26 赵云**（f16=26、f50=1026）、每次 10 技能点（f18）、每日上限 **200**（f36）、f11=1000/f15=4997/f19=ui_n_menuhero/f20=legend/f28=3/f38=1/f40=99999。**该行无 f39 保底/概率文本**。
- 同一 `65535` 的 `HeroRecruitGeneralConfig_replace.pbin` 有 **57 行「传奇英杰」**：heroId **1–56 + 154（陆逊）**（如 15=传奇英杰武则天、26=传奇英杰赵云、154=传奇英杰陆逊）。
- 为什么之前误判：客户端跑 story-1004，其 `data_story_1004/HeroRecruitGeneralPool_replace.pbin` 只有 115 行，**不含 500 行**；R98/R99 只在 story-1004 表里查出无 type=8 → 自建了 700（type=8、name=英杰招募、field16=52、featured 15 女帝）。官方行实际在 story-65535 表（330 行）中。R42 曾试切 story 65535 失败回滚，所以此前未看到该表。
- 结论：D18b 的 **池 id / 名称 / 价格 / 封面 / 每日上限 / 57 英杰名单** 可对齐官方；**抽取概率、保底、优先顺序** 官方表与抓包未给出 → 仍自建 ⚠️。

## 2. 实现

- 热更表：`analysis/r141_patch_pool500_yingjie.py` 读取 65535 表 row 500 **原始字节**，把 `server/hotfix/HeroRecruitGeneralPool_replace.pbin` 中旧 700 行删除、追加官方 500 行（其余 118 行原样保留：story-1004 原行 + 201–203 + 文案补丁）。结果 119 行、88664B、md5 `9301dd1d5f3612e75751267a6407da42`（旧表 md5 见 `analysis/_hotfix_before_r141_pool500.pbin`）。客户端启动/登录经 **1379 `ActivityConfigureUpdateNtf(hotfix HeroRecruitGeneralPool_replace.pbin)`** 写入 story-1004 overlay。
- `server/hero_recruit.py`：
  - `YINGJIE_POOL_ID = 500`（原 700）；`YINGJIE_TICKET_ITEM = 2055`；
  - `YINGJIE_HERO_IDS` 扩为官方 **57** 名：前 20 为 R99「传奇殿堂实机枚举」优先顺序（15,154,22,23,27,13,14,40,12,10,30,3,28,26,6,1,31,9,4,2），其余 37 按官方表序追加（5,7,8,11,16,17,18,19,20,21,24,25,29,32,…,56）；
  - `POOL_GROUP[500]=1026`（featured 26 赵云；原 700:1015）、`POOL_NAMES[500]="传奇英杰"`、`POOL_COST_CFG[500]={"item":2055,"single":1,"five":5}`、`MISSING_GROUP_POOL_IDS` 中 700→500（池预览走 pool-specific，含 2000026 赵云 + 2000015 女帝等）；
  - `DISPLAY_POOL_IDS` 经常量自动变为含 500；1288/1481 列出 500、不再有 700；`recruit_hero`/`_draw_one`/`_draw_yingjie` 的英杰判断仍用 `YINGJIE_POOL_ID`，逻辑不变（单抽 1 券、五连 5 券、优先未拥有、激活 `is_collector_hero` + 属性点 10、已拥有转信物）。
- 单测（169→170 项 OK）：新增 `test_yingjie_official_pool500_config_round141`——常量/57 名单断言；热更表 row 500 逐字段（2=8、8={3:1,4:5,5:2055}、11=1000、12=传奇英杰、13 原文、15=4997、16=26、18=10、19/20、28=3、36=200、38=1、40=99999、50=1026）且 700 已删、600/201 保留；单抽池 500 → 女帝 1015、2055 5→4、`is_collector_hero` + `attr_point=10`；1288/1481 含 500 不含 700；1337 含 2000026/2000015；552 extroInfo 含 500。既有 yingjie 测试的 `RecruitHero` note/列表/预览断言改为 500（仍首抽女帝 1015、五连 5 名未拥有）。

## 3. 实机（官方池 500；图 558–559；`analysis/r141_pool500_live_log.txt` 22 行）

- 恢复干净档（15 英雄/14 技能/`extroByPool` 仅 201/金币 1000000019）；注入 `items["2055"]=5`（干净档无 2055 券，沙盒 `NEAR_INFINITE_ITEMS` 只补 2005/2025/39002/39003），重启。
- **11:45:45 登录**：`Login_C2S` → `552 (8961B)` → `1379 (73583 bytes) ActivityConfigureUpdateNtf(hotfix HeroRecruitGeneralPool_replace.pbin)`；设备 overlay `res/cfg/protobuf/cfg/pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin` md5=`9301dd1d5f3612e75751267a6407da42`、88664B（与服务器新表一致）；logcat `[UpdateConfigMgr] update finish`。
- 回到主城再进招募：**11:46:39** `1287` → `1288 (315 bytes)`（含池 500）。
- 页面（图 558/r2104）：左侧首个页签 **「传奇英杰 活动 可招募 5」**（名称来自官方 row 500 f12；可招募数=2055 券数）；选中后底部按钮「英杰招募 1（券）」；底部官方文案 **「每次传奇英杰招募必赠 传奇 英雄并激活该英雄的 传奇英杰状态」**、右下 **「今日招募次数上限：200」**（官方 f36=200）；封面/立绘为官方 field16=26（赵云）对应 poster/legend 资源。
- 券为 0 时先验证客户端拦截：点「英杰招募」弹出「传奇英杰招募券不足——在传奇殿堂界面中消耗传说信物兑换更多招募券。前往」（r2103，客户端本地检查，未发 492）。
- 注入 5 券后点击「英杰招募」→ 11:47:38 **`492 body=17 38004001100120001808480008f4035000`** → 日志：
  `RecruitHero pool=500 x1 free=False spentSilver=0 spentGold=0 spentItem={'item_id': 2055, 'amount': 1} spentRes={'resource_id': 0, 'amount': 0} newHeroes=[154] orange=1 pity=0 skillPoint+10 pulls=[[(1154, 1)]] continueReq=0 continueAct=1 continueStop=False limitStop=False specialHero=0 … tenEpic=[] fiveLegend=[]`
  → `493 (41 bytes) hex=001308ed0310162885d2a4ffab3430d0d2a4ffab340a0e0a05088209100110cbd2a4ffab34180a5001`（pulls `[(1154,1)]` + gainedSkillPoint 10）→ `552 (9296 bytes)`。
- 客户端进入 `PopupBox_NewHeroN` + `Menu_HeroLotteryVideo`；展示页（图 559/r2106）：**「获得英雄陆逊」「陆逊已激活传奇英杰状态」**、陆逊 5★、**英杰** 标签（因女帝 15 已拥有，优先未拥有顺序首位为 154 陆逊）。
- 存档：`extroByPool["500"]={"gainedOrange":1,"totalRecruitCnt":1,"sinceOrange":0,"sincePurple":0,"pityOrange":0,"specialGranted":false}`；`items["2055"]=4`；英雄 15→16（含 154）；`hero154={"id":154,"star_level":5,"is_collector_hero":true,"attr_point":10,"level":1}`；`skill_points` 1350→1360；金币不变。
- 552：池 500 `beforeO0/nextO25/beforeP0/nextP5、gained1、idx1`；池 600 仍 `0/25、0/5`；池 201 保持 `2/23、2/3`。
- **重登保持**：11:48:19 重启后 `Login_C2S` → `552 (9265B)` → `1379 (73583B)`；存档 `extroByPool.500` 同值、2055=4、英雄 16、陆逊英杰状态/属性点 10 保持；552 池 500 `0/25、0/5、gained1、idx1`。
- 恢复干净档 → **11:48:51** 重连；干净档：15 英雄/14 技能/无 154/无 2055/`extroByPool` 仅 201/金币 1000000019。
- 日志摘录：`analysis/r141_pool500_live_log.txt`（22 行：11:45 登录+1379、11:46:28 多次 552、1287/1288、11:47:22 登录+1379、492/RecruitHero/493/552、11:48:19 重登、11:48:51 恢复干净档）。

## 4. AOEPBIN 阻塞复核（D9 官方阈值/奖励、D18b CollectorHeroConfData）

- **文件与容器**：`AtlasRewardData.pbin`（600B）与 `CollectorHeroConfData.pbin`（25215B）在 APK 与设备缓存（`/data/data/com.chongfn.tmaoe/files/doc/ifs/res/main/protobuf/cfg/pbin/`）**md5 完全一致**（`a261e7252f6b25b8b1cea40173566281` / `803f3ab697b6f89995143053b44fdd4f`），均为 AOEPBIN(AES-256-GCM) 容器，无明文缓存。
- **头部结构**（两文件一致）：64 字节头 `AOEPBIN\0` + version=1 + algorithm=1 + container/flags + headerSize=0x40 + keyId=1 + plain payload len（Atlas 0x208=520 / Collector 0x622f=25135）+ stored payload len（0x218=536 / 0x623f=25151 = plain+16B GCM tag）+ 16 字节 fileSalt（Atlas `9ea2c57ce434de6798b3c813fac6b1df`、Collector `b7c3d9d8215ef2e60e76c602766a2697`）+ 8 字节保留 0；物理长度 = 64 + stored。
- **密钥来源**（`global-metadata.dat` 字符串/类型）：`PbinKeyProvider.InstallServerToken/ClearServerToken/GetBaseKey/GetKeyMaterial`、`PbinKeyDerivation.DeriveServerBaseKey/DeriveBaseKey/DeriveFileKey/Hkdf`；报错串：`PBIN key material must have 23 int32 elements.`、`AOE-PBIN-SERVER-ROOT-v1`、`AOE-PBIN-AESGCM-v1`、`AOE-PBIN-AAD-v1`、`PBIN server credential is not available before login.`、`Production PBIN requires a server credential.`、`Invalid server configuration credential.`、`Server configuration credential changed during session.` → 需**官方登录下发的服务器凭证**派生；沙盒服务端/APK/`config.json`/`local-server.json`/PlayerPrefs 均无该凭证（grep 无命中）。
- **运行时内存扫描**（Frida 17.17 attach pid 23683；x64 进程内 arm64 libil2cpp 由 Houdini 翻译，Frida 只能读写内存、不能调用 arm64 IL2CPP 函数）：
  - 打开「招募豪礼 → 进度豪礼」后扫描全部 rw- 区间 **12,869 MB / 5,063 区间**（脚本 `analysis/r141_frida_scan.py`；输出 `r141_memscan1/2/3.out`）：解密表头 `table_AtlasRewardData\n`、`com.tencent.nk.xlsRes.table_AtlasRewardData\n`、`table_CollectorHeroConfData\n`、`table_HeroSkillQualityConf\n` **全部 0 命中**；仅命中 IL2CPP 类型名字符串 `com.tencent.nk.xlsRes.table_AtlasRewardData` 与内存中的 `AOEPBIN` 密文缓冲（如 `0x746108f956b0` 起 600B 级 AOEPBIN 头）。
  - Lua 堆 1GB（`0x4f14c000000–0x4f18c000000`，base `0x4f14c000000`）已导出为 `analysis/mem23/arena.bin`（仅本地，不入库）：内含 interned 字段名 `rewardId/quality/num/questName/questItem/AQI_heroAndSkill` 与脚本常量；`showCfg` 行对象来自 C# 配置层，未发现 `rewardId` 为键的 Lua 行表；明文表在解析后即释放。
  - 结论：**无法从运行时内存/已解码缓存取得官方 `AtlasRewardData.num/rewardId` 或 `CollectorHeroConfData` 行**；且 `Menu_HeroCollect` 的列表数字（`cur/num`、顶部 26/10、3/19、行标签 1..5/1,2,3,5,8）均来自服务端 `userAttr.heroInfo.atlasTask`（`HeroCollectData.lua` L20–107 + `Menu_HeroCollect.lua` L242–292/L610–640 反汇编确认），UI 不显示官方 `num`；奖励图标来自官方 `rewardId`，但点击该图标实际发送 1466 领取（本次误触日志 11:38:33 `GrantAtlasReward id=3 granted=[{'id': 30137, 'n': 1}]`），自建 30137 图标（金色卷纹徽记）与官方行图标（金/紫胡须头像币）不一致。
- **`CollectorHeroConfData` 字段**（`ResHero.pb` 的 `CollectorHeroConf` schema）：`id, portraitFrame, numProps(NumPropFactor), desc, itemId, portraitId, itemNum, cardId, skillPoints, effectIndex, videoPath, sortIndex, portraitEffect, isCollect, battleHeadFrame, headFrame` → 是每名传奇英杰的**殿堂/激活配置**（头像框、视频、激活奖励 itemId/itemNum/cardId/技能点、排序等），**不含招募池 id/概率/价格/保底**。即使解密也不能得到英杰池规则；英杰池规则来自 `HeroRecruitGeneralPool`（R141 已在 story-65535 找到官方 500 行）。D18b 的官方池对齐因此不依赖 AOEPBIN 解密。
- **D9 仍 ⚠️**：官方 `AtlasRewardData` 的 `num`（档位阈值）与 `rewardId`（奖励道具身份）仍不可读 → 自建档位/奖励保持不变；本轮回滚了误触的 id=3 领取，干净档 `items 30137=2 / 30136=2` 恢复。

## 5. 边界（如实）

- 官方池 500 的**概率/保底/优先顺序**：官方行无 f39，抓包未覆盖英杰池 → 现仍为自建（单抽 1 券/五连 5 券、按 `YINGJIE_HERO_IDS` 优先未拥有、必得 1 名英杰、激活 `is_collector_hero`+10 属性点）；「每次必赠传奇英雄」为官方页面文案，服务端实现与其一致（每抽必得 1 英杰）但概率分布非官方。
- 「今日招募次数上限：200」为客户端按官方 f36=200 展示；服务端**未强制** 200 次/日上限（未在本轮实现，记为遗留）。
- 官方 500 行仅在 **story-65535 表**；story-1004 原本无该行，依赖本服 **1379 热更**把 500 行并入 story-1004 overlay（未修改的官方 story-1004 客户端不会出现该池）；R42 曾试切 story-65535 失败回滚，本轮未切 story。
- 五连按钮：客户端对 `HRPT_YingJieRecruit` 隐藏五连入口（沿用 R99/R101 观察），五连仅协议/单测；本轮实机仅单抽。
- 英杰视频/新英雄弹窗/「英杰」标签为客户端按官方配置渲染（陆逊 154 因女帝 15 已拥有而成为首位未拥有）；`YINGJIE_HERO_IDS` 前 20 优先顺序是自建（官方 57 名单集合已对齐）。
- 完整 57 名英杰中其余 37 名（如 5/7/8/11/16…）尚未逐一实机激活验证；`_activate_collector` +10 属性点/`is_collector_hero` 对 154 已实机成立。
- D9 官方阈值/奖励、D10 心愿、D13 悬项（1031/244、属性点 +0/+20）、D15/D16 本轮未推进（AOEPBIN 复核占用时间）；下一批继续。

## 6. 证据与下一批

- 证据：本文件；`analysis/r141_pool500_live_log.txt`（22 行）；`analysis/r141_patch_pool500_yingjie.py`；`analysis/_hotfix_before_r141_pool500.pbin`（改前热更表）；`analysis/r141_frida_scan.py`、`analysis/r141_memscan1/2/3.out`（内存扫描）；`analysis/r141_maps.txt`（进程 maps）；`analysis/mem23/arena.bin`（1GB Lua 堆，仅本地）；截图 558（`docs/screenshots/558-r141-official-pool500-chuanqiyingjie-page-r2104.png`）、559（`docs/screenshots/559-r141-official-pool500-luxun-collector-activated-r2106.png`）。
- 文档：清单 D18/D18b/D9 行与 §CS Round 141；README §112；update-record §137；`analysis/d18_collector_evidence.md` 补 R141 更正；`analysis/d9_herocollect_evidence.md` 补 AOEPBIN 复核结论。
- 下一批：D9 官方奖励/阈值（AOEPBIN 保持 ⚠️；可尝试官方 rewardId 图标→item 匹配或从 65535 表找替换）；D10 心愿配置缺失复核；D13 悬项（1031/244、属性点 +0/+20）；D15/D16 天赋装备；英杰每日上限 200 服务端强制（可选）。
