# 审计整改运行层（开发中）

基准 08f3091。原始 imports/ 保持字节不变。此目录为独立修复实现，尚未替代主线 Skill 声明的历史运行版。

当前提交处理：G05 解码失败误放行、评分非法值、TTS 数值和中文边界、字幕术语与行数、时间轴连续性和字幕输出目录限制。
接口有意变更：G05 需要明确宽高、帧率、时长、音频预期；双轨导出需要 duration_s，不能覆盖已有文件，无法安全断行的长 cue 必须由上游拆分。
G05 mock 仅测试错误处理；实际媒体验证、音频、海报、布局、素材、协议扩展、Schema、跨平台、归档校验与发布门禁仍需后续实现。

运行：python -m unittest discover -s tests -p 'test_runtime_audit.py' -v

## 第二批与第三批实现（尚未验收）

- `assets.AssetCatalog`：注册表、安全路径与真实分辨率。
- `audio.mux_audio`：显式音轨、时长限制、最终 AAC 响度及 G05 复查。默认延续旧版 -16 LUFS，允许明确选择 -14 LUFS，不代表逐词对齐。
- `layout`、`poster`、`video.VideoRenderer`：共享布局、三规格海报、原生画布、真实字体 cmap、术语高亮和限时编码。单排拓扑限 1–8 节点，超限须拆镜；不支持任意拓扑、完整系列或全帧语义校验。
- `scripts/audit_archives.py`：历史清单检查。原始缺失归档仍明确记录。

实际媒体、字体、全片视觉、跨平台和运行级 CI 尚未验收。当前修复提交使用 [skip ci]，不降低正式发布门禁。

## 整集草稿入口（待 CI）

`python -m runtime.cli episode examples/modbus_fc03_draft.json --font /path/to/font.ttc --out ./episode`

可按分镜顺序重复指定 `--wav /path/to/cue.wav`。音频输入要求 48kHz 单声道 PCM16；由实际样本数重建逐句时间轴，超节奏范围或异常声音拒绝。没有音频时标记 silent_srt；有音轨也仅为草稿，声音来源授权、实际语义及逐词对齐尚须人工证据。当前仍限制一镜一句、1–8 节点单排拓扑。
