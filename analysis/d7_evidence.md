# D7 证据（Round 64–66，2026-12-28）：1379 热更、赛季条目去重、5/10 连确认、高级招募 5 连实机、2644 选池弹窗已开（确定灰显）

## 1. 客户端热更机制（反汇编 + 官方抓包）
- `ActivityConfigureUpdateConfData.pbin`（227 行）：可热更配置清单，含 `HeroRecruitGeneralPool.pbin → HeroRecruitGeneralPool_replace.pbin`、`HeroRecruitGeneralConfig.pbin → _replace` 等。
- 官方 1379 抓包（`analysis/official_capture_big/10.0.2.15_40296__...json`）：`ActivityConfigureUpdateNtf` 的 field10 `notify` = `SyncSessionNotify{channel:'business/20261116Release', updates[421]{file, revision, url, sha1sum, compress:'lz4'}}`（CDN 下载清单）。
- 客户端 `UpdateConfigMgr._OnActivityConfigureUpdateNtfHandler`（mem6 0x4c9e1481400）：`notify` 非空走 `_CdnNotifyFilesToUpdate`；否则处理 field1 `configures`，逐项 `FuncUtil.PCallRaw(FileUncompressAndSave, cfg.content, self:_GetFileFullPath(cfg.filename), cfg.checksum)`，成功后写入 `m_DicFileAndMd5`/`m_ListUpdatedFiles`、记录 updated、`NotifyCfgPbinUpdateEnd`（配置重载事件）。
- 启动日志确认 overlay 目录：`cfg base path>>>/data/data/com.chongfn.tmaoe/files/doc/ifs/res/cfg/protobuf/cfg/pbin/`、`cfg story path>>>.../res/cfg/protobuf/cfg/pbin_story/data_story_1004/`；`_CheckAllFilesMd5 length>>>1` 命中 overlay。
- 内联格式实测（dev push `data/push_hotfix.flag`，spec=`mode|checksum|filename`）：
  - filename=`pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin` → 写到嵌套错路径（`.../cfg/pbin_story/data_story_1004/pbin_story/data_story_1004/...`）；**短名 `HeroRecruitGeneralPool_replace.pbin` 正确**（client 自动拼 story overlay 路径）。
  - content：raw → `fail_decompress`；lz4 block store_size=True → `fail_decompress`；lz4 frame → `fail_decompress`；big/little-endian len+block → `fail_decompress`；**lz4 block store_size=False → `update finish, file length>>>1` 成功**。
  - checksum：md5(raw) 小写 hex（32 字符）通过。
  - raw 必须为客户端磁盘格式（XOR `encrypt` pbin：`analysis/hot_lua/cfg2/s1004_pool_plus3.pbin` 55546B/118 行，md5 `a0c88bef59ed24bd4dd97c3f5f3c672`；原始 115 行 55075B，md5 `a0971fababd3955ab2b8727e3aef0691`）。
- 服务端实现：`server/hotfix/HeroRecruitGeneralPool_replace.pbin`；`game_logic.build_recruit_hotfix_ntf()` 构造 1379（`ActivityConfigureUpdateNtf{1: ActivityConfigureUpdate{1:filename, 2:checksum, 3:lz4 content, 4:false}}`）；`handle_message` 在 108 Login 回复末尾追加 `Reply(1379, ntf)`（位于 552/682/109/182 之后）。`game.py` 保留 flag 调试通道。

## 2. 纯服务端实机验证
- 主配置保持原始：`/data/data/com.chongfn.tmaoe/files/doc/ifs/res/main/protobuf/cfg/pbin_story/data_story_1004/HeroRecruitGeneralPool_replace.pbin`，md5 `a0971fababd3955ab2b8727e3aef0691`（115 行/55075B）。
- 清空 overlay：`rm -rf /data/data/com.chongfn.tmaoe/files/doc/ifs/res/cfg/protobuf/cfg/pbin_story/data_story_1004`。
- 重启服务端（默认 env）与客户端；11:36:41 服务端日志 `S2C type=1379 (43272 bytes) note=ActivityConfigureUpdateNtf(hotfix HeroRecruitGeneralPool_replace.pbin)`；11:36 客户端写 overlay 55546B（118 行）。
- 打开招募页（图 205 / 复测图 204）：左侧正常显示 万里江山/问鼎卡包/群雄卡包/割据卡包/新人特选/潜龙出渊；点选问鼎/群雄/割据均显示 398 帝国币、20 技能点/抽（图 200–202）。
- 对照：原始 115 行 + 空 overlay（未热更）时，招募页回落错误池“周年限定·周瑜”（图 203），证明补丁/热更的必要性与生效。
- 说明：热更写入 overlay 目录而非主配置；删除 overlay 后回到 115 行。登录时 ntf 先于招募页懒加载，自动生效无需重启（图 205 为登录自动热更后直接打开）。

