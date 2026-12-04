# ImmortalWrt x86-64 Full

面向 x86-64 软路由和 UEFI 虚拟机的 ImmortalWrt 25.12.2 全量自编译固件。基于上游 25.12 分支和 Full Builder 配置，非官方固件。

> [!WARNING]
> 原始测试镜像保留了 root 空密码 SSH 和网页终端免密 root 登录。请仅在隔离网络中首次启动，勿将管理口、SSH 或网页终端暴露到公网或不受信任的网络。接入正式网络前，请设置强密码，关闭 SSH 空密码登录，并禁用或加固网页终端。

## 下载与规格

- [GitHub Releases](https://github.com/feihongg/immortalwrt-x86-64-full/releases)：UEFI 磁盘镜像、SHA-256 校验清单、预装软件清单和构建资料。
- 架构：x86-64 generic；SquashFS combined EFI；根分区：1024 MiB。
- 内核：Linux 6.12.118。内核模块必须匹配本构建的内核 ABI，不要混装其他固件的 kmod。

## 主要预装组件

- Tailscale 1.104.1、kmod-tun
- LuCI、OpenClash 0.48.002、Honk、DAED、Lucky
- Bash 5.3、Ruby 3.4.13、Ruby YAML

## 使用前

下载后用 sha256sum -c sha256sums.txt 校验；Windows 可用 PowerShell 的 Get-FileHash -Algorithm SHA256 对照。作为整盘镜像写入会覆盖目标磁盘，请先备份。PVE 可先用 UEFI（OVMF）测试虚拟机验证；本镜像不适用于 ARM。

## 上游与构建来源

- [ImmortalWrt 源码](https://github.com/immortalwrt/immortalwrt/tree/7e9c221aed5a738a24d2665dc80184a84c9ec595)
- [Full Builder 配置与脚本（nimo7735）](https://github.com/nimo7735/immortalwrt-full-builder/tree/bcc44e7fd05c61e1b6ad03610afd85e01d6ce4ed)
- Release 附件 build-provenance.tar.gz 记录构建配置、依赖提交及本地补丁。各组件沿用其上游许可证，见对应源码仓库。
