# Round 170（2026-12-29）：D16 装备碎片分解实机闭环——背包「装备碎片」→ 分解弹窗 → 3618 → 3619（熔火石/乌金陨铁）+552（207→210 测试）

## 0. 结论（实机 ✅；装备碎片来源仍 ⚠️ 见 §6）

- **入口与对象定位**：背包（`Menu_Package`）左侧页签含 **「装备碎片 7/1000」**；装备碎片 = ItemConfData **type=196 (`IT_HeroArmsCore`)** 的普通道具，itemId **211000–211972**（61 项，f5=对应装备 confId 200xxx，名称“<装备名>碎片”，品质 q3 稀有/ q4 史诗/ q5 传说），描述“重复获取装备<X>时，将转化为<X>碎片，可用于装备精炼”。
- **实机闭环**：背包→装备碎片页签→（有碎片时）右下 **「分解」** → `PopupBox_EquipageRefineResolve`（装备碎片分解）→ 品质筛选/全部放入 → 待分解 + 预计获得材料 → **「分解」** → 实抓 3618 `DecomposeArms_C2S {1: coreItem ItemArray{items:[{itemId,itemNum}…]}}` → 服务端按 `Equip_CoreItem_DecomposeRule` 扣碎片、返还熔火石/乌金陨铁 → **3619 `{1: itemRet ItemArray}` + 552** → HUD 熔火石/乌金陨铁即时更新、关闭重开弹窗列表已扣减、背包「全部」可见新材料、重启重连保持。
- **规则（TextClient `Equip_CoreItem_DecomposeRule`）**：稀有(q3)装备碎片→**1 熔火石**；史诗(q4)→**2 熔火石**；传说/专属传说(q5)→**20 熔火石 + 20 乌金陨铁**（`Equip_CoreItem_DecomposeRule_Fate` 另含命定，按品质同表）。熔火石=25034、乌金陨铁=25035（ItemConfData type=83）。
- **两次实机**：① 稀有竹节弓碎片×3 → 服务端 `consume={211000:3} ret={25034:3}`；② 百里剑碎片×2(q5)+洞幽羽扇碎片×2(q4) → `consume={211050:2, 211004:2} ret={25034:44, 25035:40}`；合计 **熔火石 47、乌金陨铁 40**（=3+4+40 / 40），与弹窗预计（3；44/40）逐项一致；重连后背包仍为 47/40、碎片 0/1000。
- 单测：**207→210 OK**（新增 `Round170DecomposeArmsTests` 3 项）。

## 1. 服务端改动

| 文件 | 改动 |
| --- | --- |
| `server/equip_arms.py` | 新增 `FRAGMENT_QUALITY`（61 个装备碎片 itemId→品质，取自 ItemConfData type=196）、`FRAGMENT_DECOMPOSE_REWARD`（q3→{25034:1}、q4→{25034:2}、q5→{25034:20,25035:20}）、`decompose_arms(p, fields)`：解析 3618 `{1: coreItem ItemArray}` → 全部校验（非碎片 NOT_FRAGMENT / 数量不足 ITEM_NOT_ENOUGH / 空 EMPTY_CORE_ITEM；校验通过后才扣减，避免部分生效）→ 扣碎片、入包材料 → 3619 body `{1: itemRet ItemArray}` |
| `server/game_logic.py` | 新增 3618 分支（置于 3620 之前）：`equip_arms.decompose_arms` → 失败回 3619 errorCode=1（error_msg=原因）；成功 `store.save` → `Reply(3619, info["body"])` + `RootAttrNtf(552)`；日志 `DecomposeArms ok consume={…} ret={…}` |
| `server/tests/test_protocol.py` | 新增 `Round170DecomposeArmsTests` 3 项：实抓 3618 body 解析+实机 3 稀有→3 熔火石+落盘 JSON；三品质全量 47/40；错误请求（数量不足/非碎片/空）拒绝且不改存档 |

- 客户端脚本线索（r169mem）：`PopupBox_EquipageRefineResolve`（装备碎片分解，R170 实机打开后已加载）；背包 `Menu_Package` 装备碎片页签；`Equip_CoreItemBag_DecomposeTitle=装备碎片分解`、`Equip_CoreItemBag_DecomposeTips=装备碎片背包`、`Equip_DecomposeAllTips=当前无可分解的装备碎片，或者装备碎片都已锁定，无法放入`、`DecomposeTips=装备碎片不足以分解，锻造获得更多装备碎片`、`EquipTransformDone=已转为装备碎片/已转化`（重复装备转碎片；未实机）。

## 2. 实机时序与抓包（19:43–19:56，客户端 pid 11596；图 782–796）