## 3. 选中态重复修复（1288 field5 singular）
- 协议 `GetTimeLimitRecruitPool_S2C_Msg`：field5 = **singular** `SeasonCardInfo{1:id,2:type,3:endTime,4:packageId,5:poolIdList}`；field1 = repeated `TimeLimitRecruitInfo`。
- 旧实现：field1 20 条（含 201-203）+ field5 连发 3 次（protobuf 合并为 packageId=10203、poolIdList=[201,202,203]）→ 客户端 `HeroLotteryMgr` 按 seasonCardInfo.poolIdList/field1 生成 → 4 条赛季条目（群雄重复，r526）。
- 修复：`_on_shelf_season_pool(player)`（已选池优先，否则 201 问鼎）；`build_time_limit_pool_s2c`：field1 = 17 活动池 + 其余 2 赛季池；field5 = on_shelf 单条。
- 实机（默认 env）：左侧恰好 3 条：问鼎卡包/群雄卡包/割据卡包（图 199）；依次点选显示 398 帝国币/20 技能点/剩余次数与保底（图 200/201/202）。
- 单测：`test_hero_recruit_and_growth`、`test_all_recruit_pools_and_milestone`、`test_season_card_package_entry_and_selection` 更新（初始 field1=19 + field5=201；选 2644→203 后 field5=203、field1 含 201/202）。

## 4. 赛季页 5 连/10 连确认
- 反汇编 `Menu_HeroLotteryMain_UGUI`（0x4c9e2eb0d80，RefreshRecruitButtons）：`if showCfg.poolType == HRPT_SeasonCardPackage then m_BtnLotteryRight:SetVisible(false)`；`m_BtnLottery3` 在函数开头即 `SetVisible(false)`；`m_BtnLotteryLeft` 单抽按钮可见。→ **赛季卡包页只有单抽按钮（普通招募 398）**；底部“每 10 次普通招募必赠传奇”为累计单抽保底。
- 实机：图 200（问鼎）、图 201（群雄）、图 206（群雄，env 选池开启）均只有一个 398 单抽按钮；“再普通招募 11 次必赠史诗或传奇/传奇”为累计计数；`快速招募` 勾选项只在活动池页（万里江山）出现（图 199/205）。
- 服务端 492 仍支持 recruitType=2/3/5/10：10 连=4000 帝国币、200 技能点、featured 保底（单测 `test_season_card_package_entry_and_selection` 通过）。

## 5. 2644 选池实机（仍未通）
- `CFDG_SEASON_PACKAGE_SELECT=1` 重启后 1288 携带 field7 packageWaitSelect / field8 packageInfo；打开招募页（图 206）→ 点群雄卡包 → 直接进入 398 抽卡页（图 206/207），未出现选池弹窗（Menu_HeroesRallyRemake 等），服务端无 2644 C2S/2645。判断触发入口/条件不在当前点击路径，待下一轮继续定位（单测 2644→2645 覆盖通过）。

## 6. 测试与残留
- 测试：110 项全绿（登录回复断言含 1379、e2e 收 1379、赛季 1288 断言、D8c/G3b 单测）。
- 残留：① 2644/2645 实机；② 官方高级招募（隐藏普通池）5/10 连按钮实机；③ 热更为 overlay 机制（不写主配置），删除 overlay 回退；④ D8c ⚠️（概率详情/官方对照），D14/G3b/G3b-kill ✅。


## 7. Round 65：高级招募 5 连实机 + 2644 选池弹窗已能打开（确定灰显）

