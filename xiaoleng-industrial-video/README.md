# 总控运行指南 · Skill V10.6.0

七个主线 Skill 共用 Engine V11.0.0 和四对象任务。请在代码仓库根目录执行，首次使用会按固定提交下载素材。

```sh
python -m runtime.cli validate job examples/modbus_fc03_draft.json
python -m runtime.cli draft examples/modbus_fc03_draft.json --out build/modbus-fc03
```

需要整集草稿时使用 `episode`，成片自动复核使用 `inspect`，签名证据验收使用 `review`。依赖、媒体命令和审核证据格式见[快速开始](../docs/quickstart.md)和[运行层指南](../runtime/README.md)。

历史引擎的源码、素材和回归记录可按原版本复跑。[版本矩阵与归档](../docs/version-matrix.md)
