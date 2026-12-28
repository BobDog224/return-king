# D8 奖池预览（milestoneInfo）调查证据 — Round 52 (2026-12-28)

## 1. 实机复现（本地测试客户端 com.chongfn.tmaoe）
命令（1920×1080）：
```
adb shell input tap 1765 1012          # 打开招募页（Menu_HeroLotteryMain_UGUI）
adb shell input tap 1675 208           # 点“奖池预览”
```
logcat（完整关键行）：
```
12-28 09:28:58.221 W/Unity (37933): [T:59.3][f:1486]LUA: Open stack UI, UIName: Menu_HeroLotteryMain_UGUI
12-28 09:29:06.889 E/Unity (37933): [T:68.0][f:1733]LUA: ./Module/HeroLottery/UI/Menu_HeroLotteryMain_UGUI.lua.bytes:2679: attempt to index a nil value (field 'milestoneInfo')
12-28 09:29:06.889 E/Unity (37933): 	./Module/HeroLottery/UI/Menu_HeroLotteryMain_UGUI.lua.bytes:2679: in function 'Module.HeroLottery.UI.Menu_HeroLotteryMain_UGUI.OnClickRewardBtn'
```
截图：`analysis/r360_b.png`（点击后界面）。

## 2. 点击前后网络包对照（server.log，09:28:55–09:29:12 全部 CSHeader）
- 09:28:56 打开招募页：`type=1287` → 服务端回 `1288`（357B）；随后只有聊天/心跳/ClientPerformance。
- 09:29:06 点击“奖池预览”前后：**没有任何新 C2S**（无 1337/1480/1802/其它请求；09:29:08 仅 `1416 ClientPerformance`、09:29:09 心跳）。
- 结论：OnClickRewardBtn 纯客户端读取本地数据，milestoneInfo 为 nil，不是缺某条请求的回包；若需补数据只能来自登录/场景同步（552/115 等）或客户端配置。

## 3. 协议静态搜索
`analysis/proto_decode` 全量 8268 条消息中，名为 `milestoneInfo` 的字段只有：
```
proto_UserAttr field 62 milestoneInfo -> proto_MilestoneInfo
```
`proto_MilestoneInfo` 无 `milestoneInfo` 子字段；`proto_HeroRecruit` 无 milestoneInfo 字段。
服务端 `player_data.build_user_attr` 已在 userAttr field 62 下发 19 条 `challengeInfo`（单测 `test_user_attr_world_fields`/`test_all_recruit_pools_and_milestone` 断言存在）；RootAttrNtf 5–6KB 正常解析（登录/主城/招募均正常）。
→ nil 并非“字段完全没下发”；候选：客户端 OnClickRewardBtn 读取的是另一个对象/表（例如客户端本地 UI 数据/配置表字段，而非 userAttr.milestoneInfo），或字段内容形状不满足其解析。

## 4. Frida（attach 路线）— 反调试证据
脚本：`analysis/frida_probe.py`、`analysis/frida_mods.py`（attach 运行中 pid，enumerateModules/exports）。
```
python analysis/frida_probe.py 36985
MSG {'t': 'count', 'n': 347}
MSG {'t': 'lua', 'mods': []}      # 347 个模块中无 lua/xlua 命名模块
alive=36985                        # 刚 attach 后瞬间仍存活
```
随后进程崩溃（logcat）：
```
09:27:25.789 I/crash_dump64: obtaining output fd from tombstoned
09:27:25.791 I/tombstoned: received crash request for pid 37021
09:27:25.791 I/crash_dump64: performing dump of process 36985 (target tid = 37021)
09:27:25.920 F/DEBUG: signal 11 (SIGSEGV), code 1 (SEGV_MAPERR), fault addr 0x00000000dead1007
```
`0xdead1007` 为人为哨兵值 → 客户端/保护壳检测到调试器（Frida attach）后主动崩溃；且 347 个模块中未见 `libxlua.so`（可能延迟加载/被保护），3 次 attach 后进程退出。
→ 在未绕过反调试前，Frida dump OnClickRewardBtn 的 milestoneInfo 对象不可行（可复现：attach 数秒后 SIGSEGV @0xdead1007）。

