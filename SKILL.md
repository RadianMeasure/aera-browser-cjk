---
name: aera-browser-cjk
description: 修复 AERA Browser 插件里中文/日文/韩文等文字显示方块的问题，并给 payload 注入 Noto 多语种字体（阿拉伯、希伯来、印度诸文字、泰、藏、emoji 等），重新打包成可安装的 .aerap 或直接替换 runtime.xz。用户说 AERA 浏览器「中文显示方块 / 乱码 / 显示不出来」「外文不显示」「browser 插件字体」「签名有问题 / 无法识别 / 插件管理器显示未安装任何插件」，或要给浏览器加字体、重打包 AERA 插件 payload 时用本技能。Add multilingual fonts to an AERA plugin runtime and repackage its AERAWEB1 payload.
whenToUse: AERA Browser 插件里的中文/CJK/阿拉伯/印度文字渲染成方块，插件管理器不识别自建插件（多为 manifest 超过 320 字节描述等主机策略），或需要改 AERA 插件 payload 里的文件并重新打包。
---

# AERA Browser 多语种（含 CJK）字体修复

## 原理

AERA Browser 的所有代码都在 `runtime.xz` 里，它运行在隔离 jail 中，jail 根目录就是这个包解压后的目录。**jail 看不到 Android 的 `/system/fonts`**，所以 payload 里没字体就一定是方块。

官方 1.5.6 只打包了 DejaVu 拉丁字体，没有任何 CJK/阿拉伯/印度字形 → 这些文字全部 tofu。

修法要两件事同时做到：

1. `usr/share/fonts/aera/...` — 字体本体（Noto Sans CJK TTC + 各文字系统的 Noto Sans，可选 Noto Color Emoji）
2. `etc/fonts/conf.d/64-aera-multilang.conf` — 把 `sans-serif`/`system-ui`/`serif`/`monospace`/`emoji` 映射到这些字体，并按 `lang` 用 strong prepend 指定地区字形

`libfontconfig` **默认就去 `/etc/fonts` 找配置**，jail 根即 payload，所以不依赖 worker 设置 `FONTCONFIG_PATH` 也能生效。

## 当前构建（1.5.8）

- runtime.xz 65,664,076 字节，解压 253,822,825 字节（上限 268,435,456），521 成员
- 72 个新字体文件 + 8 个原 DejaVu，字体解压后约 46 MB
- 覆盖：CJK（SC/TC/HK/JP/KR）、阿拉伯、希伯来、天城文/孟加拉/古木基/古吉拉特/奥里亚/泰米尔/泰卢固/卡纳达/马拉雅拉姆、僧伽罗、泰、老挝、高棉、缅甸、埃塞俄比亚、格鲁吉亚、亚美尼亚、叙利亚、蒙古、藏、切罗基、加拿大原住民、NKo、阿德拉姆、瓦伊、巴厘、爪哇、占、老傣、彝，外加符号/数学/音乐/彩色 emoji

**容量红线**：`pack.py` 拒绝解压后 > 256 MiB 的包，原版已占 201 MiB，当前版本只剩约 14 MB 余量。加字体前先算 `--no-emoji`（省 10.8 MB）或 `--no-bold`。

## 覆盖范围（字体清单）

| 文字 | 字体 |
| --- | --- |
| CJK | Noto Sans CJK Regular TTC（5 个比例 face + 5 个等宽 face） |
| 拉丁/希腊/西里尔 | Noto Sans Regular/Italic/Bold/BoldItalic |
| 阿拉伯/希伯来 | Noto Sans Arabic / Hebrew |
| 印度 | Noto Sans Devanagari/Bengali/Gurmukhi/Gujarati/Oriya/Tamil/Telugu/Kannada/Malayalam |
| 东南亚 | Noto Sans Sinhala/Thai/Lao/Khmer/Myanmar |
| 其他 | Ethiopic/Georgian/Armenian/Thaana/Syriac/Mongolian、Noto Serif Tibetan、Cherokee、Canadian Aboriginal、NKo、Adlam、Vai、Balinese、Javanese、Cham、Tai Tham、Yi |
| 符号 | Noto Sans Symbols(+Bold)、Symbols2、Math、Music |
| Emoji | Noto Color Emoji（CBDT） |

粗体：各文字系统带 Bold 的会一起打包（Syriac/Mongolian/NKo/Vai/Yi 没有 Bold），CJK 只有 Regular，粗体由 WebKit 合成。

## 操作流程

```sh
# 0. 需要：fonts-noto-core fonts-noto-cjk fonts-noto-color-emoji，以及官方
#    AERA-Plugins/browser 仓库的 source/pack.py（pack.py 不在本仓库）
# 1. 解开 runtime.xz（自动换算符号链接）
python3 scripts/unpack_runtime.py runtime.xz staged
# 2. 注入字体与 fontconfig 配置（--no-emoji / --no-bold 可选）
python3 scripts/stage_multilang.py staged   # --cjk-only / --no-emoji / --no-bold
# 3. 打包前兜底检查
python3 scripts/fix_symlinks.py staged
# 4. 重新打包（约 5 分钟，preset 9e + arm64 BCJ）
python3 browser/source/pack.py staged out
# 5. 更新清单、签名、组装 .aerap（out/plugin.json 必须先是模板清单）
cp browser/plugin.json out/plugin.json
python3 scripts/build_release.py out 1.5.8
```

