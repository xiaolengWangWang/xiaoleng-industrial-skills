# 小冷工业技术视频 100 分验收标准与评审模板（V10.4.0）

## 1. 七项权重证据清单

| 项目 | 权重 | 100 分达标条件 | 必须记录的证据 |
|---|---:|---|---|
| `technical_accuracy` | 25% | 逐条知识与官方版本一致；报文、数值、拓扑、方向与异常分支全部准确；无夸大 | 官方依据、版本号、适用范围、报文验算记录、审核时间点 |
| `cover_brand` | 10% | 风格统一、主体清晰、标题完整无裁切、手机缩略图可辨识（企业模式无小冷标识） | 封面原图与手机缩略图目检记录 |
| `body_visual` | 20% | 全镜无乱码/越界/遮挡；主设备占比充分；文字与连线清晰 | 全片正常速播放记录 + 关键帧尺寸边界复核 |
| `animation` | 15% | 请求/响应/状态/方向/异常过程准确；硬切无旧字幕重影 | 各阶段时间戳、异常分支核对与观看记录 |
| `subtitle` | 10% | SRT 与分镜全文一致，无遗漏/重叠，断行均衡顺畅，与真实口播对齐 | SRT 校验结果、逐句口播校对、字幕关键帧 |
| `video_encoding` | 10% | 分辨率/帧率/时长达标，H.264/YUV420P，全片完整解码，黑屏 `< 0.20s` | FFprobe 输出、FFmpeg 解码与 blackdetect 日志 |
| `audio` | 10% | 合法真实口播，无杂音/削波，响度一致，词句同步，音色符合模式要求 | 实际音轨文件、听审记录、语音对齐误差证据 |

## 2. 人工发布评审模板（`review.txt` 结构）

```text
reviewer: <审阅人姓名>
review_date: <YYYY-MM-DD>
release_target: <full_audio_release | silent_srt_draft>
video_file: <文件名.mp4>
video_sha256: <实际计算值>
srt_file: <文件名.srt>
srt_sha256: <实际计算值>
official_references: <官方标准及版本>
audio_alignment_evidence: <真实口播来源与误差记录，无音频填 NONE>

scores:
  technical_accuracy: <0-100> | evidence: <具体核验记录>
  cover_brand: <0-100> | evidence: <目检记录>
  body_visual: <0-100> | evidence: <关键帧与播放记录>
  animation: <0-100> | evidence: <阶段时间点核对>
  subtitle: <0-100> | evidence: <SRT与口播对照>
  video_encoding: <0-100> | evidence: <FFprobe/FFmpeg日志>
  audio: <0-100> | evidence: <听审与对齐记录>

gates:
  G01..G11: <逐项填写 PASS / FAIL / NOT_RUN / NOT_APPLICABLE 及证据>

decision: <APPROVE | DRAFT_ONLY | REJECT>
```