## 5. 脚本所在 bundle
- `grep -l Menu_HeroLotteryMain /data/.../bundle/lua/*.tba` 仅命中 `mgr__ui.tba`（UI 注册名）。
- 实际脚本 `Module/HeroLottery/UI/Menu_HeroLotteryMain_UGUI.lua.bytes` 不在可读明文 bundle：`modbundle_herolottery.tba` 仅 4 个明文 chunk（Pan_Main_*）；`modbundle_hero__ui.tba`（553KB/132 chunks）chunk 名/字符串被混淆（如 `ixjh|yny*...`，存在 12 字节重复块，非明文/非单字节 XOR/非简单单表替换）。
- `milestoneInfo` 明文在全部 lua tba 中 grep 不到（与字符串混淆一致）。

## 6. 结论（本轮层级）
已定位到：**纯客户端本地读取 + 报错发生在 Menu_HeroLotteryMain_UGUI.lua:2679 OnClickRewardBtn；网络侧无缺失请求；proto 层唯一 milestoneInfo 字段（userAttr.62）已下发且可解析；Frida 路线被 0xdead1007 反调试崩溃阻断；目标脚本位于混淆 tba**。
尚未拿到：OnClickRewardBtn 中 milestoneInfo 的真实对象/字段来源（需解混淆 tba 或绕过反调试 Frida/官方只读对照）。因此本轮未达到 A（修复）或完整 B（确切根因）。

---

# Round 57（2026-12-28）：D8 根因定位与修复（A 已达成）

## 1. 根因（确切字段来源与 nil 原因）
`Menu_HeroLotteryMain_UGUI.lua.bytes:2679 OnClickRewardBtn` 实际执行：
```lua
local lv = mgr.milestone:GetMilestoneHeroLevel(mgr.playerBaseInfo.milestoneInfo.milestoneId)
HeroLotteryUtil.ShowLotterRewardView(self.showCfg.id, ..., ..., lv)
```
- `mgr.playerBaseInfo.milestoneInfo` **不是** `userAttr.milestoneInfo`（552），而是客户端 `PlayerBaseInfoMgr` 在收到 **`MilestoneNtf`（协议号 682）** 时建立的表：
  `{ milestoneId=14, timeline=[16 条 MilestoneOpenTime], milestoneState=1, heroInitLevel={(1,1),(2,5),(3,10),(4,10),(5,15),(6,15),(7..44,20)} }`。
- 本地服务端此前**从未下发 682** → `mgr.playerBaseInfo.milestoneInfo == nil` → 2679 行读取 `.milestoneId` 报
  `attempt to index a nil value (field 'milestoneInfo')`。这与 552 中 `userAttr.milestoneInfo` 的形状无关（所以 Round 54 复刻 552 无效）。
- 修复：`server/player_data.py::build_milestone_ntf()` 逐字节复刻官方抓包 `682 gbody` 的首条 556 字节 MilestoneNtf
  （`sha256=3971ac8c0283af0bf27355d2f1449b45b133b5d2f31024d82251bc2c91d826d6` 与官方一致）；
  `server/game_logic.py`：登录在 552 后下发 682；`1287 GetTimeLimitRecruitPool` 先补发 682 再回 1288。
  实测仅登录下发会被清掉/丢失（10:04:50 登录有 682 → 10:05:57 点预览仍 nil），开页时补发后才稳定（10:07:31 682 → 10:07:41 打开）。

## 2. 取证方法（未用 Frida；root 只读 /proc/<pid>/mem）
- 设备：MuMu 模拟器，`adb -s emulator-5554 shell id` → uid=0(root)。
- 读内存：`adb exec-out dd if=/proc/<pid>/mem bs=... skip=<addr/bs> count=...`（bs=1M 读 1GB `[anon]` Lua 堆约 30s）。
  注意：读取后客户端数分钟内仍被反调试触发 `SIGSEGV @ 0xdead1007`，故按“启动→等登录→开招募页→扫描/整块转储→离线分析”一次完成；原始 1GB 转储仅本地保存，不入库。
