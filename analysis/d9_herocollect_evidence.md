# D9 招募豪礼 / 英雄图鉴（Menu_HeroCollect）证据（Round 103 实机闭环，自建阈值/奖励）

## 1. 症状与客户端脚本事实（mem17，base 0x3c0de000000）

- R103 初复现（pid 32595，17:24:31）：招募页左下「招募豪礼」→ `Open stack UI, UIName: Menu_HeroCollect` →
  `./Module/Hero/UI/Menu_HeroCollect.lua.bytes:260: attempt to index a nil value (local 'netInfo')`
  in `Module.Hero.UI.Menu_HeroCollect.InitUIWithParam`（图 1203）。
- `Menu_HeroCollect.InitUIWithParam`（0x3c0e8deb100 L242-292）：
  - `showCfg = mgr.hero.Data.collectData:GetHeroCollectCfg()`；
  - 遍历 `showCfg`，`netInfo = mgr.hero.Data.collectData:GetHeroCollectNetInfo(showCfg[k].id)`；
  - 260 行即 `netInfo.cur` / `netInfo.num`（nil 索引）；`hasReward` 有 nil 保护。
- 列表项 `OnListItemShow`（0x3c0e8deb900 L610-640）：取 `qualityCfg.id` → `GetHeroCollectNetInfo(id)`；
  625 行 `netInfo.cur/num`；`m_PicAlready:SetVisible(hasReward)`；
  `m_BtnDetail`/`m_eff_HeroCollectCell:SetVisible(not (cur>=num and hasReward 适当组合))`；
  `m_LabName:SetTextContent(tostring(netInfo.num))`；奖励 `rewardId → GetRewardConfigByID → FillItemTemplate`。
- 领奖点击（0x3c0e8deba80 L658-665）：`mgr.hero.Net:RequestCollectGetRewardA2S(qualityCfg.id)`，
  成功后 `OnListItemShow` 刷新。
- `HeroDataCtrl`（0x3c0e0e46d80 L1158-1174）：`IsDirty('userAttr.heroInfo.atlasTask')` 时按
  `GetHeroCollectCfg` 逐条 `GetHeroCollectReward(id)` → 红点 `RPK_Hero_Collect_Book`。

## 2. 数据来源定位（mem17 反汇编）

- `HeroCollectData.lua`（`./Module/Hero/Mgr/HeroCollectData.lua.bytes`，6 个 proto）：
  - `GetHeroCollectNetInfo(id)`（0x3c0e0e4da80 L37-42）：
    `R2 = mgr.userAttr.query.userAttr.heroInfo.atlasTask:Get()`；`if R2 == nil then return nil end`；
    `return R2[id]`（第 14 条指令 `GETTABLE R3 = R2[R1]`，k=0 用寄存器参数）。
  - 即：**netInfo = 根属性 userAttr.heroInfo.atlasTask 按 id 索引后的行**；缺行即 nil → 260/625 报错。
- `mgr.userAttr.query` 来自 `Mgr/UserAttrMgr.lua` OnInit：`require('Data.UserAttrMerger').New()` + `query = common_query`；
  `/Attr/AttrQuery.lua` 注册 `userAttr` 等查询段。`heroInfo.atlasTask` 即 `proto_HeroInfo.atlasTask(21)`
  repeated `proto_HeroAtlasTask{1:id,2:cur,3:num,4:hasReward}`。
- `GetHeroCollectCfg` / `GetHeroCollectQualityCfg` / `GetHeroCollectScheduleByQuality` / `GetHeroCollectProQuality`
  在已加载 1183 个 Lua 脚本中无定义（全量扫描，仅调用点）；配置 `AtlasRewardData.pbin` 为 **AOEPBIN(AES-GCM)**
  容器（`CfgMgr` 使用 `PbinKeyProvider.InstallServerToken`、`LoadPbin_NativeWithLogicalPath`），服务端无法解出
  官方档位阈值 `num` 与 `rewardId`。

## 3. 实机探测反推配置行 id 与显示规则