### 7.1 高级招募 5 连（千机绝妙 pool 7）实机通过
- 入口：招募页左侧「千机绝妙」（列表滚动后点击，图 211），底部两个按钮：「普通招募 198」「高级招募 928」；顶部“2 次普通招募内必得传奇（仅限1次）”“今日招募次数上限 200”。
- 点「高级招募 928」actual≈(1281,1000) → `PopupBox_CommonDiamondConfirm_UGUI`“是否消耗 928帝国币 开始招募？”（图 212，取消≈(719,809)、确定≈(1146,809)）。
- 点确定 → 客户端：`Close PopupBox_CommonDiamondConfirm_UGUI` → `Open PopupBox_NewHeroN` → `Open Menu_HeroLotteryVideo`；服务端：
  - `11:57:18.689 CSHeader type=492 body=28 200110021804500038000807400148002a04100208022a0410020803`
  - `11:57:18.692 RecruitHero pool=7 x5 free=False spentSilver=928 spentGold=0 spentItem={...} newHeroes=[7, 9]`
  - `11:57:18.694 S2C 493 (108 bytes) note=recruit pool=7 x5`
- 跳过演出（「跳过全部」actual≈(1770,78)，多段演出需连点）→ `PopupBox_HeroLotteryShowReward`「招募结果」（图 213）：新英雄**项楚、花木兰**（5 星、均带“新”角标）、**获得技能点 50**、顶栏资源 9999071（= 9999999 − 928）、底部仍为「普通招募 198 / 高级招募 928」。
- 存档核对：`hero_recruit.poolTotal` 新增 `'7': 5`、`poolDaily['7']=5`、`newHeroes=[7,9]`；`coins['15']` 999999999→999999071（-928）。五连确认能力实机成立。

### 7.2 2644 选池弹窗（Menu_HeroesRallyRemake）
- 真因：存档 `hero_recruit.season={selected:true,packageId:10203,poolId:203}`（R53 抽取遗留）→ `build_package_wait_select/info` 已选池返回空 → 1288 仅 301B、无 field7/8 → 无 SelectPackage 条目。
- 重置 `season={selected:false,packageId:10201,poolId:0,selectPools:[201,202,203]}` + `server/data/push_root_attr.flag` 重载 → `11:54:20 S2C 1288 (391 bytes)`（field1=19、field5=1、field7=3、field8=3）。
- 列表顶部 3 条 SelectPackage（赛季群雄/割据/问鼎，带红点）+ 3 条赛季卡包（图 207/208）。点「赛季问鼎」SelectPackage actual≈(225,273) → `11:56:01.262 Open stack UI, UIName: Menu_HeroesRallyRemake`（图 209）。
- 弹窗内容：标题“定策王姬”、必选标签、奖池预览/奖池推荐 tab、“卡池选择 1/3”、“剩余复刻时间 29天23:58:00”、确定按钮灰显；点确定 actual≈(955,910) 无反应、无 2644 C2S；back 关闭。
- 源码定位：`HeroLotteryMgr` 0x4c9e2dfdc00 L742-765 把 field7 `packageWaitSelect`（packageId~=0 且 `GetRecruitPoolPackageConfigById` 命中）生成 `listItemType=SelectPackage`；`Menu_HeroLotteryMain_UGUI` 0x4c9e2eb1b00 L2851-2887 点击该类型 → `ShowStackUI(Menu_HeroesRallyRemake, data)`。`Menu_HeroesRallyRemake` 脚本未在现有 mem6 dump、设备 `find` 无结果 → 需弹窗打开时新 dump。
- 协议：`needToSelectPackageInfo{1:packageId,2:endTimeSec,3:forbidPoolId}`、`PackagePoolInfo{1:packageId,2:poolInfo}`。

### 7.3 开关
- `server/hero_recruit.py::_season_package_select_enabled()`：env `CFDG_SEASON_PACKAGE_SELECT=1` 或 `server/data/season_package_select.flag` 存在即启用；默认关；flag 每次 1287 实时读取（免重启）。Round 65 提交前清理 probe 调试日志并删除 flag，干净测试 110 项全绿。

### 7.4 证据图
- 207 `docs/screenshots/207-d7-select-pool-6-entries.png`
- 208 `docs/screenshots/208-d7-select-package-entries-top.png`
- 209 `docs/screenshots/209-d7-select-pool-popup-opened.png`
- 210 `docs/screenshots/210-d7-select-pool-confirm-grey.png`
- 211 `docs/screenshots/211-d7-activity-pool-198-928-buttons.png`
- 212 `docs/screenshots/212-d7-senior-928-confirm.png`
- 213 `docs/screenshots/213-d7-senior-5pull-result.png`


