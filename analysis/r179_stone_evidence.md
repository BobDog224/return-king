# Round 179（2026-12-29）：D16 符文石/Cameo 起步——符文石界面/选择弹窗 + 3678 MountStone 镶嵌/替换/卸下 + 12h 冷却实机 ✅（231 测试；其余协议未闭环 ⚠️）

## 0. 结论

D16 剩余大项「符文石（Cameo）」本轮从 0 起步，实机打通 **装备符文石 3 槽界面 + 选择弹窗 + 镶嵌/替换/卸下 + 12 小时冷却**（实机 23:22–23:36，r2881–r2894；图 887–897）：

1. **符文石 UI 实机 ✅**：装备详情左侧「符文石」+ 槽 → `Menu_EquipageCameoMess`：3 槽（左=方 `ArmsStoneType 0`、上=六角 1、右=圆 2；`ArmsStoneSlotConfData` typeList 方[0,3]/六角[1,3]/圆[2,3] 均含特殊 3）、「请镶嵌一颗符文石」、底部「镶嵌」；空档点击槽 → `PopupBox_EqiupageCameoChange`（标题“方形符文石镶嵌”，未注入时显示“暂无符文石，清剿秘宝盗贼可获取符文石”r2883）。
2. **符文石数据/列表实机 ✅**：`userAttr.stoneInfo(191)` 下发注入的 4 枚符石（3 方 + 1 六角；含 `tid/showId/rank/properties`…）；`PopupBox_EqiupageCameoChange` 按槽类型过滤出 3 枚方石（辉石·旭/砂金石·辰/砂金石·月，图标/名称/品质“凡”/词条“英雄谋略 0.25”由 `ArmsStoneShowConfData`+`properties`+`StonePropConfData` 渲染，r2884）。
3. **MountStone 3678 镶嵌实机 ✅**：选石→「镶嵌」→ 绑定提示 `PopupBox_EquipageCameoHint`（r2885）→ `PopupBox_EquipageCameoHint`（“辉石·旭 将被镶嵌在百里剑上…被替换或者卸下的符文石将进入12小时冷却时间…”，r2886）→ 确定 → 实抓 **`3678 seq=29 body=8 1803100108012000`** = `{1:armsId=1, 2:slotIdx=1, 3:stoneId=3, 4:opType=0}` → `MountStone ok armsId=1 slot=1 stoneId=3 opType=0` → `3679`(21B 空)+`552`；r2887 左槽显示辉石·旭、右侧「基础属性 英雄谋略 0.25」、按钮变「替换」；存档 `arm1.stoneInfo.mountStones=[{slotIdx:1,stoneId:3}]`、stone3 `armsId=1,weared=true`。
4. **替换/卸下实机 ✅**：点已镶嵌槽 → r2888 右侧显示该石；「替换」→ 换石弹窗 r2889（左=已镶嵌、右=请选择、底部「前往合成」「卸下」「替换」）；「卸下」→ 确认框 r2890（“符文石卸下后将进入12小时冷却时间，期间无法镶嵌至其他装备。是否确认卸下？”）→ 确定 → 实抓 **`3678 seq=44 body=8 1803100108012001`**（opType=1）→ `MountStone ok … removed=[3] mounts=[]` → 3679+552；r2891 恢复 3 空槽/「镶嵌」；存档 mountStones=[]、stone3 归位。
5. **12 小时冷却实机 ✅**：卸下时写 `coolDownExpireSec = now + 43200`（`StoneMiscConfData{2:43200}`）；重挂后再卸下（`3678 seq=35 … 2001`）→ 存档 stone3 `coolDownExpireSec=1798601769`（now+43200）→ 重开方形槽弹窗 r2894：3 枚方石中「辉石·旭」显示 **「镶嵌冷却」** 灰态；服务端同时拒绝冷却中再镶嵌（`STONE_COOLDOWN`，单测覆盖）。
6. **仍未闭环 ⚠️**：`ComposeStone 3680/3681`（合成，弹窗有「前往合成」→ `Menu_EquipageCameoSynthesis` 未实机/未实现）、`DecomposeStone 3682/3683`、`SetAutoDecomposeStone 3684/3685`、`ChangeStoneLockState 3686/3687` 均未实现；符文石获取途径（清剿秘宝盗贼/活动/合成/分解产出）未做（本轮为注入）；词条数值→英雄属性/战力联动、拍卖绑定/评分/锁定展示未验证；槽位里程碑解锁（`unLockSlotNum`）未专门验证（本档 3 槽均解锁可点）。