## fontconfig 规则（关键）

`64-aera-multilang.conf` 做两件事：

1. `<alias binding="same">` 把各文字的字体追加到 generic family 候选列表；
2. 对每个语言 tag 用 `<match target="pattern">` + `<test name="lang" compare="contains">` + `<edit name="family" mode="prepend" binding="strong">`。

第 2 步不能省：**Noto Sans CJK 的每个 face 都声称支持 zh/ja/ko**，仅靠 lang 过滤分不出地区字形；不显式 prepend 时 `lang=ja` 会拿到列表里第一个支持 ja 的 face（默认 SC）。阿拉伯如果不 prepend，会先命中 DejaVu Sans（带少量阿拉伯字形），效果差。

## 验证（不用起浏览器）

造一个只指向 staged 的 wrapper 配置：

```xml
<fontconfig>
  <dir>/path/to/staged/usr/share/fonts</dir>
  <include ignore_missing="yes">/path/to/staged/etc/fonts/conf.d</include>
</fontconfig>
```

```sh
FONTCONFIG_FILE=wrapper.conf fc-match 'sans-serif:lang=zh-cn'   # Noto Sans CJK SC
FONTCONFIG_FILE=wrapper.conf fc-match 'sans-serif:lang=ja'      # Noto Sans CJK JP
FONTCONFIG_FILE=wrapper.conf fc-match 'sans-serif:lang=ar'      # Noto Sans Arabic
FONTCONFIG_FILE=wrapper.conf fc-match 'emoji'                   # Noto Color Emoji
```

逐字符回退用 fontconfig 的 `FcFontMatch`，pattern 里带 `charset`（Python ctypes 即可，不必写 C）。常见抽查：U+4E2D（CJK）、U+0627（阿拉伯）、U+1F600（emoji）。

装好后可用同样方式验证打包产物：解包新 `runtime.xz` 到临时目录，wrapper 配置指过去再跑一遍。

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

**符号链接的目标路径相对于 payload 根目录**，不是相对于链接所在目录。解包成真实文件系统时必须换算，否则链接悬空、打包器会报 `FileNotFoundError`。`unpack_runtime.py` 已处理。

## 签名

`plugin.json.sig` 是 Ed25519 签名，64 字节 / 128 hex 字符，签的对象是 `plugin.json` 整个文件。

**改了 plugin.json 的任何字节，官方签名必然失效**，因为 payload_size / payload_sha256 / expanded_size / member_count 全会变。没有官方私钥就用临时密钥签，只证明文件未被改动。

AERA 的信任模型只有 `Official`（官方验签通过）和 `Unofficial`（其它）两档。`Unofficial` 不阻止启动：插件管理器显示琥珀色 "Unofficial" 和 "Installed from a local package"，首页图标照常可用；用文件管理器打开 `.aerap` 会出现两次 `Unofficial app warning` 确认，确认后即可安装。手动覆盖三个文件则完全不弹窗。

## AERA 主机策略（manifest 校验）

`ParsePlugin` 有一组硬性限制，违反时**不报错，插件管理器直接显示"未安装任何插件"**——看起来像签名问题，实际是 manifest 被整份丢弃。限制（长度均按 UTF-8 字节）：`description` / 每种 `localizations.*.description` ≤ 320、`name` ≤ 80、`version` ≤ 32、`payload_size` ≤ 512 MiB、`member_count` ≤ 4096、`min_host_api` 1–2、`permissions` 每项 ≤ 40 且 ≤ 16 项。中文描述超过约 106 个汉字就会触发 320 字节限制。`build_release.py` 已内置这些校验。

## 安装位置

`/sdcard/AERA/plugins/browser/`，三个文件：`plugin.json`、`plugin.json.sig`、`runtime.xz`。替换前必须备份原版。也可以直接让 AERA 插件管理器装 `.aerap`。

## 没修的项

- **输入**：地址栏/键盘是 AERA 宿主的原生 LVGL ASCII 键盘，payload 改不了。能显示多语种文字，但不能用输入法打字。
- **charset**：worker 的 `default-charset=utf-8` 补丁需要重编 worker（完整 WPE 2.52.6 构建树）。不修的话，未声明 charset 的老网页仍会按 Latin-1 解出乱码（不是方块）。
- **字重/衬线**：CJK 只有常规体；没打包 Noto Serif CJK（省约 26 MB），serif 映射到黑体。
- **等宽**：代码块里的 CJK 被语言 prepend 的正文字体覆盖，不等宽；Latin 仍走 DejaVu Sans Mono。
- **emoji**：色彩渲染依赖 Cairo/FreeType 的 CBDT 支持，理论可用，未逐字真机验证。
