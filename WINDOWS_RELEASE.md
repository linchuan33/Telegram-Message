# Windows 安装版发布

目标用户最终只接收 `TelegramRotator-Setup-1.0.0-win64.exe`。双击安装后，从桌面或开始菜单运行，无需 Python、命令行或下载依赖。支持 Windows 10/11 x64。安装器为当前用户安装，无需管理员权限；ARM Windows 不在首版原生验收范围内。

## 当前状态

1.0.0 Windows 安装包已生成并验证。GitHub Windows runner 上 29 项测试通过，冻结程序启动、安装后六页面启动、SQLite 和中文数据路径、卸载检查通过。

下载入口：https://github.com/linchuan33/Telegram-Message/actions/runs/50254780633/artifacts/17208482119

下载 ZIP 解压后，将 `TelegramRotator-Setup-1.0.0-win64.exe` 发给最终用户即可。GitHub Artifact 到期时间为 2027-03-18，请下载保存。

SHA256：`5b84b6eccfa98bb93bd4f42ec858104009f638036dbc0a8955e1379297299aa6`。

验证对应提交：`73feae1b078bcd222432f1956b1ecbed1cb067e1`。安装及启动为 CI 自动化测试，尚未进行实体 Windows 10/11 设备人工操作验收。

## 构建方式 A Windows 构建电脑

仅构建电脑需要安装 Python 3.12 x64（python.org）和 Inno Setup 6.5 或更新的 6.x（https://jrsoftware.org/isdl.php）。这些工具不需要安装在最终用户的电脑上。

双击 `打包Windows.bat`，等待安装依赖、测试、生成 exe、编译安装器、静默安装/运行/卸载检查。成功时终端显示 READY，安装包位于 `release/`。

构建验证需要干净的 Windows 用户环境。如已经安装过本产品，脚本会拒绝安装器测试，防止覆盖已有安装注册信息。不要把脚本的“生成 exe 成功”当成“完整安装测试成功”。

## 构建方式 B GitHub Actions

将本项目源码放入你自己的 GitHub 仓库（建议私有仓库），不要上传 data、.venv、.build-venv 或其他账号凭证。在 Actions 页面选择 Windows installer → Run workflow。

Windows runner 自动安装构建依赖，运行测试，打包后分别验证 exe 以及完整安装/运行/卸载。全部通过后，从本次运行 Artifacts 下载 TelegramRotator-Windows-Installer，解压拿到 Setup.exe。工作流不自动发布到公开 Release。

## 安装和数据

程序默认安装到 `%LOCALAPPDATA%\Programs\TelegramRotator`，用户数据保存在 `%LOCALAPPDATA%\TelegramRotator\data`。安装程序只分发应用文件，不包含开发者的账号或素材。升级使用固定 AppId 覆盖安装；软件重启仍默认暂停。

卸载保留账号、素材和任务数据，以便重新安装继续使用。需要彻底删除时，先在 Telegram 中撤销设备会话，再自行删除数据目录。旧源码版的 data 目录不会自动迁移；需要迁移时，关闭软件并备份后，将原 data 内容复制到上述用户数据目录。

首次运行仍需要用户自己的 Telegram API 信息、手机号和验证码；安装包不会内置已登录账号。

## 发布前验证

构建脚本设置任何失败即停止。覆盖单元测试、冻结程序六页面启动、SQLite 创建、中文数据路径、安装后程序启动和卸载。安装测试只使用临时数据，不登录 Telegram、不发送消息。实际账号收发与 24 小时真实挂机测试仍需用户测试环境。

安装包尚未配置商业代码签名证书，Windows 可能显示未知发布者或 SmartScreen 提示。代码签名可在准备证书后加到发布步骤；这不影响离线安装包内置 Python 和依赖。

中文安装器语言文件来自 Inno Setup 官方源码仓库：
https://github.com/jrsoftware/issrc/blob/main/Files/Languages/ChineseSimplified.isl
原文件内保留了译者署名。应用图标由项目脚本绘制。
