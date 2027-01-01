---
name: aera-browser-cjk
description: 修复 AERA Browser 插件的中文（CJK）显示方块问题，并重新打包成可安装的 .aerap / 直接替换 runtime.xz。用户说 AERA 浏览器「中文显示方块 / 乱码 / 显示不出来」「extraction 后中文不显示」「browser 插件中文」，或要给浏览器加字体、重打包 AERA 插件 payload 时用本技能。Also add fonts to an AERA plugin runtime and repackage its AERAWEB1 payload.
whenToUse: AERA Browser 插件里的中文/CJK 渲染成方块，或需要改 AERA 插件 payload 里的文件再重新打包。
---

# AERA Browser 中文显示修复

## 原理

AERA Browser 的所有代码都在 `runtime.xz` 里，它运行在隔离 jail 中，jail 根目录就是这个包解压后的目录。**jail 看不到 Android 的 `/system/fonts`**，所以 payload 里没字体就一定是方块。

官方 1.5.6 只打包了 DejaVu 拉丁字体，没有任何 CJK 字形 → 中文全部 tofu。

修法是往 payload 里注入 CJK 字体并让 fontconfig 认出来。两件事缺一不可：

1. `usr/share/fonts/cjk/*.ttc` — 字体本体
2. `etc/fonts/fonts.conf` — 把 `sans-serif`/`system-ui`/`serif`/`monospace` 映射到 `Noto Sans CJK SC`，并对 `lang=zh` 追加 CJK 字面

`libfontconfig` **默认就去 `/etc/fonts` 找配置**，jail 根即 payload，所以不依赖 worker 设置 `FONTCONFIG_PATH` 也能生效。

## 容器格式（AERAWEB1）

`runtime.xz` 是 XZ 压缩流，解压后是自定义容器：

```
'AERAWEB1' + <I 成员数>
每个成员：
  <H 名称长度> <H 权限> <Q 数据长度>
  名称（UTF-8）
  \0 填充到 4 字节对齐
  数据      （权限=0 表示符号链接，数据是目标路径）
```

**符号链接的目标路径是相对于 payload 根目录的**，不是相对于链接所在目录。解包成真实文件系统时必须换算，否则链接悬空、打包器报 `FileNotFoundError`。

## 操作流程

```sh
# 1. 解开 runtime.xz 到 staged 目录（按上面的格式）
# 2. 注入字体与配置
bash source/stage-cjk-fonts.sh STAGED_RUNTIME /usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc
#    scripts/stage-cjk-fonts.sh 的 fonts.conf 有时没覆盖成功，确认一下：
grep -c 'Noto Sans CJK SC' STAGED_RUNTIME/etc/fonts/fonts.conf   # 应为 3
# 3. 修符号链接（见 scripts/fix_symlinks.py）——必须做，否则 pack.py 会挂
# 4. 重新打包
python3 source/pack.py STAGED_RUNTIME OUTPUT_DIR
# 5. 用新 size/hash 更新 plugin.json，签名，组装 .aerap
```

打包耗时约 5 分钟（preset 9e + arm64 BCJ），产物比原包大约 11 MB（字体 19.5 MB 压缩后约 11 MB）。

## 签名

`plugin.json.sig` 是 Ed25519 签名，64 字节 / 128 hex 字符，签的对象是 `plugin.json` 整个文件。

**改了 plugin.json 的任何字节，官方签名必然失效**，因为 payload_size / payload_sha256 / expanded_size / member_count 全会变。没有官方私钥就用临时密钥签，只证明文件未被改动。

**实测 AERA Recovery 不校验签名**：把三个文件（plugin.json / plugin.json.sig / runtime.xz）整套换掉，浏览器能正常启动。但这属于未验证的信任边界，升级时官方脚本会覆盖该目录。

## 安装位置

`/sdcard/AERA/plugins/browser/`，三个文件：`plugin.json`、`plugin.json.sig`、`runtime.xz`。

替换前必须备份原版。

## 没修的项

worker 的 `default-charset=utf-8` 补丁需要重编 worker（要完整 WPE 2.52.6 构建树）。不修的话，**未声明 charset 的老网页**仍会按 Latin-1 解出乱码（不是方块）。现代网站都自带 charset 声明，通常不受影响。

Noto Sans CJK 不含藏文/阿拉伯文等非 CJK 字形，那些语言仍是方块。要补需额外字体包。
