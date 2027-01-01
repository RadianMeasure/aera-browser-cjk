# 许可与来源

本目录覆盖 payload 内的第三方组件。字体许可文本也随 payload 放在
`usr/share/licenses/noto-fonts/`，Mesa 的许可在 `usr/share/licenses/mesa/`。

| 组件 | 许可 | 文本 |
| --- | --- | --- |
| AERA Browser / worker | Apache-2.0 | `Apache-2.0.txt` |
| WPE WebKit 2.52.6 | LGPL-2.1 | `LGPL-2.1.txt` |
| Mesa 26.2.2 | MIT 等，见组件内许可 | `Mesa-LICENSE.txt` |
| Noto 字体（含 CJK、Color Emoji） | SIL OFL 1.1 | `OFL-1.1.txt` |
| DejaVu 字体 | Bitstream Vera + public domain | `DejaVu-copyright.txt` |
| ICU、CA 证书等 | 各自上游许可 | `THIRD_PARTY.md` |

## 修改说明

相对官方 1.5.6 runtime，本构建只增加了字体文件、`64-aera-multilang.conf` 和
上述许可文本；**没有修改** WebKit、Mesa 或 worker 的二进制代码，也没有改动
AERA 的签名校验逻辑。

## 对应源码

- AERA 宿主与 worker 源码、WPE/Mesa 补丁、`pack.py`、构建说明：
  <https://github.com/AERA-Recovery/android_bootable_recovery>，分支 `aera-16.0`，
  目录 `aeraui/features/browser/`。
- WPE WebKit 2.52.6：官方发布包 + 上述仓库中的补丁。
- Mesa 26.2.2：官方发布包 + 上述仓库中的补丁。

如按 LGPL 需要某个组件的完整对应源码而这里没有覆盖到，请开 issue，我会补充
源码包或提供书面要约。

## 非官方构建

本构建由第三方基于官方 runtime 制作，与 AERA Recovery Project 无隶属关系，
也未获其背书；AERA 会把它标记为 Unofficial。请勿使用 AERA 名称或图标暗示
官方发布。
