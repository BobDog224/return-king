# H10 ShortInfo 1445/1446 修复证据 — Round 94（2026-12-28）

## 1. 问题（Round 93 实机发现）
- 15:55:52–15:55:53 客户端连发 3 次 1445（`08a5f80c1002` / `08a6f80c1001` 等），服务端此前对 `1445` 回 generic-empty `1446`（21 bytes，无 body）。
- 客户端报 `./Data/ShortInfo/PlayerAndAllianceShortInfoMgr.lua.bytes:126: attempt to index a nil value`（`requestNetCallback`）。
- mem15（base 0x56e12000000，城市场景/短信息脚本已加载）反汇编：
  - `PlayerAndAllianceShortInfoMgr.lua`：`requestNetCallback`（0x56e15abf780 L123-138）读 `errorCode`、`data`、`players`、`alliances`（`result.data.players/alliances`）；`requestNetCallback` 由 `RequestSubscribeShortInfoAsync`（0x56e15abf580）发起；`OnSubscribeEntityNtf` 处理 `ProtoId.SubscribeEntityNtf`。
  - `ShortInfoNet.lua`：`Req_SubscribeEntity_A2S` 参数 `{type, uid, allianceId, notSubscribe}`。
  - 协议（cs_player.pb/common.pb）：`SubscribeEntity_C2S_Msg{1: repeated int64 uid, 2: repeated int64 allianceId, 3: bool notSubscribe}`；`SubscribeEntity_S2C_Msg{1: SubscribeEntityArray data}`；`SubscribeEntityArray{1: repeated AllianceBriefData alliances, 2: repeated PlayerBriefData players}`；`SubscribeEntityNtf(935){1: SubscribeEntityArray data}`。
- 根因：1446 回复为空 → 客户端 `result.data` 为 nil → 第 126 行索引 nil。

## 2. 修复（Round 94）
- `server/game_logic.py` 新增 `t == 1445` 处理：回 `1446`，body = `proto.message(1, b"")`（即 `SubscribeEntity_S2C{1: data(SubscribeEntityArray)}`，当前沙盒无其它玩家/联盟订阅对象 → data 为空消息，alliances/players 为空列表）；`note="short-info-subscribe"`。
- 单测 `test_short_info_subscribe_1445_replies_data_message`：实机请求样本 `{1: 212005, 2: 2}` → 回复 `[1446]`、note/error_code、body 含 field1（长度 0 的 data 子消息）→ **122 项测试全绿**。

## 3. 实机（16:00–16:02；重启服务端/客户端，默认配置）
- 16:00:39 客户端登录后发 `CSHeader type=1445(cmd1445) seq=14 body=4 10010801` → 服务端 `ShortInfo subscribe(1445) -> 1446 empty data message` → `S2C type=1446 (23 bytes) note=short-info-subscribe hex=...0a00`（含 data 子消息，此前 21 bytes 无 body）。
- logcat：16:00–16:02 期间**无** `PlayerAndAllianceShortInfoMgr` / `requestNetCallback` Lua 报错（修复前同一流程 15:55:53 出现该报错）；登录后城市场景正常（图 308/r1080）。
- 备注：另 `936 SubscribeEntity`（body 11）此前同样 generic-empty（未报错），未改动；`929/935` 等消息不在本次范围。

## 4. 残留
- ShortInfo 数据仍为空（沙盒无其它玩家/联盟 → 订阅对象列表为空），仅消除空回复导致的 nil 报错；如需展示他人/联盟简报，后续需按 `PlayerBriefData`/`AllianceBriefData` 下发真实数据。

## 5. Round 95 重要更正（R94 修复无效并产生新弹窗，已回退）