## 1. 配置（APK 解密 → `analysis/decrypted_pbin` → `server/arms_stone.json`）

从 `chongfan1218.apk` 提取并用 `analysis/decrypt_pbin.py` 的 XOR 解密（`analysis/r179_build_stone_config.py` 生成 JSON）：
- `ArmsStoneConfData`（10 行）：`{1: tid 112001…112031, 2: type(ArmsStoneType 0方/1六角/2圆/3特殊), 3: rank(StoneRank 0蓝/1紫/2橙/3多彩)}`；实机 r2884 方形槽列表出现 112001/112011/112001（f2=0），辉石·旭=112011（f3=1 紫）→ 证实 f2=type、f3=rank（首版脚本误置反已修）。
- `ArmsStoneSlotConfData`（3 行）：slot1 方+特殊 `[0,3]`、slot2 六角+特殊 `[1,3]`、slot3 圆+特殊 `[2,3]`（`{1:slotIdx,2:1/3/5,3:typeList,4:6/7/8}`）。
- `ArmsStoneShowConfData`（40 行）：showId → name/desc/icon（如 1=砂金石·星、5=辉石·旭）。
- `StonePropConfData`（284 行词条）：propId → 描述/类型/数值等（英雄武力、剑士武力攻击…）；`StoneScoreRankConfData`（6 档 凡/良/优/精/极/圣）。
- `ArmsStoneComposeConfData`（7 行）/`ArmsStoneEntriesComposeConfData`（9 行）/`ArmsStoneAttributeConfData`（3 行）/`StoneDecomposeConfData`（rank→1000/2000/5000/10000 点石成金）/`StoneMiscConfData`（f2=43200=12h）/`StoneRandomPropConfData` 等一并落盘，服务端暂未消费。

## 2. 协议（`analysis/net_pb_hot/pb/cs_hero_arms.pb` + `proto_decode.Registry`）

| C2S | 字段 | S2C |
|---|---|---|
| **3678 MountStone** | `{1:armsId int64, 2:slotIdx int32, 3:stoneId int64, 4:opType int32}`（实抓 opType=0 镶嵌 / 1 卸下） | 3679 空（+552） |
| 3680 ComposeStone | `{2: comItems[{1:stoneId1, 2:stoneId2}]}` | 3681 `{3: resItems[{1:newStoneId, 2:desc}]}` |
| 3682 DecomposeStone | `{1: stoneId}` | 3683 `{1: num}` |
| 3684 SetAutoDecomposeStone | `{1: autoDecompose bool}` | 3685 空 |
| 3686 ChangeStoneLockState | `{1: stoneId, 2: state bool}` | 3687 空 |

- `userAttr.stoneInfo(191)` = `proto_StoneInfo{1: stones repeated proto_Stone{1:id,2:armsId,3:tid,4:properties[{1:propId,2:propVal double}],5:coolDownExpireSec,6:rank,7:locked,8:productGrade,9:showId,11:weared,12:productScore,13:coolDown}, 2:autoDecompose, 2001:stones_deleted, 4001:stones_is_cleared}`。
- `proto_HeroArms.stoneInfo(8)` = `proto_MountStoneInfo{1: mountStones[{1:slotIdx,2:stoneId}], 2001, 4001}`。

## 3. 服务端改动（R179）

- 新增 `server/equip_stone.py`：`load_stone_config()`/`stone_conf()`/`slot_types()`/`cooldown_seconds()`（StoneMiscConfData{2}=43200）/`stones_of()`/`stone_by_id()`/`arm_mounts()`/`next_stone_uid()`/`add_stone()`（测试/获取辅助 ⚠️）/`mount_stone(p, fields)`：
  - 卸下（opType=1）：按 slotIdx（或 stoneId）移除挂载→石 `armsId=0, weared=false`，并写 `coolDownExpireSec=now+43200`；无挂载 → `NO_MOUNT`。
  - 镶嵌（opType=0）：校验 arm/槽有效/石存在/未锁定/未镶在别处/不在冷却/槽类型允许；同槽旧石自动卸下（armsId=0,weared=false）后替换；新石 `armsId=arm.uniqueId, weared=true, coolDownExpireSec=0`、`rank` 以配置为准；写 `arm.stoneInfo.mountStones`。
  - 错误码（3679 errorCode=1 不改档）：`ARM_NOT_FOUND/STONE_NOT_FOUND/NO_MOUNT/STONE_LOCKED/STONE_MOUNTED/STONE_TYPE_MISMATCH/SLOT_INVALID/BAD_STONE/STONE_COOLDOWN`。