- 扫描脚本：`analysis/search_mem.sh` + `analysis/regions.txt`（r-x 区域过滤）；Lua 堆区域为 1GB `[anon]`（本轮 0x34a68000000-0x34a6c8000000）。
- 离线解析：`analysis/dump_proto.py`（Lua 5.4 Proto 结构：+0 next, +8 tt, +16.. ints[9]={sizeupvalues,sizek,sizecode,sizelineinfo,sizep,sizelocvars,sizeabslineinfo,linedefined,lastlinedefined}, +56 ptrs[9]={k,code,p,upvalues,lineinfo,abslineinfo,locvars,source,gclist}；TValue 16B，字符串内容在 TString+24）。
- 关键内存命中（本轮 1GB 堆）：
  - `@./Module/HeroLottery/UI/Menu_HeroLotteryMain_UGUI.lua.bytes` 位于 arena+0x3be0bf8；
  - `OnClickRewardBtn` 位于 arena+0x3bcaae8；
  - 该脚本 165 个 Proto 中，`0x34a6bbd6180`（lines 2678–2681，k=10，code=16）常量表：
    `mgr, milestone, GetMilestoneHeroLevel, playerBaseInfo, milestoneInfo, milestoneId, HeroLotteryUtil, ShowLotterRewardView, showCfg, id`；
  - 反汇编（Lua 5.4）关键指令：
    `GETTABUP mgr` → `GETFIELD playerBaseInfo` → `GETFIELD milestoneInfo` → `GETFIELD milestoneId` →
    `SELF GetMilestoneHeroLevel` → `CALL` → `GETTABUP HeroLotteryUtil` → `GETFIELD ShowLotterRewardView` →
    `GETFIELD showCfg` → `GETFIELD id` → `CALL`；
  - `PlayerBaseInfoMgr.lua` 注册了 `ProtoId.MilestoneNtf -> self.OnMilestoneNtf`（`PlayerBaseInfoMgr:OnInit`，proto 0x34a6ad4fa00）；
  - `proto_MilestoneNtf`（cs_world.pb）字段：`1 milestoneId, 2 repeated MilestoneOpenTime timeline{1 milestoneId,2 openTime,3 closeTime}, 3 MilestoneState milestoneState, 4 repeated KeyValue32Pair heroInitLevel{1 key,2 value}`。

## 3. 官方抓包对照
`analysis/official_capture_big/10.0.2.15_47658__<official-ip-redacted>_21141.json` 第 96 条 `type=682`，`gbody=629B`，其中前 556B：
`08 0e` → milestoneId=14；`12 10 08 01 10 ... 18 ...` ×16 → timeline(milestoneId 1..16，open/close 2026-11-21..2027-05-20，其中 14 为 12-23 11:00~01-02 11:00，覆盖当前 12-28 测试时间)；
`18 01` → milestoneState=1；`22 04 08 01 10 01` … ×44 → heroInitLevel(1..44，key=14→20)。
用 `analysis/proto_decode.py --type MilestoneNtf --hex <first556>` 解码干净无 unknown；本地 `build_milestone_ntf()` 与之 `==`（556B，sha256 相同）。
（682 gbody 尾部 73B 为抓包截断/下一条消息头 `00 0c...`，不属于 MilestoneNtf，未下发。）

## 4. 实机验证（最终代码，干净重启 server + force-stop 启动 client）
server.log：
```
2026-12-28 10:06:36,089 Login_C2S ... uid=7116277387
2026-12-28 10:06:36,095 sent ? S2C type=682 (570 bytes) note=MilestoneNtf(id=14, timeline=16, state=1, heroInitLevel=44)
2026-12-28 10:07:31,039 sent ? S2C type=682 (570 bytes) note=MilestoneNtf(recruit refresh)
2026-12-28 10:07:31,039 sent ? S2C type=1288 (357 bytes) note=time-limit-recruit-pools
```
logcat：
```
12-28 10:07:32.340 W/Unity (20481): LUA: Open stack UI, UIName: Menu_HeroLotteryMain_UGUI
12-28 10:07:41.813 W/Unity (20481): LUA: Open stack UI, UIName: Menu_HeroLotteryReward
```
`grep OnClickRewardBtn|milestoneInfo` 无命中（修复前 10:05:57 同一操作报 `Menu_HeroLotteryMain_UGUI.lua.bytes:2679 ... nil (field 'milestoneInfo')`）。
截图：`docs/screenshots/168-d8-preview-opened-fixed.png`（奖池预览弹窗：标题/概率详情/显示已有数量/筛选）、`169-d8-preview-pool2-fixed.png`（切池后含“赛季标识”）。
**如实说明**：弹窗可正常打开且无 milestoneInfo 报错（A 达成）；预览列表条目在本次截图中为空，作为后续外观/数据项（候选：ShowLotterRewardView 数据/config 或 1337/1338 pool preview），不影响本次根因修复。