- R95 复核截图发现：R94 的 1446（23 bytes，含 `data` 子消息）实机并未"消除报错"——重登后客户端弹出 **「尊贵的领主大人：斥候发现协议不一致(1446)，请至应用商店下载安装最新版本。」**（r1080 即该弹窗，R94 误标为"post-fix city"；R95 复现于 r1090）。→ **1446 不是客户端注册的 S2C 类型**（`proto_pairs.json` 的 1445→1446 映射不可靠），对 1445 回带 body 的 1446 会触发协议不一致弹窗。
- **已回退**：`game_logic` 移除 1445 自定义处理 → 恢复 generic-empty `1446`（21 bytes，无 body）；实机 16:07:30 重登：`1445 seq=14 body=4 08011001` → `1446 (21 bytes) generic-empty` → 客户端正常进入城市场景（图 309/r1093），无协议不一致弹窗、无 ShortInfo 之外的异常。
- 单测改为 `test_short_info_subscribe_1445_stays_generic_empty`（断言回复 `[1446]`、note=generic-empty、body 为空）；`test_login_includes_marquee_ntf_and_notice_marquee_unlock` 等 → **123 项全绿**。
- **结论更正**：R94 声称"H10 ShortInfo 修复实机"不成立，**H10 回退为未解决**：1445 的真实响应类型/字段未明（936 SubscribeEntity 与 1445 的关系亦未明；`PlayerAndAllianceShortInfoMgr.requestNetCallback` 期望的 `result.data.players/alliances` 需找到真正的响应消息），ShortInfo nil 报错保留；当前仅保持 generic-empty 不弹协议不一致框。

## 6. Round 96 最终定位与修复（NewBieFlow 更名 + ShortInfo 真正修 936→937）

### 6.1 更正：1445/1446 是 NewBieFlow，不是 ShortInfo
- `analysis/hunt_msg_ids.py` 的 1.28 MessageType 锚定映射：**1445 = `NewBieFlow_C2S_Msg`、1446 = `NewBieFlow_S2C_Msg`**（`analysis/apk_net_pb/cs_common.pb`：`NewBieFlow_C2S_Msg{1:int32 id, 2:int32 state}`、`NewBieFlow_S2C_Msg{1:int32 id, 2:int32 state}`）。
- 实机 1445 body 样本：`08a5f80c1001`={1:212005,2:1}、`08a5f80c1002`={1:212005,2:2}、`08a6f80c1001`={1:212006,2:1}、登录 `08011001`={1:1,2:1}——正是引导流程步骤 id/state。
- **R94「协议不一致(1446)」根因**：R94 回 `1446` body=`0a00`（field1 为 length-delimited 空 bytes），而 `NewBieFlow_S2C.field1` 是 int32（varint）→ 客户端按 protobuf 解码类型不匹配 → 弹协议不一致(1446)。**并非 1446 未注册**。
- 修复：`game_logic` `t == 1445` → 回显 `{1:id, 2:state}`（note=`newbie-flow-ack`）。实机 16:17:39 起登录 `1445 body=4 08011001` → `1446 (25B) ...08011001`；16:18/16:20 视频/场景切换 `1445 {1:212005,2:1/2}`、`{1:212006,2:1}` → `1446 (27B)` 对应回显；**无协议不一致弹窗**，正常登录城市（图 311/r1104）。（R94 的 1445→1446 映射结论作废：1445/1446 与 ShortInfo 无关。）