- 探针 1（07:39 前后，id 1–3000、cur=0、num=1）：`atlasTask` 下发后页面**不再报 260/625**，
  默认页签「赛季特权」正常渲染（“招贤纳士 天下归心 / 0级 / 活动卡池招募次数 0/20 / 当前无专属权益”，r1211）。
- 点击左侧「进度豪礼」页签：列表渲染 10 行（可见 5 橙 + 5 紫），每行下方数字 = `netInfo.num`（r1212）。
- 探针 2（num=id、cur=0）：可见行显示传说 `1,2,3,4,5`、史诗 `13,14,15,16,17`；顶部 `传说数量 0/10`、`史诗数量 0/19`（r1213）。
- 探针 3（17:53，save 注入 id 1–3000 且 num=id）：横向滑动列表后确认：
  - 传说（HeroQuality 5，橙）共 **10 行：id 1–10**（滑动后可见 6,7,8,9,10，r1223）；
  - 史诗（HeroQuality 4，紫）共 **7 行：id 13–19**（滑动后可见 …,18,19，r1224）；
  - 总计 **17 行**；顶部 `x/max` 的 `max` = 各品质行 `num` 的最大值（当时 10 / 19）。
  - 仅下发 10 行（1–5、13–17）时 `OnListItemShow` 625 行报 nil（r1220 现象）→ 必须 17 行全覆盖。
- 探针 4（17:55，正式默认：17 行、cur=已拥有英雄+技能合并计数）：顶部 `23/10`（传说）、`3/19`（史诗）；
  行标签 `1,2,3,4,5` / `1,2,3,5,8`；完成行高亮；进度豪礼页签带红点（r1230）。
  - cur：玩家当前 12 个传说英雄 + 11 个传说技能 = 23；0 个史诗英雄 + 3 个史诗技能 = 3（与 1203 预置占位 23 一致）。

## 4. 领奖协议与实机闭环

- 点击完成行（`m_BtnDetail` 命中奖励图标区域）：客户端发
  **CSHeader cmd=1466 `GrantAtlasReward_C2S` body `08 01`（{1:id}）**；对应 S2C 1467
  `GrantAtlasReward_S2C{1: ItemArray items}`（`protocol.MessageType` 对齐：1466/1467）。
- `server/game_logic.py` 新增 `t == 1466`：
  `player_data.claim_hero_atlas_reward(player, id)` 校验行存在/未领取/`cur>=num` → `hasReward=true` →
  自建奖励 `add_item` → 保存 → `[552 RootAttrNtf, 1467 {1:ItemArray}]`；失败回 1467 空包 + error。
- `server/player_data.py`：
  - `Player.hero_atlas_tasks`；`ensure_hero_atlas_tasks` 生成/同步 17 行（`cur=hero_atlas_counts`，`num=自建阈值`）；
  - `_hero_info` 追加 `proto_HeroInfo.atlasTask(21)`；`hero_atlas_counts` 用 `server/hero_collect_data.py`
    （`HERO_QUALITY` 来自 HeroRecruitGeneralConfig；`SKILL_QUALITY` 来自 ItemConfData 技能信物 field17）。
- 最终实机（18:04，干净存档、默认规则）：
  - 领取 id=1（历史 R103；R143 后为 23002×1）：日志 `CSHeader type=1466 body=2 0801` → `GrantAtlasReward id=1 granted=[{'id': 30137, 'n': 1}]`
    → 552（7376B）+ 1467；客户端 `PopupBox_GetItem2`「恭喜获得」显示 帝国金币×1（r1251）；确认后该行绿勾变灰（r1253）。
  - 领取 id=13（历史 R103；R143 后为 23001×2）：`080d` → `GrantAtlasReward id=13 granted=[{'id': 30136, 'n': 2}]` → 弹窗 霸主金币×2（r1252）；
    确认后该行绿勾变灰（r1253）；其余可领行仍高亮、进度豪礼页签红点保留（因还有可领行）。
  - 存档：`hero_atlas_tasks` 17 行，claimed=[1,13]；`items['30137']=1`、`items['30136']=2`。
  - 重登（18:06，冷启动）：进度豪礼页签 id1/id13 仍绿勾已领取，其余行可领状态保持（r1254）。

