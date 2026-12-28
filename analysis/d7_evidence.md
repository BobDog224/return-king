# D7 证据（Round 64，2026-12-28）：1379 热更、赛季条目去重、5/10 连确认、2644 残留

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