- `server/player_data.py`：Player 新增 `stones`/`stones_next_uid`/`stone_auto_decompose`；新增 `_stone_info(p)` 并在 `build_user_attr` 发 `userAttr.stoneInfo(191)`（`stones_is_cleared=true` + 全量 stones：id/armsId/tid/properties/rank/showId/locked/weared/productScore/coolDownExpireSec + autoDecompose）；`_hero_arms_info` 在 arm 带 `stoneInfo` 时发 `stoneInfo(8)`（`mountStones_is_cleared=true` + mountStones）。
- `server/game_logic.py`：新增 `t == 3678` 分支（失败 `3679 errorCode=1`；成功 `[3679(空), 552]` + 日志 `MountStone ok armsId=… slot=… stoneId=… opType=… replaced=… removed=… mounts=…`）。
- 配置：`analysis/r179_build_stone_config.py` → `server/arms_stone.json`（conf 10/show 40/slots 3/compose 7/entries 9/props 284/decompose…）。
- 工具：`analysis/r179_dump_mem.py`（Frida 转储当前 Lua 堆 → `analysis/r179mem/arena.bin`，1GB 本地不入库；因打开 `PopupBox_EqiupageCameoChange` 后才加载，r176mem 无该脚本）；`analysis/r179mem` 中取得 `Menu_EquipageCameoMess`/`Pan_EquipageCameoType`/`PopupBox_EqiupageCameoChange`/`CameoUtil`/`Menu_Package_Cameo` 并反汇编（`ReqMountStoneA2S`、`Req_ComposeStone_A2S`、`Req_DecomposeStone_A2S`、`Req_SetAutoDecomposeStone_A2S`、`Req_ChangeStoneLockState_A2S`、`Unload_Stone_Tip`、`Menu_EquipageCameoSynthesis`、`ArmsStoneType`）。
- 单测：`server/tests/test_protocol.py` 新增 `Round179StoneTests` 3 项 → **228→231 OK**：① 配置（slot 类型/conf 映射/decompose/show/props）；② stoneInfo(191) 下发（4 石字段、properties double、locked、无 armsId/weared、autoDecompose 缺省、arm 无 stoneInfo 时无 field8、干净档仅 cleared）；③ 3678 镶嵌/类型不符/已镶他处/锁定/同槽替换/六角→slot2/卸下/12h 冷却与 STONE_COOLDOWN/各类错误码/552 与落盘。

## 4. 实机记录（23:22–23:37，测试档 `_save_r179_stone_test.json` = `_save_r178_curve_test.json` + 注入 4 石）

