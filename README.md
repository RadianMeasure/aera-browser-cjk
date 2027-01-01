# AERA Browser 中文显示修复

AERA Browser 插件（`AERA-Plugins/browser`）在 1.5.6 及更早版本里，中文、日文等 CJK 文字全部渲染成方块（tofu）。

这个仓库记录了完整的排查、修复与重新打包方法，并附带三个可复用的脚本。

## 为什么是方块

AERA Browser 的所有代码都在 `runtime.xz` 里，浏览器运行在隔离 jail 中，jail 的根目录就是这个包解压后的目录。

**jail 看不到 Android 的 `/system/fonts`**，所以 payload 里不带字体，就一定渲染成方块。官方 1.5.6 只打包了 DejaVu 拉丁字体，没有任何 CJK 字形。

修法要两件事同时做到：

1. `usr/share/fonts/cjk/*.ttc` — 字体本体
2. `etc/fonts/fonts.conf` — 把 `sans-serif` / `system-ui` / `serif` / `monospace` 映射到 `Noto Sans CJK SC`，并对 `lang=zh` 追加 CJK 字面

`libfontconfig` 默认就去 `/etc/fonts` 找配置，jail 根即 payload，所以不依赖 worker 去设 `FONTCONFIG_PATH` 也能生效。

## 用法

把本仓库当作 DSH 技能放到 `~/.dsh/skills/aera-browser-cjk/`，或者直接按 `SKILL.md` 里的流程手动操作。

```sh
# 解包（自动处理符号链接换算）
python3 scripts/unpack_runtime.py runtime.xz staged

# 注入字体与 fontconfig 映射
bash source/stage-cjk-fonts.sh staged /path/to/NotoSansCJK-Regular.ttc

# 打包前兜底检查
python3 scripts/fix_symlinks.py staged

# 重新打包（约 5 分钟）
python3 source/pack.py staged out

# 更新清单、签名、组装 .aerap
python3 scripts/build_release.py out 1.5.7
```

## 容器格式

`runtime.xz` 是 XZ 压缩流，解压后是 AERAWEB1 自定义容器：

```
'AERAWEB1' + <I 成员数>
每个成员：
  <H 名称长度> <H 权限> <Q 数据长度>
  名称（UTF-8）
  \0 填充到 4 字节对齐
  数据      （权限=0 表示符号链接，数据是目标路径）
```

**符号链接的目标路径相对于 payload 根目录**，不是相对于链接所在目录。解包成真实文件系统时必须换算，否则链接悬空，打包器会报 `FileNotFoundError`。这是实践中最容易踩的坑，`unpack_runtime.py` 已经处理。

## 签名

`plugin.json.sig` 是 Ed25519 签名（64 字节 / 128 个 hex 字符），签的对象是 `plugin.json` 整个文件。

改了 `plugin.json` 的任何字节，官方签名必然失效——因为 `payload_size`、`payload_sha256`、`expanded_size`、`member_count` 都会变。没有官方私钥时只能用临时密钥签，那只证明文件在打包后没被改动。

AERA Recovery 本来就是开源 rec，官方声明允许自由安装插件，签名的作用是防止大家下载到被篡改的冒充正版，而不是锁死第三方修改。

## 安装

插件安装在 `/sdcard/AERA/plugins/browser/`，三个文件：`plugin.json`、`plugin.json.sig`、`runtime.xz`。

替换前务必备份原版。

## 没修的项

worker 的 `default-charset=utf-8` 补丁需要重编 worker（要完整 WPE 2.52.6 构建树）。不修的话，**未声明 charset 的老网页**仍会按 Latin-1 解出乱码（不是方块）。现代网站都自带 charset 声明，通常不受影响。

Noto Sans CJK 不含藏文、阿拉伯文等非 CJK 字形，那些语言仍是方块，需要额外字体包。

## 许可

脚本为原创。AERA Browser 本体、WPE WebKit、Mesa 等第三方组件各自的许可证见上游仓库。