## 5. 单测
- 新增 `server/tests/test_protocol.py::MilestoneNtfTests::test_milestone_ntf_official_bytes_and_login_push`：校验 556B/sha256、fields(14/16/1/44)、登录顺序 `[552,682,109,182]`、1287 返回 `[682,1288]`。
- 更新 `test_login_emits_rootattr_then_login`、`test_mail_system`、`test_all_recruit_pools_and_milestone` 等 1287/登录断言；`test_e2e` 校验 682 帧。
- `run-tests.cmd` 干净环境 **Ran 105 tests … OK / All tests passed.**

---

# Round 59（2026-12-28）：D8b 奖池预览列表真实渲染（D8a/D8b ✅；D8c ⚠️）

## 1. 空列表根因（数据流，mem5 反汇编 0x4576ca66700 / 0x4576edfce80 / 0x457783e1f00）
- `OnClickRewardBtn`（2 行 `2679`）→ `HeroLotteryUtil.ShowLotterRewardView(self.showCfg.id, nil, nil, lv)`。
- `ShowLotterRewardView`（HeroLotteryUtil 0x4576ca66700）→ `mgr.herolottery:GetAllRewardIdByType(lotteryId)`；返回 `allRewardId` 等并 `ShowStackUI(Menu_HeroLotteryReward, {allRewardId, lotteryId, nowViewType, heroLevel, selfChoosePackage})`。
- `GetAllRewardIdByType`（HeroLotteryMgr 0x4576edfce80）→ `mgr.herolottery.Net:RequestGetHeroRecruitPoolPreview(lotteryId)`（HeroLotteryNet 0x4576edfee80）：发 **1338**，取 1337 的 `rsp.package`（repeated PackageInfo）与 `rsp.selfChoosePackage`，把每项 `packageId` 收进 `allRewardId`（selfChoose 另表）。
- `Menu_HeroLotteryReward`（0x457783e1f00，默认视图）：遍历 `allRewardId` → `mgr.item.CfgData:GetRewardConfigByID(rewardId)` → `item` 列表 → `mgr.cfg:GetItemConfDataById(item.id)` → 按 `IT_Hero / IT_HeroSkillItem / IT_Common` 归到 `heroReward / heroSkillReward` → `Pan_HeroLotteryRewardCell:InitData`。
- 旧服务端 `build_pool_preview_s2c()` 只回 `package={packageId:1020x,sequence:1}`（21–28B；pool 600 甚至空）；`GetRewardConfigByID(1020x)` 无对应奖励包，`allRewardId` 无有效项 → 列表空白。**因此 1337 的 packageId 必须是 RewardConfData 的奖励包 ID（2000xxx/2020xxx），不是 2644 用的卡包选择 ID 1020x。**

## 2. 配置映射（story-1004）
- `HeroRecruitGeneralPool.f50` = 总池 ID：pool1→1001、2→1002、3→1003、5→1005、6/18→1006、7/17→1007、600→1052、201→1019、202→1020、203→1021…
- `HeroRecruitTotalPool_1_replace.pbin`（story-1004，165 行）：`f2`=总池 ID，`f3` 子消息 `{1: rewardId, 2: weight?}`；分组 1001:55、1002:2、1003:6、1004:42、1005:4、1006:48、1007:8。例：group1001 首项 2000003=凯撒（HeroRecruitGeneralConfig / RewardConfData.pbin 均有 2000003→item 1001? 实际 2000003→凯撒）；`BaseHeroRecruitPool` 的 68 个 item 即 reward id 2000201..（全部存在于 RewardConfData.pbin）。
- 600/201/202/203 的 f50（1052/1019/1020/1021）在 TotalPool_1 无分组 → 回退 group 1001（55 个）。
- 改动 `server/hero_recruit.py`：`RECRUIT_TOTAL_POOL_REWARD_IDS`（7 组常量）、`POOL_TOTAL_POOL_ID`、`pool_preview_reward_ids()`、`build_pool_preview_s2c()` 输出 `repeated PackageInfo{1:rewardId,2:sequence}`（字段 2=package）。