注入：`stones=[{id:1,tid:112001(方/蓝),showId:1,props[英雄武力0.25,剑士武力攻击0.0025]},{id:2,tid:112002(六角/蓝),showId:2,props...},{id:3,tid:112011(方/紫),showId:5,props[英雄谋略0.25]},{id:4,tid:112001,showId:3,locked:true,props[英雄武力0.25]}]`（首版 save 中 stone3 标 tid 112011 在当时错误映射下显示为“方”，实际 112011 本就是方/紫——与 UI 一致）。
- 23:22 详情 → 点符文石槽(230,655) → `Menu_EquipageCameoMess`（r2882：3 槽 + / 请镶嵌一颗符文石 / 镶嵌）；点左槽(280,585) → `PopupBox_EqiupageCameoChange`「方形符文石镶嵌」（r2883：暂无符文石…）。
- 实现 stoneInfo(191) 后重启（r2884）：方形槽弹窗列出 3 枚方石（辉石·旭 选中，词条 英雄谋略 0.25；另两枚方石）。
- 23:32 点「镶嵌」→ r2885 绑定确认 → 确定 → r2886 12h 冷却提示确认 → 确定 → 23:33:08 **`3678 seq=29 body=8 1803100108012000`** → `MountStone ok armsId=1 slot=1 stoneId=3 opType=0 replaced=[] mounts=[{'slotIdx':1,'stoneId':3}]` → 3679+552 → r2887 镶嵌生效（左槽辉石·旭 / 基础属性 英雄谋略 0.25 / 按钮「替换」）。
- 23:33:4x 点已镶嵌槽 → r2888；「替换」→ r2889 换石弹窗（左已镶嵌/右请选择/列表 2 枚其余方石/前往合成/卸下/替换）；「卸下」→ r2890 确认；23:34:10 **`3678 seq=44 body=8 1803100108012001`** → `MountStone ok … opType=1 removed=[3] mounts=[]` → 3679+552 → r2891（3 空槽/请镶嵌/镶嵌）。
- 冷却实现后：23:35:44 重挂（`3678 seq=26 … 2000` ok）；23:36:09 卸下（`3678 seq=35 … 2001` ok）→ 存档 stone3 `coolDownExpireSec=1798601769`（≈now+43200）；重开方形槽弹窗 r2894：辉石·旭显示「镶嵌冷却」灰态。
- 收尾：恢复 `_save_before_r173.json`（期间因误触招募/引导使存档被污染为 52 英雄/197 抽，已重新恢复）→ 默认重启 → 核对干净档：15 英雄/22 道具/7003=150/coins15=1000013746/coins1=1000000019/sp=1350/poolTotal={'2':5,'600':13,'203':6,'7':5,'700':1,'201':6}/total=42/hero_arms=[]/stones=[]/无 211xxx、25031/25032/25034/25035、25036。⚠️ 客户端随后自动重启并进入新手引导巡游（Menu_HeroTrial/MilitaryExercise/ProfessionMain… 自动翻页），**未能截到本轮干净主城终图**（干净存档已按文件核对；R178 干净主城图 r2880 保留）。

## 5. 自建规则 ⚠️ 与边界

- 自建 ⚠️（官方服务端处理未抓到）：opType 0=镶嵌/1=卸下（卸下 opType=1 见客户端反汇编）；同槽旧石自动卸下后替换；卸下写 `coolDownExpireSec=now+43200` 且冷却中拒绝镶嵌（`STONE_COOLDOWN`）；错误码集合自定义；`unlocked`/槽里程碑未校验（客户端 `unLockSlotNum` 控制点击）。
- 未实现 ⚠️：ComposeStone 3680/3681、DecomposeStone 3682/3683、SetAutoDecomposeStone 3684/3685、ChangeStoneLockState 3686/3687（协议字段已从 proto 确认；服务端暂走通用空回或未处理）；符文石获取途径（清剿秘宝盗贼/活动/合成/分解）；`Menu_EquipageCameoSynthesis`/`Menu_Package_Cameo` 解包/合成/分解/锁定 UI 未实机；词条数值→英雄/部队属性联动、战力、评分/拍卖绑定未验证；`dropped/deleted` 脏字段未发（全量 `cleared=true` 快照）。
- 测试注入：符石实例与测试档为注入（`_save_r179_stone_test.json`）；正式获取途径未做。

## 6. 证据/文档

- 日志：`analysis/r179_stone_live_log.txt`（窗口 23:18–23:49，匹配 3678/3679/MountStone/Login_C2S）。
- 截图（`docs/screenshots/`，887 起）：887 r2881 详情符文石槽；888 r2882 符文石界面；889 r2883 空选择弹窗；890 r2884 方形槽列出注入符石（3 枚+词条）；891 r2885 镶嵌绑定确认；892 r2886 12h 冷却提示确认；893 r2887 镶嵌后左槽辉石·旭/基础属性 英雄谋略 0.25/替换；894 r2889 换石弹窗（卸下/替换）；895 r2890 卸下确认；896 r2891 卸下后空槽；897 r2894 卸下后重开列表「镶嵌冷却」。
- 文档：清单 D16 / §CS Round 179、README §150、update-record §175；既有 D10 R169 连续招募口径与 D16“重置主流程实机 ✅ / 成功弹窗返还明细 ⚠️”保持。
- 下一批：D16 符文石收尾（3680–3687 合成/分解/自动分解/锁定 + 获取途径 → 实机；词条/属性联动）→ D16 雕纹 3651/3652（`PopupBox_EquipageCarveReplace` 入口/脚本）→ 符文石 → D15 判定源 → H7 其余榜 → D10 剩余。
