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
