# AERA Browser 多语种支持

AERA Browser 插件（[AERA-Plugins/browser](https://github.com/AERA-Plugins/browser)）
1.5.6 及更早只带 DejaVu 拉丁字体，而浏览器 jail 看不到 Android 的 `/system/fonts`，
所以中文、日文、阿拉伯文、印地文等全是方块。本仓库向官方 `runtime.xz` 注入 Noto
多语种字体和 fontconfig 映射后重打包，其余 runtime 成员不动，当前产物为 1.5.8。

本仓库同时是一个 DSH 技能：`SKILL.md` 带 frontmatter，放进
`~/.dsh/skills/aera-browser-cjk/` 即可使用。构建好的插件在
[Releases](https://github.com/RadianMeasure/aera-browser-cjk/releases)。

## 覆盖

| 文字 | 字体 |
| --- | --- |
| 中日韩 | Noto Sans CJK TTC（SC/TC/HK/JP/KR，含等宽 face） |
| 拉丁/希腊/西里尔 | Noto Sans Regular/Italic/Bold/BoldItalic |
| 阿拉伯、希伯来、叙利亚、蒙古、藏、埃塞俄比亚、格鲁吉亚、亚美尼亚、Thaana | 对应的 Noto Sans（藏文用 Noto Serif Tibetan） |
| 印度 | Devanagari、Bengali、Gurmukhi、Gujarati、Oriya、Tamil、Telugu、Kannada、Malayalam、Sinhala |
| 东南亚 | Thai、Lao、Khmer、Myanmar |
| 其他 | Cherokee、Canadian Aboriginal、NKo、Adlam、Vai、Balinese、Javanese、Cham、Tai Tham、Yi |
| 符号与 emoji | Symbols、Symbols2、Math、Music、Noto Color Emoji |

共 72 个字体文件，另保留原 payload 的 8 个 DejaVu。

## 构建

```sh
git clone --depth 1 https://github.com/AERA-Plugins/browser.git   # 提供 source/pack.py
python3 scripts/unpack_runtime.py runtime.xz staged
python3 scripts/stage_multilang.py staged        # --cjk-only / --no-emoji / --no-bold 可裁剪
python3 scripts/fix_symlinks.py staged
python3 browser/source/pack.py staged out        # 约 5 分钟
cp browser/plugin.json out/plugin.json
python3 scripts/build_release.py out 1.5.8       # 更新清单、签名、组装 .aerap
```

依赖 `fonts-noto-core`、`fonts-noto-cjk`、`fonts-noto-color-emoji`；字体路径可用
`--fonts` / `--cjk` / `--emoji` 覆盖。发布时把 VERSION 写成 `1.5.8-all` 或
`1.5.8-lite`，`build_release.py` 会生成 `AERA-Browser-<VERSION>.aerap`，清单版本号
也随之带后缀，方便区分完整版和精简版。

## 体积

| 项 | 1.5.8 | 原版 |
| --- | --- | --- |
| runtime.xz | 65,664,076 B (62.6 MiB) | 40,963,812 B |
| 解压后 | 253,822,825 B (242.1 MiB) | 210,809,085 B |
| 成员数 | 521 | 445 |

精简版（`--cjk-only`，只加一个 CJK TTC）：52,182,280 B (49.8 MiB)，解压
230,312,965 B (219.6 MiB)，448 成员。

`pack.py` 上限是解压后 256 MiB，只剩约 14 MB 余量，加字体前先算。

## 实现

- 字体在 `usr/share/fonts/aera/{latin,cjk,scripts,symbols,emoji}/`。
- `etc/fonts/conf.d/64-aera-multilang.conf`：用 `alias` 把各文字字体追加进
  `sans-serif`/`system-ui`/`serif`/`monospace`/`emoji`，再按 `lang` 用
  `<match>` + `prepend binding="strong"` 指定地区字形。
- 按语言指定不能省：Noto Sans CJK 每个 face 都声称支持 zh/ja/ko，只靠 lang
  过滤会选错地区字形；阿拉伯不显式指定会先命中 DejaVu。
- `libfontconfig` 默认读 `/etc/fonts`，jail 根即 payload，不需要设 `FONTCONFIG_PATH`。

不用起浏览器就能验证：把 `<dir>` 指向 staged 的 `usr/share/fonts` 写个 wrapper
配置，`FONTCONFIG_FILE=... fc-match 'sans-serif:lang=zh-cn'` 应返回
`Noto Sans CJK SC`，`lang=ja` → JP，`lang=ar` → Noto Sans Arabic。

## 容器格式（AERAWEB1）

`runtime.xz` 解压后是 `'AERAWEB1'` + 成员数，每个成员为
`<H 名长><H 权限><Q 数据长> + 名称（4 字节对齐）+ 数据`。权限 0 表示符号链接，
**链接目标相对于 payload 根目录**（不是链接所在目录），`unpack_runtime.py` 已换算。

## 签名与主机策略

改了 `plugin.json` 就必须重签。官方私钥拿不到，自签只能得到 `Unofficial`：插件
管理器显示琥珀色 Unofficial，但**不影响启动**；用文件管理器装 `.aerap` 会出现两次
警告，确认即可；手动覆盖三个文件则不弹窗。

AERA 的 `ParsePlugin` 会静默丢弃不合规的 manifest（现象是“未安装任何插件”）：

| 字段 | 上限 |
| --- | --- |
| `description` / 各语言 `localizations.*.description` | 320 UTF-8 字节 |
| `name` / `version` | 80 / 32 字节 |
| `payload_size` | 512 MiB |
| `member_count` | 4096 |
| `min_host_api` | 1–2 |
| `permissions` | 16 项，每项 ≤40 字节 |

中文描述超过约 106 个字就会触发 320 字节限制（1.5.8 最初就是因此无法识别）。
`build_release.py` 已按这些规则校验。

## 安装

把 `plugin.json`、`plugin.json.sig`、`runtime.xz` 复制到
`/sdcard/AERA/plugins/browser/`，替换前务必备份；也可以让 AERA 文件管理器直接装
`.aerap`。升级官方插件会覆盖该目录。

## 已知限制

- 地址栏/键盘是 AERA 宿主的 ASCII 键盘，payload 改不了：能显示外文，不能用输入法打字。
- worker 没设 `default-charset=utf-8`，无 charset 声明的老网页仍按 Latin-1 乱码。
- 只带 CJK 常规体，粗体由 WebKit 合成；未打包 Noto Serif CJK（省约 26 MB）。
- 代码块里的 CJK 会被语言规则换成正文字体，不等宽；Latin 仍是 DejaVu Sans Mono。

## 许可与非官方声明

脚本 MIT（见 `LICENSE`）；第三方组件许可见 `LICENSES/`：AERA 代码 Apache-2.0、
WPE WebKit LGPL-2.1、Noto 字体 OFL-1.1、Mesa、DejaVu，以及源码/补丁指引。
payload 相对官方只增加了字体和 fontconfig，没有修改 WebKit、Mesa 或 worker 二进制。

这是第三方非官方构建，与 AERA Recovery Project 无隶属关系；AERA 会标记 Unofficial。
