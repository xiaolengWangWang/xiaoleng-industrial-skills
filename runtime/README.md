# 默认运行层 · Engine V11.0.0

先按[快速开始](../docs/quickstart.md)安装锁定依赖。命令在仓库根目录执行。

| 命令 | 用途 |
| --- | --- |
| `validate job` | 校验知识、素材、分镜和时间轴之间的引用与交接 |
| `draft` | 生成双轨字幕和清单。加 `--poster --font <字体路径>` 可输出三规格海报及 SVG |
| `episode` | 使用明确指定的中文字体生成整集草稿 MP4 和双轨字幕，需要 FFmpeg 和 FFprobe |
| `inspect` | 独立复核草稿的文件哈希、字幕、解码帧数及画面参考 |
| `review` | 使用可信审核者公钥校验已签名的审核证据包 |

生成并复核示例整集草稿：

```sh
python -m runtime.cli episode examples/modbus_fc03_draft.json --font /path/to/NotoSansCJKsc-Bold.otf --out build/modbus-fc03-episode
python -m runtime.cli inspect build/modbus-fc03-episode
```

默认素材目录在首次运行时从固定提交恢复。若已有一套兼容的素材注册表和图片，可用 `--assets-root` 指定目录。历史引擎见[版本矩阵](../docs/version-matrix.md)。

## 渲染与素材

- `assets.AssetCatalog`：注册表、安全路径与真实分辨率。
- `audio.mux_audio`：显式音轨、时长限制、最终 AAC 响度及 G05 复查。默认延续旧版 -16 LUFS，允许明确选择 -14 LUFS，不代表逐词对齐。
- `layout`、`poster`、`video.VideoRenderer`：共享布局、三规格海报、原生画布、真实字体 cmap、术语高亮和限时编码。单排拓扑限 1–8 节点，超限须拆镜；不支持任意拓扑、完整系列或全帧语义校验。
- `scripts/audit_archives.py`：历史清单检查。原始缺失归档仍明确记录。

## 整集草稿音频

可按分镜顺序重复指定 `--wav /path/to/cue.wav`。音频输入要求 48kHz 单声道 PCM16；由实际样本数重建逐句时间轴，超节奏范围或异常声音拒绝。没有音频时标记 silent_srt；有音轨也仅为草稿，声音来源授权、实际语义及逐词对齐尚须人工证据。当前仍限制一镜一句、1–8 节点单排拓扑。

## 协议与交付证据

- `runtime.industrial`：S7 非优化 DB 地址/标量、PROFINET 保守命名与重复身份、EtherCAT WKC 与 AL 状态离线诊断。参考 [Siemens](https://docs.tia.siemens.cloud/r/simatic_s7_1200_manual_collection_eses_20/plc-concepts/data-storage-memory-areas-i/o-and-addressing/using-absolute-addressing-to-access-cpu-data)、[PI](https://us.profinet.com/profinet-addressing-parameters/)、[Beckhoff](https://infosys.beckhoff.com/content/1033/tc3_io_intro/1257993099.html)。不代表在线协议互操作通过。
- 渲染阶段检查静态区域、设备图、字幕字形及逐帧动态粒子的几何边界；尚非成品逐帧 OCR/人工视觉验收，不自动标 G09 PASS。
- `runtime.alignment` 校验外部词级时间戳与逐句音频 SHA256、TTS 文字一致性；不生成真实配音或判定识别正确。
- `python -m runtime.cli inspect ./episode` 独立核对成片哈希、双轨 SRT、实际解码帧数与 G05；其他门禁保持 NOT_RUN，不会自动发布。

## 依赖供应链

CI 使用 `requirements-dev.lock` 中冻结的 wheel SHA256 白名单，且只安装二进制 wheel。九个版本及对应哈希来自两次独立成功 CI 生成的 PyPI 发布元数据；变更版本时运行 `python scripts/resolve_dependency_hashes.py requirements-dev.txt requirements-dev.lock`，检查差异后提交。CI 检查锁文件与版本清单一致，并在隔离环境用 pip-audit 扫描锁定的应用依赖；无已知漏洞并不等于无漏洞，系统包与扫描器依赖不在该报告范围。Actions 已固定完整 SHA。当前验收平台为 Ubuntu/Python 3.11，其他平台需验证可用 wheel。

## 解码成片全帧复核

整集编码保存实际输入帧的 96×54 亮度参考序列 `frames.luma`，最终 MP4 全帧解码后逐帧比较总体亮度误差、底部字幕区域误差及大误差像素比例，参考文件 SHA256 和预期画布写入 manifest。独立 inspect 再次验证文件、帧数、参考哈希和亮度差异。该检测可发现大范围画面偏差，但不等同于逐字 OCR、色彩精确复原、完整语义或人工 G09 验收。阈值需经真实交付样本继续验证。

## 原生高清整集与企业模式

企业模式改为程序生成中性网格背景，不继承频道背景；对知识、分镜、设备标签、字幕进行 Unicode 归一化后的频道品牌词拦截，且拒绝人物立绘与角标。SVG/海报也接入同一检查。设备原图可能含厂商品牌或其他视觉标识，仍需人工审阅；不宣称自动零品牌认证。

CI 验证两部 25 秒、750 帧的原生 2560×1440 / 3840×2160 无声整集验证，以及真实黑屏、截断、损坏、规格不符、缺失音轨、参考帧错误注入。编码及解码限制线程数以降低 4K 内存峰值。原始设备素材分辨率不变，不宣称全库 4K 重绘。

## 发布证据包

`review` 是唯一的签名验收入口。签名、媒体和证据检查齐全时返回 `review_packet_complete`；出现阻塞则返回 `blocked` 和非零退出状态。发布需要操作者批准。旧命令 `review-packet` 调用同一验证器并保留原退出行为。

`python -m runtime.cli review ./episode --packet review-packet.json --signature review-packet.sig --reviewer-key /trusted/reviewer-public.pem --evidence-dir ./evidence`

证据包 schema_version=1.0，包含 manifest_sha256、review（review.schema.json）、evidence（证据文件名→SHA256）、voice_authorized（布尔）、voice_authorization_evidence（文件名）。门禁和评分 evidence、technical_sources、speech_alignment_evidence 均引用 evidence 目录内文件名。由受信任审核者在离线环境用 Ed25519 私钥签署完整 JSON 字节：`openssl pkeyutl -sign -inkey reviewer-private.pem -rawin -in review-packet.json -out review-packet.sig`。公钥须来自操作者可信配置，不接受由证据包自带的公钥。验证重新解码成片、检查双 SRT、画面参考、manifest 及证据哈希、签名、十一门禁与七项分数，独立测量最终有声音轨，完整 4K 评审要求 3840×2160。签名只能证明受信任审核者对证据包签字，不能证明人工结论为真；输出仅为证据包完整性和阻塞项，绝不自动发布。实际 G07 高清素材、G10 真实逐词对齐、G11 完整系列及人工现场验证仍须真实证据。

## 视觉缺陷修复

等亮度异色帧在旧版灰度比较中不可区分（RGB 255,0,0 与 0,130,0 的灰度均为 76）。当前改为 96×54 RGB24 参考，按像素最大通道误差比较，保留原有阈值，并加入实际编码色彩替换反例。旧 frames.luma 草稿需重新生成；不将旧灰度证据冒充色彩验收。参考仍为降采样，不能替代逐字 OCR 或人工视觉审阅。历史归档不变。
