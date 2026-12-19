# 定制原理动画与原生 4K（S=2）渲染规范（V10.6.3 / Engine V11.0.3）

当 `deep`（60–120s / 6–9 镜）剧集需要突破 Engine 固定单排 `topology` / `outro` 卡片模板、呈现时序交互、逐字节拆包或队列拥塞对比时，启用独立的 **`custom_motion`** 定制动画轨；产物**独立命名**（如 `<slug>_custom_1080p.mp4`、`<slug>_custom_4k.mp4`），严禁覆盖既有引擎契约版 MP4 与 ZIP。

## 1. 十套可复用高密动画原语（对应 `runtime.custom_motion.PATTERN_CATALOG`）

| 模式 ID | 适用协议场景 | 核心结构 |
|---|---|---|
| `startup_stepper_ladder` | 上电建联、握手协商（如 PROFINET DCP → UDP 34964 AR、OPC UA Session） | 顶部跨镜步进进度条 + 分阶段 UML 时序梯形图 + 右侧动态状态/参数卡 |
| `byte_stream_unpack` | 帧结构与二层直封拆解（如 RT `0x8892`、Modbus TCP MBAP、EtherCAT 子报文） | 连续滑动十六进制线速字节带 + 划除的绕开层跃迁弧 + 逐段抬升聚焦卡 + ID 分段条 |
| `dual_queue_vlan_compare` | 优先级调度、丢包与拥塞对比（如 `802.1Q` `VID=0 / PCP=6` vs 普通单队列） | 顶部 4 字节标签拆位条 + 上行单 FIFO 丢包陷门 + 下行硬优先快慢双队列 |
| `l3_barrier_jitter_ladder` | 跨网段边界、协议隔离与实时等级对比（如 L2/L3 路由墙 + NRT/RT/IRT） | 左侧红叉脉冲拦截墙 + 端口止步标记 + 右侧多等级时隙抖动对照轨 |
| `span_tap_mirror_compare` | 抓包接入方式对比（普通非网管口 vs. 双向 SPAN / 工业 TAP） | 上下行对照：普通口 0 帧红叉 vs. `RX+TX` 镜像彗星流 + 网卡 `Keep 802.1Q Tag` 开关 |
| `wireshark_filter_switcher` | 抓包过滤器分级定位（如 `pn_dcp` → `udp.port == 34964` → `pn_io` → `0x8892`） | 暗色模拟 Wireshark 窗口动态切换过滤栏、同步高亮行与右侧阶段卡堆叠 |
| `char_diff_hardware_rack` | 命名大小写/符号差异与硬件模块失配定位 | 逐字符差分块（如 `conveyor-io-01` vs. `conveyor_io_01`）+ 多槽位机架告警对比 |
| `cycle_counter_delta_chart` | 周期帧跳号与时延抖动超时判定 | 滑动周期帧时间带（标注丢帧空洞）+ 动态 `Time delta` 柱图与更新周期 / `3×` 看门狗基线 |
| `split_status_led_diag` | 网络丢包 vs. 从站自身停机双根因分流 | 左右分栏对比计数跳号与计数连续，联动 `APDU Status` 指示灯翻转（`DataValid`/`Provider`/`StationProblem`） |
| `rta_wire_explode_rack` | 二层实时报警帧拆包与槽位通道定位 | 线速字节带 + 错峰抬升聚焦卡（`0x8892`/`0xFC01`/`Slot/Sub`/`ChannelError`）+ `2.0 Hz` 闪灯机架 |

## 2. 原生 4K（`S=2` 逻辑缩放）工程要点

1. **严格复用时间轴与字幕**：读取上游 `job.json` 镜头与 `cue` 边界，确保与 `*_display.srt` / `*_tts.srt` 逐帧零漂移；字幕优先走 `balance_two_lines`（V10.6.3 标点与中文短语优先不断词）。
2. **逻辑坐标 + 物理重绘**：逻辑画布固定 `1920×1080`，通过 `runtime.custom_motion.ScaledDraw(draw, scale=S, glyph_missing=missing)` 直接在目标画幅绘制（1080p `S=1`、1440p `S=4/3`、4K `S=2`），所有字体按 `round(size * S)` 原生加载，`textlength()` 返回值除以 `S` 以防高亮词偏移。
3. **等比缩放与缩放比审计**：设备透明 PNG（`1024×1024`）与立绘（`640×880`）一律使用 `resize_aspect_fit(..., scale=S, tracker=audit)`（**禁用 `Image.thumbnail()`**，避免大图在 4K 卡片中比例失真）；背景使用 `resize_cover_bg()` 单次 LANCZOS 裁切。渲染完毕输出 `audit.summary()`，如实披露每项 `max_scale`（`<= 1.0` 为纯下采样，`> 1.0` 为上采样）。
4. **混排防缺字与全帧运行时审计**：等宽数字/报文标签一律经 `runtime.fonts.pick_font(text, mono_font=..., cjk_font=...)` 分流（含非覆盖字符自动切 CJK），渲染结束后强制调用 `assert_zero_missing()`，确保全片所有帧缺字方块为 **0**。
5. **转场口径**：默认沿用**硬切**；若定制动画在 `0.25s` 句间静音空档采用轻量叠化过渡（`<= 0.22s`），须核查转场首尾帧确认无双层字幕残影或混淆。
6. **4K 编码与 1:1 切片复核**：使用 `build_h264_cmd()` 导出 `yuv420p` + `+faststart` 静默 MP4（`>= 2160` 自动附带 `-profile:v high -level:v 5.1`）；除导出全部场景总览接触表外，4K 版本另用 `save_native_1to1_crops()` 导出 2–3 张未缩放 `1:1` 像素切片（如帧字段卡、红叉边界、小号 `MAC` 文本）执行人工锐度目检。

## 3. 五条 4K 防遮挡布局硬规（对应 `runtime.custom_motion.LAYOUT_SAFETY_RULES`）

1. **设备卡片底部留白**：设备框标题下方预留充足底边距，防止多行标签贴边或裁切。
2. **射线标签偏离轨迹**：动态彗星/报文流连线的说明胶囊严格偏移至线段上方或下方，严禁光球/文字相互穿越。
3. **图表基线标签避峰**：`更新周期`、`看门狗 3× 阈值` 等参考线胶囊锁定在预留稀疏象限，避开最高异常峰值柱。
4. **页眉右侧胶囊对齐**：相邻镜头的页眉右侧语境胶囊锁定统一右边界与垂直基线。
5. **垂直掉落动画上置标签**：含垂直剥离/掉落元素（如 `VID=0` 标签跌落）的镜头，将设备名移至图元上方，留空下方落点区。

## 4. 标准非模板验收 JSON 契约

渲染脚本完成后统一调用 `runtime.custom_motion.build_custom_motion_audit(...)` 落盘验收 JSON（固定写入 `template_visual_evidence: "NOT_APPLICABLE (custom_motion non-template track)"`、`runtime_missing_glyphs_count`、`black_segments_ge_0_20s`、`scale_audit`、`engine_1080p_untouched`、`engine_1080p_sha256`、`delivery_mode` 与 `release_eligible: false`），并保留原 1080p 引擎契约版 MP4 哈希不变。