## 3. 实机（server.log + logcat + 截图）
- 10:28:46 `1338 body=08d804`(pool 600) → `1337 (461 bytes)`；10:28:47 `Open stack UI, UIName: Menu_HeroLotteryReward`；截图 `docs/screenshots/173-d8b-preview-list-wanli-jiangshan.png`：英雄 tab 首屏 凯撒/项楚/贞德/花木兰/康斯坦丁/弗德里希…20 级；`174-d8b-preview-skills-tab.png`：技能 tab 泰山压顶/燎天之火/以战养战/百战之体/饥渴之刃/正义裁决…。
- 10:29:27 `1338 body=08cb01`(203) → `1337 (461 bytes)`；`175-d8b-preview-list-qunxiong.png`：群雄卡包列表 + 赛季标识。
- 10:29:47 `1338 body=08c901`(201) → `1337 (461 bytes)`；`176-d8b-preview-list-wending.png`：问鼎卡包列表 + 赛季标识。
- 全程 logcat 无 `OnClickRewardBtn`/`milestoneInfo` 报错；`Menu_HeroLotteryReward` 正常打开；D8a+D8b 合并 **D8 ✅**。
- **已知近似（如实）**：无官方 1337 抓包/官方同池预览截图，无法逐项对照；600/201/202/203 当前渲染的是回退 group 1001 的 55 个真实奖励包（英雄/技能内容真实但非各池专属）。有 TotalPool 配置的池（1/2/3/5/6/7/17/18）为配置精确映射。后续若取得官方 1337 或 story 中 1052/1019-1021 分组，仅需替换常量。
- 测试：`RecruitPreviewTests.test_pool_preview_1337_returns_reward_packages`；干净环境 `run-tests.cmd` **Ran 106 tests … OK / All tests passed.**

---

## D8c（Round 61 监督拆分，⚠️ 未通过）

- 监督验收意见：D8 不能整体标 ✅。拆为 **D8a 弹窗+无报错 ✅** / **D8b 列表渲染 ✅** / **D8c 各池预览内容/概率/已有数量与官方同池一致 ⚠️**。
- 现状（如实）：600/201/202/203 的 f50（1052/1019/1020/1021）在 story-1004 与 story-65535 的 `HeroRecruitTotalPool_1_replace` 均无分组；当前仍回退 group 1001 的 55 个奖励包 → 万里江山(600) 与群雄卡包(203) 等显示相同英雄/技能列表，与各池抽取规则不一致。`HeroRecruitPosterData`/`HeroRecruitGeneralConfig` 无 600/201-203 的 pool 映射；`GameSeasonRewardConfData` 的 1020/1021/1052 是赛季奖励条目（非 1337 奖励包）。
- 待办：①为 600/201/202/203 分配与各自抽取（featured/up 英雄与技能）一致的专属奖励包（或取得官方 1337 抓包逐项对照）；②实机点开「概率详情」「显示已有数量」验证内容；完成前不得写“D8 完整闭环”。

---

# Round 62（D8c 自建映射）：缺组奖池专属预览 + 抽取一致（仍 ⚠️，不称完整闭环）

## 1. 为什么是“自建映射”
- `HeroRecruitTotalPool_1_replace`（story-1004/65535）只有 group 1001..1007；600→f50=1052、201/202/203→1019/1020/1021 均无分组；base `HeroRecruitTotalPool_1..4` 的 39 组也无这些 group。`HeroRecruitPosterData`/`HeroRecruitGeneralConfig`/`GameSeasonRewardConfData`/`RecruitPoolPackageConfig` 亦无对应的 1337 奖励包列表。
- 真实可读配置：`AdvancedHeroRecruitPool.pbin` = 67 个奖励包（10 英雄：2000001/2/3/5/6/7/8/9/15/17；57 技能分 f7 档位 5/4/3/2；权重见 `ADVANCED_POOL_REWARD_WEIGHTS`）。featured 英雄 = `HeroRecruitGeneralPool.f16`（600=52 芈月、201=19 大流士一世、202=20 李舜臣、203=21 亚瑟王）。