## 8. Round 66：2644→2645 选池实机打通（`Menu_HeroesRallyRemake` 反汇编 + `RecruitPoolPackageConfig` 热更）

### 8.1 新材料：弹窗打开时的内存 dump（mem7）
- 进程 40251、弹窗 `Menu_HeroesRallyRemake` 打开时 `/proc/<pid>/maps` 找到 1GB 匿名 rw-p 区 `0x3836c000000-0x383ac000000`（page=943112192，262144 页）；`dd if=/proc/<pid>/mem bs=4096 skip=943112192 count=262144` → `analysis/mem7/arena.bin`（1GB，不提交）。
- 新基址 `0x3836c000000` 下 `@./Module/HeroLottery/UI/Menu_HeroesRallyRemake.lua.bytes` 出现（mem6 无该脚本）；`analysis/dump_proto7.py` 为 mem7 反汇编器，并修正：SETFIELD/SETTABUP 操作数（键常量在 B、值在 C）、长字符串（>40 字符，如 `GetRecruitPoolPackageConfigByPoolPackageId`）、JMP sJ 目标、ADDI 立即数。

### 8.2 `Menu_HeroesRallyRemake` 关键逻辑（mem7 地址）
- `InitUIWithParam` `0x38372953e00` L144-159：`self.data=ctrlData.data`；`self.cfg=mgr.herolottery.cfg:GetRecruitPoolPackageConfigByPoolPackageId(self.data.data)`；`self.isNotShowRecom=self.cfg.isNotShowRecom`；`self.selectIndex={}`；`self.totalSelectCnt, self.defaultSelectPools=self:GetTableInfo()`；`for _,v in pairs(self.defaultSelectPools) do self.selectIndex[v]=true end`；`self:RefreshUI()`。
- `GetTableInfo` `0x38372953d80` L119-142：查 `mgr.userAttr.seasonData.playerHistoryStoryInfo.joinStorys`，在 `cfg.storyInfo` 中按 storyId + intoCnt 的 beginZone/endZone 区间匹配；命中返回该条目的 `totalSelectCnt, defaultSelectPools`，否则回退 `cfg.totalSelectCnt, cfg.defaultSelectPools`。
- `RefreshUI` `0x38372953f80` L161-188：`cacheAllPool={}`；`for _,v in ipairs_safe(self.cfg.poolInfo) do if not TblUtil.Contains(self.data.netInfo.forbidPoolId, v.poolId) then table.insert(self.cacheAllPool,v) end end`；`m_ListBox:DelAllItems(); m_ListBox:AddItem(255, self.cacheAllPool)`；`m_LabNowNum:SetTextContent(tostring(TblUtil.GetTableLength(self.selectIndex)))`；`m_LabNextNum:SetTextKey('Lottery_Wish_Num_Limit'); SetDataNumber(self.totalSelectCnt)`；L24 `m_Btn:SetEnable(总选数 <= 已选数)`（`LE A=2 B=1 k=1` → R2=totalSelectCnt, R1=已选数）。
- 列表项 show `0x38372954300` L252-311：`isDefault`=`defaultSelectPools` 是否含 `item.poolId`；`m_PanBi:SetVisible(isDefault)`（“必选”）、`m_PanTogImg:SetVisible(not isDefault)`；`if isDefault then m_Tog.isOn=(selectIndex[item.poolId]==true)`；`cfg=GetHeroRecruitGeneralPoolById(item.poolId)`；`cfg.param`/`isNotShowRecom` 控制推荐按钮。
- `OnClickSelect` `0x38372633e00` L36-58：`self.tips` 非空 → 弹 `PopupBox_Hero_Reset`（逐条消费）；为空 → `ReqSelectPool()`。
- `ReqSelectPool` `0x38372952780` L65-81：`for k,v in pairs(self.selectIndex) do table.insert(list, v) end` → `mgr.herolottery.Net:SelectRecruitPackagePool(self.data.data, list)`，成功后 `RefreshUI` + `GetTimeLimitNetInfo`。
- `HeroLotteryMgr` `0x3836ededc00` L742-765：`data={data=v.packageId, netInfo=v, listItemType=SelectPackage, sort=cfg.sort}`（`data.data` 即 packageId）。

