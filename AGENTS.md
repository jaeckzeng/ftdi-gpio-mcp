# 开发与发布

本机有文件加密工具，可能影响 .h 等文件。本地只修改源码、测试和提交。不要在本机生成或上传发布包，也不要将本地 runtime、dist 或编译产物提交到仓库。

1. 先把源码变更提交并推送到 GitHub。推送 main 后，Windows portable release 在 GitHub 托管的 Windows 环境中构建并验证开发包。可从该次运行的 Artifacts 下载 portable-<提交哈希>。
2. 需要公开发布时，从 main 手动运行该工作流。选择 preview 发布预览版，或选择 stable 并填写与 desktop.py 一致的新版本号及发布说明。正式发布前在源码提交中同步中英文文档的版本和下载链接。
3. 仅发布同一次 GitHub Actions 运行中通过测试的 ZIP 和 SHA256SUMS.txt。不要覆盖已有标签。发布后从 GitHub 下载，核对 SHA-256，完整解压后实际启动 EXE 验证。不要重新压缩下载的文件。
