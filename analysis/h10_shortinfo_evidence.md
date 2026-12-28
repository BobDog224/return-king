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