### 8.3 配置根因（`s1004_RecruitPoolPackageConfig_replace.pbin`，14 行）
- 设备 `main/.../data_story_1004/RecruitPoolPackageConfig_replace.pbin` 与 `analysis/apk_story/s1004_RecruitPoolPackageConfig_replace.pbin` 相同（md5 `dcd027d6e21541a895657076311e097b`，10722B）。
- 10201/10202/10203 行：`f1=id(10201/10202/10203)`、`f2 poolInfo=[{1:201/202/203, 5:1, 6:3998}]`（各 1 池）、`f3 totalSelectCnt=3`、`f4 defaultSelectPools=[201/202/203]`（packed varint `c9 01`/`ca 01`/`cb 01`）、`f7=20`、`f8=2`、`f9..=赛季问鼎/割据/群雄、图标、场景`。
- 由 8.2：已选 1（default） < 3（totalSelectCnt）→ 确定灰显；候选仅 1 池无法增选到 3 → 永远不可用。
- **自建规则**：把三行 `18 03` → `18 01`（`analysis/build_rppc_hotfix.py`，解密→改 3 字节→重新 XOR encrypt；`pbin_rows` 校验其余 11 行逐字节不变）→ `server/hotfix/RecruitPoolPackageConfig_replace.pbin`（10722B）。`game_logic.build_recruit_hotfix_ntf()` 按 `HOTFIX_FILES` 在 1379 内发两条 configure（`HeroRecruitGeneralPool_replace.pbin` + `RecruitPoolPackageConfig_replace.pbin`）。

### 8.4 实机验证
- 热更：`12:09:40 S2C 1379 (49715 bytes)`（原 43272B）；客户端 overlay `HeroRecruitGeneralPool_replace.pbin` 55546B + `RecruitPoolPackageConfig_replace.pbin` 10722B；logcat `update finish, file length>>>2`。
- flag 模式（r604/r605）：弹窗 1/1 确定高亮；点确定 → `12:10:52 CSHeader type=2644 body=7 1202ca0108da4f`（field2 先/field1 后）→ `SelectRecruitPackagePool package=10202 pools=[202] -> chosen=202` → `S2C 2645 (25 bytes)` → 1288 300B → 3 条赛季卡包。
- 默认模式（删除 flag、恢复默认启动、重置 season 未选池、重启客户端）：`12:13:09 S2C 1288 (390 bytes)` → 图 214 列表 6 条（3 赛季卡 + 3 SelectPackage）→ 点「赛季割据」→ `12:13:27.094 Open stack UI, UIName: Menu_HeroesRallyRemake` → 图 215 “卡池选择 1/1、确定高亮” → `12:13:31.005 CSHeader type=2644 body=7 08da4f1202ca01`（field1=10202 varint `08 da 4f`、field2 packed [202] `12 02 ca 01`）→ `SelectRecruitPackagePool package=10202 pools=[202] -> chosen=202` → `12:13:31.009 S2C 2645 (25 bytes) note=select-package-pool 202` → `12:13:31.117 S2C 1288 (300 bytes)` → `12:13:32.382 Close stack UI, UIName: Menu_HeroesRallyRemake` → 图 216 三张赛季卡（问鼎/割据/群雄卡包）+ 割据页“普通招募 1 / 每 5 次普通招募必赠传奇”；存档 `hero_recruit.season={selected:true,packageId:10202,poolId:202,selectPools:[202],selectedAt:1798431211}`。
- 默认开启：`_season_package_select_enabled()` 默认 True；env `CFDG_SEASON_PACKAGE_SELECT=0` 关闭；flag 强制开（调试）；`server/data/season_package_select.flag` 已删除。

### 8.5 证据图
- 214 `docs/screenshots/214-d7-default-on-fresh-6-entries.png`（默认配置未选池：3 赛季卡 + 3 SelectPackage）
- 215 `docs/screenshots/215-d7-select-popup-1of1-confirm-enabled.png`（定策王姬 1/1、确定高亮）
- 216 `docs/screenshots/216-d7-after-2644-2645-3-season-cards.png`（2644/2645 后 3 条赛季卡包）
- 217 `docs/screenshots/217-d7-popup-1of1-after-config-hotfix.png`（配置热更后 1/1 弹窗，flag 模式复现）
