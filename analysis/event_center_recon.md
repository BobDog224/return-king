# H3/H4 活动中心/新君专属入口勘查 — Round 93（2026-12-28）

- 主城顶部「活动」→ `Open stack UI, UIName: Menu_EventNew`（15:55:00）：**活动中心打开但内容空白**（图 305/r1060：仅标题“活动中心”、右上 9999M/腾讯客服、左侧竖线与底部箭头，无活动条目；无 Lua 报错；服务端无对应请求）。
- 主城顶部「新君专属」→ `PopupBox_EventList_UGUI`（15:55:35）：**同样空白**（图 306/r1062：仅标题与货币栏；无 Lua 报错；服务端无对应请求）。
- 主城顶部「势力」→ `Menu_PowerValueDetail`（15:55:14，势力详情，正常打开）。
- 主城左下卷轴图标 (84,933) → `PopupBox_Video`（15:55:53）+ 客户端报错：`./Data/ShortInfo/PlayerAndAllianceShortInfoMgr.lua.bytes:126: attempt to index a nil value`（`requestNetCallback`）；同时服务端对 `1445` 两次回 generic-empty `1446`（seq 79/80，body 6）→ 新发现缺口：**ShortInfo 短信息回调数据缺失（1445/1446）**；`apk_net_pb` 中未见 ShortInfo 消息定义（需新内存 dump 反汇编 `PlayerAndAllianceShortInfoMgr`）。
- 结论：
  - H4 活动中心/新君专属：入口可开但**无活动数据**（客户端活动配置/列表未由服务端下发；活动系统为数据驱动，本私服仅热更过 HeroRecruitGeneralPool 1379），记 ❌/⚠️；需活动配置表与协议，暂不伪造活动/假按钮。
  - H3 里程碑：主城顶部未找到里程碑入口（势力/活动/新君专属均已探测），入口仍待定位。
  - 新缺口：`1445→1446` ShortInfo 回调 nil（打开 PopupBox_Video 即触发）；服务端 generic-empty 导致客户端 Lua 报错。
