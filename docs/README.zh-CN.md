# Synology Manager

**让 Linux Mint MATE 更方便地使用 NAS 共享文件夹的桌面应用程序。**

[English](../README.md) · [Русский](README.ru.md) · [Deutsch](README.de.md) · [Français](README.fr.md) · [Español](README.es.md) · [Português](README.pt.md) · 简体中文

**版本：1.0.0-rc2，供测试使用的预发布版本。** 许可证：**GPL-3.0-only**。
本项目由社区独立开发，与 Synology Inc. 无隶属关系，也未获得该公司的认可。

![](/docs/img/zh.png)

## 这个程序解决什么问题？

文件管理器可以通过 `smb://` 地址打开网络文件夹，但部分视频编辑器、媒体库和其他桌面软件
更适合使用普通文件系统路径。Synology Manager 通过 Linux 内核的 CIFS 文件系统挂载 SMB
共享文件夹，使应用程序可以使用 `/mnt/nas/ARCHIVE` 这样的路径访问它。

本程序面向按需开启 NAS 的家庭或办公电脑。NAS 关闭是正常状态，管理器会等待其 SMB 服务
上线，然后按设置自动连接。登录桌面时不要求所有 NAS 都在线。程序不会修改 `/etc/fstab`，
也不会代替用户关闭 NAS 电源。

## 主要功能及工作原理

- 搜索局域网中的 SMB 服务器，或按主机名、IP 地址添加 NAS。
- 获取共享文件夹列表、测试访问权限，并将密码保存到 GNOME Keyring。
- 自动连接已配置的共享，显示状态、总容量、已用空间、可用空间和使用率。
- 在线 NAS 排在上方，各组内按名称排序；顺序变化时保留所选设备。
- 为已挂载且在线的共享管理 Caja 书签，同时保留其他用户书签。
- 正常卸载共享，并暂时阻止其自动重新连接。
- 在系统托盘运行、随桌面登录启动，以及在默认浏览器中打开 DSM。
- 提供俄语、英语、德语、法语、西班牙语、葡萄牙语和简体中文界面。

图形界面使用普通用户权限运行。独立的 root 所有辅助程序通过 Polkit 获得授权，验证请求后，
仅在 `/mnt/nas` 下执行挂载或卸载。密码不会出现在命令行参数中，也不会保存在设备 JSON
配置中。挂载使用 `nosuid,nodev,noexec` 选项。

断开连接时，程序先保存自动挂载限制，然后执行正常卸载。正在使用的共享**不会被强制卸载**。
重启应用程序后，该限制仍然有效。检测到 NAS 离线后重新上线，或手动连接成功时，限制才会解除。
网络中断也可能被识别为离线／上线循环，因此本程序不是电源管理工具。

## 系统要求与安装

目标平台为 **Linux Mint 22.1 MATE，基于 Ubuntu 24.04**。需要 Python 3、GTK 3、PyGObject、
Caja、Polkit、CIFS/Samba、Avahi、Ayatana AppIndicator，以及 GNOME Keyring 等可用的
Secret Service。请使用 apt 安装 DEB，让系统处理包中声明的依赖。其他桌面和发行版尚未验证。
不支持 SMB1。建议安装 `fonts-noto-cjk`，以确保中文字符正常显示。

从本仓库的 **Releases** 页面下载 `synology-manager_1.0.0~rc2_all.deb`。
在下载目录中，以平时登录桌面的普通用户打开终端并执行：

```bash
sudo apt install ./synology-manager_1.0.0~rc2_all.deb
sudo usermod -aG synology-manager "$USER"
```

**注销桌面会话，然后重新登录。** 仅打开一个新终端不足以更新整个桌面会话的用户组。
随后从应用程序菜单打开 Synology Manager，或运行 `synology-manager`。

请仅将可信的本地用户加入 `synology-manager` 组，因为该组允许请求 NAS 挂载和卸载操作。
**切勿使用 sudo 启动图形界面。**

如果从旧的手动安装迁移，请先退出旧程序，再以普通用户运行 `synology-manager-setup`。
它会备份已有的个人启动项，将其指向软件包版本，并保留原先的自动启动设置。
它不会删除旧的源代码目录。

## 首次使用与日常操作

1. 点击“添加”，搜索 NAS 或输入其地址，再填写 SMB 账户信息。
2. 获取并选择共享文件夹，测试连接后添加。若需自动连接，请把密码保存到密钥环。
   全新安装的设备列表为空。
3. 双击已连接的设备可在 Caja 中打开共享。右键菜单提供连接设置、自动挂载与密码、
   移除设备条目、复制本地路径以及“打开 DSM”。
4. 关闭 NAS 前，请完成文件传输并关闭使用它的程序，点击“断开连接”，等待“可以关闭电源”。
   还应检查其他电脑是否正在使用该 NAS，然后自行关闭电源。管理器无法检查其他客户端打开的文件。

在线状态根据 SMB 服务是否可访问判断。NAS 在线但未挂载时，仍位于上方的在线组。
容量以 GiB、TiB 等二进制单位显示。DSM 链接为 `http://<NAS主机>:5000/`，浏览器负责处理重定向。
暂不支持设置自定义 DSM 端口，也不会将 SMB 密码传给浏览器。

点击窗口关闭按钮只会隐藏窗口；托盘菜单中的“退出”才会结束程序。也可在托盘菜单中启用登录启动。
语言选项始终显示为 **🌐 Language**，不会随界面语言改变，各语言名称使用自己的文字显示。
选择后退出并重新启动程序即可生效。首次启动会尝试采用受支持的系统语言，否则使用英语。
历史日志和外部程序诊断不会自动重新翻译。

## 更新、卸载与个人数据

更新前退出管理器，然后使用 apt 安装新版 DEB。设置和密码会保留。
卸载前，如有需要请正常断开共享，禁用自动启动，并退出应用程序：

```bash
sudo apt remove synology-manager
```

设置保存在 `~/.config/synology-manager/`，日志保存在 `~/.local/state/synology-manager/`，
密码由 GNOME Keyring 保存。卸载（包括 purge）不会删除这些个人数据或 NAS 文件，也不会强制卸载共享。
用户组成员关系会保留；管理员可单独撤销：

```bash
sudo gpasswd -d "$USER" synology-manager
```

## 已知限制与反馈

这是候选版本，仍需要真实 MATE 界面、软件包安装与卸载、网络中断和长时间运行测试。
内核中的 CIFS 操作可能在超时后仍然阻塞，退出界面并不等于取消系统挂载操作。
书签版本检查和备份可以减少与 Caja 的冲突，但无法提供跨程序的统一事务。
间歇出现的 `Gdk-CRITICAL` 警告仍在调查中。挂载限制文件损坏时，程序会停止启动监控，
而不是静默取消限制。

提交问题时请提供应用版本、系统和复现步骤。在公开日志前删除密码、用户名、私人网络地址和个人路径。
更多英文技术文档：[安全说明](SECURITY.md)、[从源代码构建](BUILDING.md)、
[发行说明](RELEASE_NOTES.md)、[测试状态](TEST_STATUS.md)。
完整许可证见 [LICENSE](../LICENSE)。

## 维护与联系

GitHub: [kacmem](https://github.com/kacmem) · [dremov.p.v@gmail.com](mailto:dremov.p.v@gmail.com)
