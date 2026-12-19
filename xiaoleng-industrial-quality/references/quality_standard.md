# 小冷工业技术视频 100 分验收标准与评审模板（V10.6.3 / Engine V11.0.3）

> 仓库 CI 检查、引擎回归测试、分镜预览与成片评审须分别记录，互不替代。

## 1. 七项权重证据清单

| 项目 | 权重 | 100 分达标条件 | 必须记录的证据 |
|---|---:|---|---|
| `technical_accuracy` | 25% | 逐条知识与官方版本一致；报文、数值、拓扑、方向与异常分支全部准确；与分镜/字幕同源无夸大 | 官方依据、版本号、适用范围、报文验算记录、审核时间点 |
| `cover_brand` | 10% | 风格统一、主体清晰、标题完整无裁切、手机缩略图可辨识（企业模式无小冷标识） | 封面原图与手机缩略图目检记录 |
| `body_visual` | 20% | **零缺字方块（Tofu）**、**右下角立绘零压边**（高度 `<= 195px`，与卡片留白 `>= 12px`）；全镜无越界遮挡 | `fontTools` 缺字扫描结果（0 缺字）+ 立绘边界复核 + 全片正常速播放与关键帧记录 |
| `animation` | 15% | 单向字节流无回弹；请求/响应/状态/方向/异常过程准确；硬切无旧字幕重影 | 各阶段时间戳、异常分支核对与观看记录 |
| `subtitle` | 10% | `_display.srt` / `_tts.srt` 双轨一致，零重叠、防误读、断行均衡，与真实口播对齐 | 双轨 SRT 校验结果、逐句口播校对、字幕关键帧 |
| `video_encoding` | 10% | 优先 `MP4 (H.264 / YUV420P)`，分辨率/帧率/时长达标，全片完整解码，黑屏 `< 0.20s` | FFprobe 输出、FFmpeg 解码与 blackdetect 日志、封装编码确认 |
| `audio` | 10% | 合法真实逐句口播，无杂音/削波，实际响度一致，词句同步，音色符合模式要求 | 实际音轨文件、响度检测与听审记录、语音对齐误差证据 |

## 2. 人工发布评审模板（`review.txt` 结构）

```text
reviewer: <审阅人姓名>
review_date: <YYYY-MM-DD>
release_target: <full_audio_release | silent_srt_draft>
video_file: <文件名.mp4>
video_codec: <H.264 / YUV420P>
video_sha256: <实际计算值>
srt_display_file: <文件名_display.srt>
srt_display_sha256: <实际计算值>
srt_tts_file: <文件名_tts.srt 或 NONE>
tofu_glyph_scan: <0 missing glyphs | 未运行>
runtime_glyph_audit: <0 missing across all frames | N/A(template)>
scale_audit: <devices min-max x, mascot x, bg x | N/A>
crop_1to1_check: <PASS (slices listed) | N/A(<4K)>
custom_motion_audit_json: <文件名与 SHA-256 | N/A(template)>
layout_safety_5rules: <PASS | FAIL | N/A(template)>
mascot_clearance_check: <height<=195px, gap>=12px | N/A(enterprise)>
official_references: <官方标准及版本>
audio_loudness_and_alignment: <真实口播来源、响度复核与误差记录，无音频填 NONE>

scores:
  technical_accuracy: <0-100> | evidence: <具体核验记录>
  cover_brand: <0-100> | evidence: <目检记录>
  body_visual: <0-100> | evidence: <缺字扫描+立绘边界+关键帧记录>
  animation: <0-100> | evidence: <阶段时间点核对>
  subtitle: <0-100> | evidence: <双轨SRT与口播对照>
  video_encoding: <0-100> | evidence: <FFprobe/FFmpeg/H.264日志>
  audio: <0-100> | evidence: <响度听审与对齐记录>

gates:
  G01..G11: <逐项填写 PASS / FAIL / NOT_RUN / NOT_APPLICABLE 及证据>

decision: <APPROVE | DRAFT_ONLY | REJECT>
```