## 2. 映射与实现（`server/hero_recruit.py`）
- 缺组池：`MISSING_GROUP_POOL_IDS=(4,8,9,10,11,12,13,15,16,19,414,512,600,201,202,203)`。
- 预览列表 `_missing_group_reward_ids(pool)` = `[2000000+featured]` + 10 个 Advanced 英雄包 + 技能（201 全档 57；202 档 5/4/3=51；203 档 5/4=45；600 及其它缺组池全档 57）→ 600=68、201=68、202=62、203=56 个包。有分组池（1/2/3/5/6/7/17/18）仍用配置分组精确映射。
- 抽取 `_draw_pool_specific`：10% featured 卡；余下按 `AdvancedHeroRecruitPool` 权重从同一列表抽：英雄包→`_apply_hero_card`（已拥有转 19000+heroId 信物）；技能包 2020nnn→道具 2000n（奖励包本身发放的道具）。5 连保底 `_ensure_card(p, featured, allowed=_pool_hero_ids(pool))` 优先池内未拥有英雄；10 连保底必得 featured。
- 原型证据：技能包 2020005 → RewardConfData f5 解出 item 20005 ×1 → ItemConfData 20005 f5='200005'（怒火猛攻）；英雄包 2000052 → item 1052（芈月）；2020019→item 1019（大流士）等。

## 3. 单测（110 项全绿）
- `RecruitPreviewTests.test_pool_preview_1337_returns_reward_packages`：600=68、首位 2000052；2=[2000006,2000002]；201/202/203=68/62/56、首位 2000019/2000020/2000021；600≠203、202≠203。
- `RecruitPoolPreviewContentTests.test_previews_are_distinct_and_include_featured_hero`：技能数 600/201/202/203 = 57/57/51/45 且 202≠203；英雄集合含各池 featured。
- `test_draws_stay_within_preview`：每池 300 次 `_draw_one` + 5 连/10 连整包（含保底），所有结果映射回 2000000+heroId（卡/信物）或 2020nnn（技能道具）均在预览集合内。

## 4. 实机证据（默认世界；11:09–11:12）
- 600：`11:09:10 1338 body=08d804 → 1337 565B`；图 185 英雄首位 **芈月**（顺序：芈月/贞德/影武者/凯撒/关羽/亨利/项楚/康斯坦丁/花木兰/女帝/弗德里希）；图 186 打开「显示已有数量」：贞德/影武者/凯撒/亨利 拥有1，芈月/关羽/项楚/康斯坦丁/花木兰/女帝/弗德里希 未拥有；图 187 技能 tab（怒火猛攻/风卷残云/天地无双斩/毁灭的预示/正义裁决/光明护佑… 部分带拥有数）。
- 203：`11:09:41 1338 08cb01 → 1337 469B`；图 188 英雄首位 **亚瑟王** + 赛季标识；图 192 技能 tab。
- 201：`11:10:22 1338 08c901 → 1337 565B`；图 189 英雄首位 **大流士一世** + 赛季标识。
- 202：`11:10:54 1338 08ca01 → 1337 517B`；图 190 英雄首位 **李舜臣** + 赛季标识；图 191 技能 tab（首屏与 203 相同；202 多 6 个三档技能，总数 51 vs 45）。
- 四池 1337 长度 565/565/517/469B，不再相同；全程无 Lua 报错。

## 5. 仍 ⚠️ 的剩余项
- **官方对照**：缺官方 1337 抓包与 1019-1021/1052 分组；当前为自建映射（真实配置高级池奖励包+权重），不能宣称“与官方同池逐项一致”。
- **概率详情**：预览面板「概率详情」按钮点击后无弹窗、无 C2S、无 Lua 报错。反汇编 `Menu_HeroLotteryReward`（mem6：0x4c9ec231080 / 0x4c9ec231100，L83-86/L92-95）显示 handler = `UIUtil.ShowYes(cfg.probabilityDesc, true)`，`cfg = mgr.cfg:GetHeroRecruitGeneralPoolById(lotteryId)`。本地 story-1004/65535 的 201-203/600 行仅 600 f39=「1. 每5次招募必得传奇英雄。」（201-203 无规则/概率文本）；`probabilityDesc` 的字段映射/数据源待确认。
- **显示已有数量**：已实机生效（图 186、r515）。