## 5. 自建规则与边界（D9 = 功能实机 ✅ / 官方对照 ⚠️）

- **自建档位阈值**（官方 AtlasRewardData 不可读）：
  - 传说 id1–10：`num = 1,2,3,4,5,6,7,8,9,10`；
  - 史诗 id13–19：`num = 1,2,3,5,8,12,19`。
- **自建奖励**（官方 rewardId 不可读）：传说档 帝国金币(30137, 品质5)×1；史诗档 霸主金币(30136, 品质4)×2。
  - 客户端列表图标来自官方 showCfg.rewardId（橙/紫“胡须头像金币”），与自建发放道具图标**不一致**；
    实机用 ItemArray 探针比对过 40+ 候选（帝国币 7003/铜币 6682/交易币/战功/技能点/荣耀勋章/领主金币/霸主金币/
    帝国金币/徽记类/英雄信物等）均未匹配 → 官方奖励道具身份未知，待 AtlasRewardData 可解后校正。
- cur 计数口径为自建（已拥有英雄 + 已拥有技能按品质合并计数；与界面文案“按照英雄与技能合并计数”一致）。
- 「赛季特权」页签可打开并渲染官方活动/VIP 招募配置骨架（0级 0/20 等），但 VIP 招募进度/权益发放未接（属其它条目）。
- 官方 `AtlasRewardData` / `CollectorHeroConfData` 等 AOEPBIN(AES-GCM) 配置仍无法解密；后续若破解可同时修正
  D9 官方阈值/奖励与 D18 官方英杰池规则。

## 6. 自动化测试

- `server/tests/test_protocol.py::test_hero_atlas_task_1466_grants_reward`：
  - 登录后 17 行 atlasTask 齐全（id 1–10、13–19），cur 与 `hero_atlas_counts` 一致；
  - 1466 id=1（完成）→ `[552, 1467]`，1467 field1 ItemArray = `[(30137,1)]`，`items` +1；
    552 的 `heroInfo.atlasTask` 17 行中 id=1 `hasReward(4)=true`、cur/num 正确；
  - 重复领取 → `ATLAS_TASK_CLAIMED`；id=17（史诗未完成）→ `ATLAS_TASK_NOT_COMPLETE`；id=999 → `ATLAS_TASK_UNKNOWN`；
  - 存档重载后 id1 hasReward 保持、30137 计数保持。
- 全量：`python -m unittest discover -s server\tests` → **Ran 134 tests … OK**。

## R141 补记（2026-12-29）：AOEPBIN 运行时/缓存复核（仍不可读，D9 官方对照保持 ⚠️）

