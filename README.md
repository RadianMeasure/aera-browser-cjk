# AERA Browser 多语种支持

AERA Browser 插件（[AERA-Plugins/browser](https://github.com/AERA-Plugins/browser)）
在 1.5.6 及更早版本里只打包了 DejaVu 拉丁字体。浏览器跑在隔离 jail 中，jail 的根
目录就是 payload 解压后的目录，**看不到 Android 的 `/system/fonts`**。因此中文、
日文、韩文、阿拉伯文、印地文、泰文等文字全部渲染成方块（tofu）。

本仓库把 Noto 多语种字体和 fontconfig 语言映射注入官方 `runtime.xz`，重新打包成
可安装的插件，其余 runtime 成员保持不变。仓库最初只修中文（CJK），现已扩展为
多语种；1.5.8 是当前的完整构建。

本仓库同时是一个 DSH 技能：`SKILL.md` 带技能 frontmatter，放进
`~/.dsh/skills/aera-browser-cjk/` 后，DSH 就能按里面的流程自动处理同类问题。

## 目录结构

```
SKILL.md                   DSH 技能定义 + 给 agent 的精简操作流程
README.md                  原理、覆盖范围、构建/签名/安装说明
scripts/unpack_runtime.py  解包 AERAWEB1 容器到真实目录（自动换算符号链接）
scripts/stage_multilang.py 注入字体 + 生成 fontconfig 多语种配置
scripts/fix_symlinks.py    打包前的符号链接兜底检查
scripts/build_release.py   更新 plugin.json、签名、组装 .aerap（含主机策略校验）
```

## 覆盖范围

| 文字系统 | 字体 | 覆盖语言（示例） |
| --- | --- | --- |
| 中日韩 | Noto Sans CJK（一个 TTC，含 SC/TC/JP/KR/HK 及等宽 face） | zh-CN、zh-TW、zh-HK、ja、ko |
| 拉丁、希腊、西里尔 | Noto Sans Regular/Italic/Bold/BoldItalic | en 等 |
| 阿拉伯 | Noto Sans Arabic | ar、fa、ur、ps、ku、sd、ug、ckb |
| 希伯来 | Noto Sans Hebrew | he、yi |
| 天城文 | Noto Sans Devanagari | hi、mr、ne、bh、mai、doi |
| 印度其他文字 | Noto Sans Bengali / Gurmukhi / Gujarati / Oriya / Tamil / Telugu / Kannada / Malayalam | bn、as、pa、gu、or、ta、te、kn、ml |
| 僧伽罗、泰、老挝、高棉、缅甸 | Noto Sans Sinhala / Thai / Lao / Khmer / Myanmar | si、th、lo、km、my |
| 埃塞俄比亚、格鲁吉亚、亚美尼亚、叙利亚、蒙古、藏 | Noto Sans Ethiopic / Georgian / Armenian / Syriac / Mongolian，Noto Serif Tibetan | am、ti、ka、hy、syr、mn、bo、dz |
| 其他 | Noto Sans Thaana / Cherokee / Canadian Aboriginal / NKo / Adlam / Vai / Balinese / Javanese / Cham / Tai Tham / Yi | dv、chr、iu、nqo、ff、vai、ban、jv、cjm |
| 符号与数学 | Noto Sans Symbols、Symbols2、Math、Music | 箭头、数学符号、音乐符号 |
| Emoji | Noto Color Emoji（CBDT） | U+1F600 等 |

共 72 个字体文件（另保留原 payload 的 8 个 DejaVu 文件作为后备）。

## 构建

`pack.py` 在 AERA 官方仓库的 `source/` 里，先克隆下来：

```sh
git clone --depth 1 https://github.com/AERA-Plugins/browser.git
python3 scripts/unpack_runtime.py runtime.xz staged
python3 scripts/stage_multilang.py staged          # 注入字体 + 生成 fontconfig 配置
python3 scripts/fix_symlinks.py staged             # 打包前兜底检查
python3 browser/source/pack.py staged out          # 约 5 分钟
cp browser/plugin.json out/plugin.json             # 模板清单（或已安装的原版清单）
python3 scripts/build_release.py out 1.5.8         # 更新清单、签名、组装 .aerap
```

依赖：`fonts-noto-core`、`fonts-noto-cjk`、`fonts-noto-color-emoji`
（Ubuntu 24.04 直接 `apt install`），以及 `fontconfig` 的 `fc-match`/`fc-list`
（可选，用来验证）。默认从 `/usr/share/fonts/truetype/noto` 和
`/usr/share/fonts/opentype/noto` 取字体，可用 `--fonts` / `--cjk` / `--emoji`
覆盖；`--no-emoji` 去掉 10.8 MB 的彩色 emoji；`--no-bold` 只保留常规体。

## 体积

当前完整构建（1.5.8）：

| 项 | 数值 |
| --- | --- |
| runtime.xz | 65,664,076 字节（62.6 MiB） |
| 解压后 | 253,822,825 字节（242.1 MiB） |
| 成员数 | 521（原版 445） |
| 字体占用 | 约 46 MB 解压后 |

`pack.py` 硬性限制解压后 ≤ 256 MiB，剩余余量只有约 14 MB，再加字体前先算好。
官方原版是 40,963,812 字节 / 210,809,085 字节 / 445 成员。

## 实现要点

字体放在 `usr/share/fonts/aera/{latin,cjk,scripts,symbols,emoji}/`。
fontconfig 配置是 `etc/fonts/conf.d/64-aera-multilang.conf`：

1. 用 `<alias binding="same">` 把各文字系统的字体追加进
   `sans-serif`、`system-ui`、`serif`、`monospace`、`emoji` 的候选列表。
2. 按 `lang` 用 `<match target="pattern">` + `mode="prepend" binding="strong"`
   把对应字体提到最前（中日韩分别指向 JP/KR/SC/TC/HK）。

第 2 步不能省：**Noto Sans CJK 的每个 face 都声称支持 zh/ja/ko**，fontconfig
仅按 lang 过滤无法区分地区字形。只写 alias 的话，`lang=ja` 会拿到列表里第一个
支持 ja 的 face（默认 SC 或 JP），日文汉字就会出现简体字形。同理，阿拉伯文若不
显式 prepend，会先命中 DejaVu Sans（它也带一点阿拉伯字形），显示效果差。

`libfontconfig` 默认就读 `/etc/fonts`，jail 根即 payload，所以不依赖 worker 设置
`FONTCONFIG_PATH`。

### 验证

不用起浏览器也能验证映射。造一个只指向 staged 目录的 wrapper 配置：

```xml
<fontconfig>
  <dir>/path/to/staged/usr/share/fonts</dir>
  <include ignore_missing="yes">/path/to/staged/etc/fonts/conf.d</include>
</fontconfig>
```

然后 `FONTCONFIG_FILE=wrapper.conf fc-match 'sans-serif:lang=zh-cn'` 应该返回
`Noto Sans CJK SC`；`lang=ja` → `Noto Sans CJK JP`；`lang=ar` → `Noto Sans Arabic`；
`emoji` → `Noto Color Emoji`。逐字符回退可以用 fontconfig 的
`FcFontMatch`（pattern 里带 `charset`）来查，例如 U+4E2D、U+0627、U+1F600。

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

**符号链接的目标路径相对于 payload 根目录**，不是相对于链接所在目录。
解包成真实文件系统时必须换算，否则链接悬空、打包器会报 `FileNotFoundError`。
`unpack_runtime.py` 已经处理。

## 签名

`plugin.json.sig` 是 Ed25519 签名（64 字节 / 128 个 hex 字符），签的对象是
`plugin.json` 整个文件。

改了 `plugin.json` 的任何字节，官方签名必然失效——`payload_size`、
`payload_sha256`、`expanded_size`、`member_count` 都会变。没有官方私钥时只能用
临时密钥签，那只证明文件在打包后没被改动。

AERA 的插件信任模型只有两档：官方签名成功 = `Official`，否则 = `Unofficial`。
`Unofficial` 不会阻止插件启动：插件管理器会显示琥珀色的 "Unofficial" 和
"Installed from a local package"，首页图标照常可用；通过文件管理器打开 `.aerap`
时会出现两次 `Unofficial app warning` 确认，确认后即可安装。

## AERA 主机策略（manifest 校验）

AERA 对 `plugin.json` 有硬性限制，违反时**不会报错，只是插件列表里什么都不显示**
（截图上就是"未安装任何插件"）。打包脚本 `build_release.py` 已按这些规则校验：

| 字段 | 限制 |
| --- | --- |
| `description`（含 `localizations` 里每种语言） | ≤ 320 个 UTF-8 字节 |
| `name` | ≤ 80 字节 |
| `version` | ≤ 32 字节 |
| `payload_size` | ≤ 512 MiB |
| `member_count` | ≤ 4096 |
| `min_host_api` | 1–2 |
| `permissions` | 每项 ≤ 40 字节、小写/数字/连字符，≤ 16 项 |

最容易被忽略的是 **320 字节描述限制**：中文描述每个字占 3 字节，超过约 106 个
汉字就会被整个 manifest 淘汰。1.5.8 最初就是因此"无法识别"。

## 安装

插件安装在 `/sdcard/AERA/plugins/browser/`，三个文件：`plugin.json`、
`plugin.json.sig`、`runtime.xz`。替换前务必备份原版。

直接覆盖三个文件不会弹出签名警告（下次启动插件管理器才显示 Unofficial）。
也可以把 `AERA-Browser-1.5.8.aerap` 交给 AERA 文件管理器安装：会先出现
`Unofficial app warning`，再出现 `Install unofficial app?`，两次都确认即可。

## 已知限制

- **输入**：地址栏和键盘是 AERA 宿主的原生 LVGL ASCII 键盘，不在 payload 里，
  改不了。网页能显示多语种文字，但没法用输入法打字（只能输入 ASCII）。
- **charset**：worker 没设 `default-charset=utf-8`，未声明 charset 的老网页仍按
  Latin-1 解码出乱码（不是方块）。要修得重编 worker（完整 WPE 构建树）。
- **字重**：只带 CJK 常规体，粗体由 WebKit 合成；没打包 Noto Serif CJK
  （省约 26 MB），CJK 的 serif 映射到黑体。
- **等宽**：代码块里的 CJK 会被按语言 prepend 的正文字体覆盖，不等宽（只有
  Latin 保持 DejaVu Sans Mono）。这是 fontconfig 规则无法区分 generic family
  与已展开候选列表导致的取舍。
- **emoji**：彩色 emoji 依赖 Cairo/FreeType 的 CBDT 渲染，理论支持，未在真机
  逐字验证；缺字形时仍有少量方块。
- Noto Sans CJK 不含藏文、阿拉伯文等非 CJK 字形，这些由本仓库的独立字体覆盖；
  更冷门的文字（如未打包的彝文补充、西夏文等）仍可能缺字。

## 许可

脚本为原创，MIT 许可（见 `LICENSE`）。字体为 Noto（SIL OFL 1.1），许可文本已随 payload
放在 `usr/share/licenses/noto-fonts/`。AERA Browser 本体、WPE WebKit、Mesa 等
第三方组件各自的许可证见上游仓库。