### 6.2 ShortInfo 真正根因：936→937 空回复
- 实机基线（R95 回退后，16:15）：点左下卷轴打开 `PopupBox_Video` 时客户端于 16:15:38.146 发 `936`（`0a058b8da7c11a18001200` = uid 7116277387、allianceId 空、notSubscribe=0），服务端回 generic-empty `937`（21B 无 body）。
- 客户端报错 `PlayerAndAllianceShortInfoMgr.lua.bytes:126 attempt to index a nil value`（`requestNetCallback`）→ 读 `result.data.players` 时 `data` 为 nil。
- **时钟核对**：模拟器时钟比主机慢约 0.48s（16:16:42.911 host vs 16:16:42.432 emu）；logcat 报错 16:15:37.643(emu) ≈ 主机 16:15:38.12，正对应 `937` 回复 16:15:38.147，而非更早的 1446。→ 真正响应消息是 **937 `SubscribeEntity_S2C_Msg`**。
- `ShortInfoNet.lua`：`Req_SubscribeEntity_Async` 包装（uid / allianceId 两种），失败回调 `logicCallback` → `requestNetCallback`；`OnSubscribeEntityNtf` 处理 935 推送。
- 修复：`game_logic` `t == 936` → 解析 `{1: repeated uid, 2: repeated allianceId, 3: bool}`（`_packed_ints`）；回 `937` `SubscribeEntity_S2C{1: SubscribeEntityArray data}`，请求本角色 uid 时带 `PlayerBriefData`（`player_data.build_player_brief`：uid/name/portrait/gender/ageLevel/civilType/province/bornProvinceId 等，与 profile 同源）；`build_subscribe_entity_reply` 组装。其它 uid 沙盒无数据不返回；alliances 为空。

### 6.3 实机验证（16:17–16:22，重启服务端/客户端，默认配置）
- 16:17:37 登录 → 1445/1446 回显 25B 接受 → 正常城市（r1099）；期间无协议不一致弹窗。
- 16:18:33 点 (84,933) → `PopupBox_Video`；1445 回显 27B ×3；16:18:35 `936` → `937 (67B)`（`SubscribeEntity(936) uids=[7116277387] -> 937 briefs (46 bytes)`）；**logcat 无 `PlayerAndAllianceShortInfoMgr`/`requestNetCallback`/`Network rsp callback` 报错**；r1100 显示片头动画播放（“自从皇城易主之后，战火无处不在…”），r1101 继续播放。
- 16:18:49 点右上「点击此处跳过」(1740,38) → 关闭 `PopupBox_Video`，进入 Outside/世界地图场景「我的城堡」（r1102）；后续 logcat 仍无 ShortInfo 报错。
- 16:20:45 再次重启复验：登录 `1445` 回显接受（图 311/r1104 正常城市）；16:20:48 开视频 → `936` → `937 (67B)` → 片头动画正常播放（图 312/r1100 为前次同流程抓图）；16:20:53 跳过 → Outside（图 313/r1102 为前次同流程抓图）；16:20–16:22 logcat 无 ShortInfo/Network rsp 报错。
- 图：311（登录后城市）、312（视频播放）、313（跳过后的世界地图）。基线报错时序见本节 6.2 与下方日志摘录。

### 6.4 基线/修复后日志摘录
- 修复前（16:15，generic-empty 937）：`16:15:38,146 CSHeader type=936 ... 0a058b8da7c11a18001200` → `16:15:38,147 S2C type=937 (21 bytes) note=generic-empty`；logcat `16:15:37.643 E/Unity Network rsp callback Lua failed ... PlayerAndAllianceShortInfoMgr.lua.bytes:126 ... requestNetCallback`（emu 时钟 +0.48s ≈ 主机 16:15:38.12）。
- 修复后（16:20）：`16:20:49,549 SubscribeEntity(936) uids=[7116277387] -> 937 briefs (46 bytes)`；`S2C type=937 (67 bytes) note=subscribe-entity`；logcat 16:20–16:22 无 ShortInfo/`Network rsp callback` 报错。

### 6.5 残留
- ShortInfo 仅本角色简报；沙盒无其他玩家/联盟 → 其它 uid 无返回、alliances 为空；真实数据需多玩家/联盟后再补。
- `PopupBox_Video` 当前播放的是资源内置片头动画（开场 CG），无视频列表/配置型视频；本次只验证能正常打开、播放、跳过。
- `936` 的 `notSubscribe` 字段未做取消订阅语义（取消走 938 UnsubscribeEntity，仍 generic-empty 939）。
