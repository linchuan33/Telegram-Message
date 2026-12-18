# Telegram 个人号定时组图轮播助手

本地单账号桌面 MVP。使用 PySide6、Telethon MTProto 和 SQLite，无服务器。

## 启动

macOS：双击 `启动.command`（首次需已安装 Python 3.9+，并联网下载依赖）。
Windows 10/11 x64：安装 Python 3.10+ 后双击 `启动.bat`。开发源码首次启动需要安装依赖；Windows 打包后可解压直接运行。

Windows 安装版已通过 GitHub Actions Windows 构建及安装/启动/卸载验证。下载入口：
https://github.com/linchuan33/Telegram-Message/actions/runs/50254780633/artifacts/17208482119
解压下载文件，双击 `TelegramRotator-Setup-1.0.0-win64.exe` 安装。最终用户无需 Python 或其他依赖。

## 使用

1. 账号与代理：从 https://my.telegram.org 获取 API ID / API Hash，填写手机号、直连或代理参数，发送验证码并登录；有二步验证时填写密码后再次登录。重新打开软件时点击“恢复会话”。
2. 素材组与词库：创建名称，拖入或批量选择 0–10 张静态图片，拖动改变顺序；填写模板和每行一条的词库。完整文案轮播时模板填 `{词}`。保存时复制图片至 data/media，避免原文件移动导致失败。
3. 目标群组：同步当前账号已加入的群，勾选发送目标；可添加已加入群的公开用户名或链接，不支持自动加群。
4. 频控：默认保守档；保存频控设置，按需限制每日总量和运行时段。开始结束相同表示全天，支持跨午夜。
5. 主控台启动；暂停不撤回在途消息，急停尝试取消在途请求，服务器已接受的内容无法撤回。软件重启默认暂停，手动恢复后沿用冷却时间。

## 本地数据

`data/config.db` 保存配置、进度和最多 5000 条结构日志；`data/media/` 保存素材；`data/sessions/` 保存独立账号凭证；`data/logs/` 为最多约 12 MB 的滚动日志。换号保留队列、素材和冷却，但新账号必须已加入目标群。旧会话仍保留在本地，不会退出远端账号。

请勿分享 data/sessions 或把 data 上传到代码仓库。二步验证密码和验证码不落盘。API Hash 存在本地数据库，数据目录需要由本机用户妥善保护。

## 调度行为

单队列串行发送；单图调用 send_file，2–10 图用 Telethon 相册发送。文案按 Telegram UTF-16 长度校验。实时读取 Slow Mode 并增加 5 秒缓冲；随机抖动仍受至少 10 分钟下限约束。发送前持久化冷却，网络超时或进程异常导致送达状态不明时不会立即重发。该策略可能漏掉一次发送，避免自动重复发送。网络恢复不补历史任务。

FloodWait 全局等待 N + 10–30 秒，一小时内三次暂停；禁言群自动标记受限；认证失效暂停。群列表可重新同步状态。图片部分丢失时发送剩余图片，整组丢失暂停。

防休眠支持 Windows 和 macOS；不能阻止手动睡眠、合盖、断电。长期运行请自行检查电源设置。频控不能保证账号不被限制。

## 测试

```
.venv/bin/python -m pip install pytest pytest-asyncio
.venv/bin/python -m pytest -q
```

测试用模拟传输，不连接 Telegram、不发送真实消息。覆盖串行、词库、冷却持久化、慢速、限流、认证异常、受限群、断网、每日上限、时段、缺图、急停和虚拟 24 小时调度。Windows 自动化验证已通过；真实账号收发和实际 24 小时运行需另行验收。

## Windows 双击安装版

已添加 PyInstaller 发布配置、Inno Setup 中文安装向导、图标、桌面快捷方式、卸载入口和 GitHub Actions Windows 构建。安装后用户不需要 Python。详细构建与交付状态见 [WINDOWS_RELEASE.md](WINDOWS_RELEASE.md)。Windows 安装版数据位于 `%LOCALAPPDATA%\TelegramRotator\data`，独立于安装文件，升级和卸载保留数据。