### 2.1 入口探索
- 主城→背包（`Menu_Package`，r2643）：左侧页签 全部/活动/增益/其他/加速/信物 9/800/挂饰 0/300/**装备碎片 0/1000**。
- 点「装备碎片 7/1000」（r2644）：空时“当前没有物品哦”，无分解按钮。
- 铁匠铺→装备列表（r2641，干净存档无装备 → 空黑屏；与 R159 时注入装备后可见一致），本轮不用于分解入口。

### 2.2 测试数据注入（如实：装备碎片来源链未实机）
- 备份 `_save_before_r170.json`；向存档 `items` 注入三类碎片（ItemConfData 真实 itemId）：`211000=3`（竹节弓碎片 q3）、`211004=2`（洞幽羽扇碎片 q4）、`211050=2`（百里剑碎片 q5）→ 重启重连。
- 背包「装备碎片」显示 **7/1000**：百里剑（金框 2）、洞幽羽扇（紫框 2）、竹节弓（蓝框 3）；右侧详情“竹节弓碎片，重复获取装备竹节弓时，将转化为竹节弓碎片，可用于装备精炼”；右下出现 **「分解」**（r2645）。

### 2.3 分解弹窗（`PopupBox_EquipageRefineResolve`，r2646）
- 标题「装备碎片分解」；左侧「装备碎片背包 3/1000」+ 品质筛选下拉「稀有碎片」（选项：全部装备碎片/命定碎片及以下/专属碎片及以下/传说碎片及以下/史诗碎片及以下/稀有碎片，r2653）；「全部放入/全部取消」；右侧「待分解」「获得材料 熔火石/乌金陨铁」「分解」；顶栏 HUD 熔火石/乌金陨铁 +。
- 稀有筛选下点「全部放入」：待分解 竹节弓×3；预计获得 **熔火石 3 / 乌金陨铁 0**（r2647）；分解按钮点亮。

### 2.4 第一次分解（稀有×3）
- 19:46:33（服务端尚未实现 3618 时）首次点击：实抓 **`CSHeader type=3618(cmd3618) seq=28 err=0 body=10 0a080a06100308b8f00c`**；当时服务端回 `3619 (21 bytes) note=generic-empty`（未处理），客户端无成功刷新 → 以此抓到请求形状：
  `{1: coreItem ItemArray{items:[{1:itemId=211000, 2:itemNum=3}]}}`（body 10B，ItemInfo 字段序为 itemNum 先/ itemId 后，protobuf 无语义差异）。
- 实现后重启（19:48:03 Login）重连：`PopupBox_EquipageRefineResolve` 恢复待分解 竹节弓×3、预计 熔火石3（r2649；服务端仍持有 3 碎片）。
- 19:48:26 再点「分解」：实抓 `3618 seq=24 body=10 0a080a06100308b8f00c` → **`DecomposeArms ok consume={211000: 3} ret={25034: 3}`** → `S2C 3619 (31 bytes) note=decompose-arms … hex=001308a31c101828b4b0858dac3430ecb0858dac340a080a0608cac3011003` + 552。
  - 界面（r2650）：HUD 右上 **熔火石 3 / 乌金陨铁 0**；待分解清空、获得材料归 0/0；弹窗左侧列表暂仍显示旧值 3/1000（同会话刷新延迟）。
  - 关闭弹窗回背包（r2651）：**装备碎片 4/1000**，竹节弓×3 消失，剩百里剑×2、洞幽羽扇×2。
  - 存档：`211000` 移除、`25034=3`；`211004=2、211050=2` 保留。

### 2.5 第二次分解（传说×2 + 史诗×2）
- 重开弹窗（r2652）：默认稀有筛选为空 → 显示 `DecomposeTips`「装备碎片不足以分解，锻造获得更多装备碎片」+「前往锻造」。
- 筛选切换「全部装备碎片」（r2653→r2655）：背包 4/1000（百里剑×2、洞幽羽扇×2）；「全部放入」待分解两者 → 预计 **熔火石 44 / 乌金陨铁 40**（q5×2=40+40、q4×2=4+0，与规则一致）。
- 19:52:12 点「分解」：实抓 **`3618 seq=66 body=18 0a100a06100208eaf00c0a06100208bcf00c`**（`{items:[{itemNum:2,itemId:211050},{itemNum:2,itemId:211004}]}`）→ **`DecomposeArms ok consume={211050: 2, 211004: 2} ret={25034: 44, 25035: 40}`** → `S2C 3619 (39 bytes) note=decompose-arms …` + 552。
  - 界面（r2656）：HUD **熔火石 47 / 乌金陨铁 40**；待分解空、获得材料 0/0；弹窗左侧列表同会话延迟。
  - 关闭回背包（r2657）：**装备碎片 0/1000**、“当前没有物品哦”；空时无「分解」按钮（点原位置无响应，r2658 仍背包空页）。
  - 存档：`211000/211004/211050` 均无；**`25034=47`、`25035=40`**。

### 2.6 重登保持（19:53:31 Login_C2S）
- 重启服务端→重连（19:53:32 rsp succ）→ 背包「全部」（r2660）：可见新增 **熔火石 ×47**（红）、**乌金陨铁 ×40**（灰）；装备碎片 0/1000。存档同值（`items 24`）。

### 2.7 干净态恢复
- 恢复 `_save_before_r170.json` → 默认重启 → 19:56:28 重连 → 主城（r2661）；核对：**15 英雄 / 22 道具 / 7003=150 / coins15=1000013746 / coins1=1000000019 / skill_points=1350 / poolTotal 同 R168 / totalRecruitCnt=42 / hero_arms=[] / 无 talents；无 211000/211004/211050/25034/25035**；服务端运行中（默认模式）。

## 3. 单测（207→210 OK）

- `Round170DecomposeArmsTests`：
  1. `test_decompose_captured_body_round170`：实抓 body `0a080a06100308b8f00c` 解析为 `{211000:3}`；注入 `211000=3` → `[3619,552]`、error 0、itemRet `{25034:3}`、`211000` 移除、`25034=3`、落盘 JSON 同值。
  2. `test_decompose_all_qualities_round170`：`211000:3 + 211004:2 + 211050:2` → itemRet `{25034:47, 25035:40}`，碎片键全移除、材料入包 47/40。
  3. `test_decompose_rejects_bad_requests_round170`：数量不足 `ITEM_NOT_ENOUGH`、非碎片 `NOT_FRAGMENT`、空 body `EMPTY_CORE_ITEM`；均 errorCode=1 且不扣不发。
- 全量：`python -m unittest discover -s server\tests` → **Ran 210 tests … OK**（工作区与镜像）。

## 4. 证据文件
- `analysis/r170_decompose_arms_live_log.txt`（16 行：19:45 Login、19:46 首次 3618→generic-empty 3619、19:48 分解3→3619 31B、19:52 分解44/40→3619 39B、19:53/19:56 Login）
- `analysis/r170_scan_coreitem_scripts.py`（r169mem 全脚本扫描确认分解/转化 UI 尚未加载——后经实机打开 `PopupBox_EquipageRefineResolve`）
- `analysis/prefabs_r170/`（设备拉取的装备相关 prefab，仅勘查）
- 图 782–796（`docs/screenshots/`，对应 `analysis/r2643…r2661.png`）
- 文档：清单 D16/§CS Round 170、README §141、update-record §166

## 5. 下一批
- D16 剩余：**装备碎片来源**（重复获取装备→转化为碎片 `EquipTransformDone`/锻造重复处理 + `heroArmsInfo.coreTotalCnt`）、**3655 拓印**（`PopupBox_EquipageChange` 已加载，RequestInheritArm(equipUid, curSelectUId)→3655；需 2 件同品质装备与培养数据）、精炼/符文石/雕纹、重置成功弹窗返还明细（维持 ⚠️）。
- D10 复刻池 5 连/10 连抽查；D15 判定源（如需运行时打点）。

## 6. 边界 ⚠️
1. **装备碎片来源未实机**：本轮分解使用的碎片为**存档注入**（真实 itemId 211000/211004/211050）。官方“重复获取装备转化为碎片/锻造获得更多装备碎片”（`EquipTransformDone`、`coreTotalCnt`、背包上限 1000 的满仓提示与「前往分解」跳转）尚未实现/未实机；当前服务端锻造仍每次生成新 uniqueId 装备实例，未做重复→碎片转化。
2. 3618 不校验道具锁定（本服无锁定模型；弹窗有锁图标）；命定/专属碎片按品质同表处理（`Equip_CoreItem_DecomposeRule_Fate` 的命定档未单独实机）；`itemRet` 未附 time 字段（与 R161 reset 口径一致，客户端正常刷新+552）。
3. 同会话弹窗左侧列表不随 3619/552 即时刷新（关闭重开即正确；HUD 与背包页即时）；属客户端/既有刷新延迟模式，未在服务端额外推送列表。
4. 仅实机 q3×3、q4×2、q5×2 两类请求；未实机 `全部取消`、逐项点选/减号移除、满仓 1000 上限、命定/专属碎片、`分解规则` 说明弹窗。首次无处理时 3619 generic-empty 已被实现替换。