- `AtlasRewardData.pbin`(600B, md5 `a261e7252f6b25b8b1cea40173566281`) / `CollectorHeroConfData.pbin`(25215B, md5 `803f3ab697b6f89995143053b44fdd4f`) 在 APK 与设备缓存 `/data/data/com.chongfn.tmaoe/files/doc/ifs/res/main/protobuf/cfg/pbin/` **md5 完全一致**；AOEPBIN/AES-256-GCM（64B 头：magic/ver=1/alg=1/keyId=1/plain len 520·25135/stored len 536·25151=plain+16B tag/16B fileSalt/8B 保留）。
- 密钥：`PbinKeyProvider.InstallServerToken/ClearServerToken/GetBaseKey/GetKeyMaterial` + `PbinKeyDerivation.DeriveServerBaseKey/DeriveBaseKey/DeriveFileKey/Hkdf`；字符串 `AOE-PBIN-SERVER-ROOT-v1`、`AOE-PBIN-AESGCM-v1`、`AOE-PBIN-AAD-v1`、`PBIN key material must have 23 int32 elements.`、`PBIN server credential is not available before login.`、`Production PBIN requires a server credential.` → 需官方登录下发的服务器凭证；沙盒/APK/config/local-server/PlayerPrefs 无该凭证。
- 运行时：Frida 17.17 attach 客户端 pid 23683（x64 进程内 arm64 libil2cpp 经 Houdini 翻译，只能读写内存不能调用 arm64 IL2CPP）。打开「招募豪礼→进度豪礼」后扫描 rw- **12,869MB/5,063 区间**：`table_AtlasRewardData\n`/`com.tencent.nk.xlsRes.table_AtlasRewardData\n`/`table_CollectorHeroConfData\n`/`table_HeroSkillQualityConf\n` **0 命中**；仅 IL2CPP 类型名与 AOEPBIN 密文缓冲。导出 1GB Lua 堆（`analysis/mem23/arena.bin`，base 0x4f14c000000，仅本地）：有 interned 字段名 rewardId/quality/num/questName/questItem 与脚本常量，但 `showCfg` 行对象为 C# 配置层、无 `rewardId` 为键的 Lua 行表；明文表在解析后释放。
- UI：`HeroCollectData.lua`（L20–107）+ `Menu_HeroCollect.lua`（L242–292/L610–640）反汇编确认列表 cur/num、顶部 26/10、3/19、行标签 1..5/1,2,3,5,8 全部取自服务端 `userAttr.heroInfo.atlasTask`；官方 `AtlasRewardData.num` 不显示；奖励图标来自官方 `rewardId` 但点图标即发 1466 领取（本次 11:38:33 误触 `GrantAtlasReward id=3 granted=[{'id': 30137,'n':1}]`，自建 30137 图标与官方金/紫胡须头像币不一致，已恢复干净档）。
- 结论：官方 `AtlasRewardData.num/rewardId` 仍不可读 → D9 官方对照保持 ⚠️（自建 30137×1/30136×2 与档位保持）；`CollectorHeroConfData` 字段为殿堂/激活配置（见 `ResHero.pb` CollectorHeroConf schema），不含英杰池规则；D18b 官方池已由 story-65535 表取到（R141）。
- 证据：`analysis/r141_official_pool500_yingjie_and_aoepbin_evidence.md`、`r141_frida_scan.py`、`r141_memscan2/3.out`、`r141_maps.txt`、`mem23/arena.bin`（仅本地）。

## R143 更新（2026-12-29）：图鉴领奖奖励按图标旁证对齐为 23002×1 / 23001×2（实机）

- 官方图鉴豪礼行图标（金/紫“胡须头像币”×1/×2，r2097/r2124）与 ItemConfData **23002 通用传说信物**（q5，金，icon 23002）/ **23001 通用史诗信物**（q4，紫，icon 23001）背包图标一致（图 566/r2121、567/r2122）；原自建 30137 帝国金币/30136 霸主金币 图标（金卷纹/另一紫币）不匹配。官方 `AtlasRewardData` 仍不可读（AOEPBIN），奖励道具身份为**图标旁证**（非直读 rewardId）；档位阈值 num 仍自建 → **D9 官方对照仍 ⚠️**。
- 服务端 `player_data.ATLAS_TASK_REWARDS` 改 `{1..10:[(23002,1)]},{13..19:[(23001,2)]}`；`claim_hero_atlas_reward` 文档更新；单测 `test_hero_atlas_task_1466_grants_reward` 更新（id1→[(23002,1)]；新增 id13→[(23001,2)]；171 项 OK）。
- 实机（r143_d9_reward_icon_live_log.txt 12 行；图 563–567）：12:02:54 领取 id=3 → `GrantAtlasReward id=3 granted=[{'id': 23002, 'n': 1}]` → 弹窗金胡须头像币×1（图 564/r2125，与行图标一致）→ 12:03:09 领取 id=14 → `GrantAtlasReward id=14 granted=[{'id': 23001, 'n': 2}]` → 弹窗紫胡须头像币×2（图 565/r2126）→ 存档 hasReward id1/2/3/13/14=true、23001 2→4、23002 1→2、旧 30136=30137=2 未动 → 12:03:38 重登保持（552 8981B，atlasTask id3/id14 hasReward=1）→ 12:04:08 恢复干净档。详 `analysis/r143_checklist_corrections_d9_reward_icon_evidence.md`。
