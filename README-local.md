# 本地双版本固件构建

此目录使用本机 WSL `ImmortalWrtBuild` 中的源码及工具链缓存，构建两个 x86-64 UEFI SquashFS 镜像：有 Docker、无 Docker。没有 GitHub Actions 工作流。

已有的 DaeStudio 本地软件包目录会先完整移到 `/home/owbuild/immortalwrt-full/dual-backups-20261207/`，再创建新版目录；重复运行保留先前备份。

双击 `Start-LocalBuild.cmd` 启动。脚本会检查构建输入的 SHA-256，按需从 Ubuntu 官方软件源补充本地测试工具，再以 `owbuild` 用户编译。不会刷写任何实体路由器或 PVE 虚拟机。

本地编译日志：`E:\ImmortalWrt-Build\dual-20261207\build.log`。

退出状态：同目录的 `build.exit`；只有两版镜像全部通过测试后，才导出到同目录的 `firmware` 文件夹。

## 固定输入

| 组件 | 版本或提交 |
| --- | --- |
| ImmortalWrt | 25.12.2 / `7e9c221aed5a738a24d2665dc80184a84c9ec595` |
| HONK OpenWrt 包 | 2026.12.04.3，加本地管理保护补丁 |
| HONK 核心 | v0.1.0-beta.7 / `f7415d0ac505e330cf22bda562719d396e6b9a26` |
| Doona | 0.1.0-rc.8，采用 HONK 包固定并验证的配套构建 |
| Lucky | 3.5.0 |
| Tailscale | 1.106.4，保留社区 LuCI 界面及中文 |
| DaeStudio | 2.0.9，配套 dae 2.1.3，面板端口 2024 |
| 旧 daede | 按原固件保留，原端口 2023 |
| QEMU Guest Agent | 10.1.2 |
| Bandix | 核心 0.12.12，LuCI 0.12.12-r5，含中文 |
| Turbo ACC | `ae412f5dffb2199bdd6c0a02a7bcba31ae0e544e`，fw4 原生软件卸载和 BBR |

这些版本已于 2026-12-07 核对官方发布记录。Lucky、Tailscale、Doona 已经是当前对应的最新发布版本；不虚构版本升级。

## 补丁行为

- HONK 启动前，以及 netifd 地址变化时，根据本机 IPv4/IPv6 地址生成置顶 `direct(must)` 管理规则；移植保留旧配置时也执行。
- 管理直连规则排除 DNS 53 端口，保留透明 DNS；dnsmasq 的 TCP/UDP 53 出站单独强制直连，防止回环。
- 配置更新前校验，首次更改保留备份；无变化不触发重载，不输出订阅或密钥。
- 网卡实测为四个 RTL8125 / r8125，`hw-tc-offload: off [fixed]`。防火墙和 Turbo ACC 页面都移除硬件卸载及硬件卸载协议选项，旧硬件卸载配置在首次启动时清理。
- Bandix 官方要求关闭加速功能后使用统计。软件流量卸载和 Turbo ACC 快速通道默认关闭；软件卸载选项保留。校验和、TSO/GSO/GRO 等网卡功能保留。
- 重复订阅节点沿用 HONK 自动去重。不会删除订阅，也不把线路离线告警伪装成已修复。远端 DNS 或节点连通性取决于运行配置及线路。

## 验证

运行真实 AWK 规则生成器测试：旧配置、顶层全局规则、嵌套 DNS 块、LAN IPv4/IPv6 变化、重复执行以及异常配置拒绝。

每版核对软件包清单、二进制文件、分区、硬件卸载菜单移除情况和 Docker 组件存在/缺失情况，再用本机 QEMU/OVMF 启动测试副本：Guest Agent、BTF、HONK、LuCI、DaeStudio、LAN DNS、管理地址变化与 Bandix 基本兼容。测试仅覆盖这些路径，不代替长期性能和线路测试。

所有输入版本、校验和、完整配置、测试结果和 SHA-256 清单随固件导出。
