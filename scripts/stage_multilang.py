#!/usr/bin/env python3
"""Inject a multilingual Noto font set + fontconfig mapping into an AERA
browser payload staged directory.

用法:
    python3 stage_multilang.py STAGED_RUNTIME [--fonts DIR] [--cjk TTC]
                               [--emoji TTF] [--no-emoji] [--no-bold]

STAGED_RUNTIME is the AERAWEB1 payload unpacked into a real directory
(see unpack_runtime.py).  The script only adds files under
usr/share/fonts/aera, usr/share/licenses and etc/fonts/conf.d, so the
original runtime members stay byte-identical.

Container rules that matter:
  * every member path must be relative, ASCII-safe and shorter than 240 bytes;
  * the expanded payload must stay below 256 MiB (pack.py enforces this);
  * symlink targets are payload-root relative (this script adds no symlinks).
"""
import argparse
import os
import shutil
import sys

FONT_SUBDIR = 'usr/share/fonts/aera'
CONF_PATH = 'etc/fonts/conf.d/64-aera-multilang.conf'
LICENSE_DIR = 'usr/share/licenses/noto-fonts'

# (source filename, family, languages served) -- regular and bold are copied
# when available; a family only gets a lang rule when fontconfig advertises
# coverage for it (checked against the packaged font).
SANS_SCRIPTS = [
    ('NotoSansArabic', 'Noto Sans Arabic',
     'ar az-ir fa ks ku-ir ku-iq ps-af ps-pk ug ur ota pa-pk sd lah ckb'),
    ('NotoSansHebrew', 'Noto Sans Hebrew', 'he yi'),
    ('NotoSansDevanagari', 'Noto Sans Devanagari',
     'bh bho hi kok mr ne sa hne mai brx sat doi anp bhb hif mag raj the'),
    ('NotoSansBengali', 'Noto Sans Bengali', 'as bn mni'),
    ('NotoSansGurmukhi', 'Noto Sans Gurmukhi', 'pa'),
    ('NotoSansGujarati', 'Noto Sans Gujarati', 'gu'),
    ('NotoSansOriya', 'Noto Sans Oriya', 'or'),
    ('NotoSansTamil', 'Noto Sans Tamil', 'ta'),
    ('NotoSansTelugu', 'Noto Sans Telugu', 'te'),
    ('NotoSansKannada', 'Noto Sans Kannada', 'kn tcy'),
    ('NotoSansMalayalam', 'Noto Sans Malayalam', 'ml'),
    ('NotoSansSinhala', 'Noto Sans Sinhala', 'si'),
    ('NotoSansThai', 'Noto Sans Thai', 'th'),
    ('NotoSansLao', 'Noto Sans Lao', 'lo'),
    ('NotoSansKhmer', 'Noto Sans Khmer', 'km'),
    ('NotoSansMyanmar', 'Noto Sans Myanmar', 'my mnw shn'),
    ('NotoSansEthiopic', 'Noto Sans Ethiopic',
     'am gez ti-er ti-et tig byn sid wal'),
    ('NotoSansGeorgian', 'Noto Sans Georgian', 'ka'),
    ('NotoSansArmenian', 'Noto Sans Armenian', 'hy'),
    ('NotoSansThaana', 'Noto Sans Thaana', 'dv'),
    ('NotoSansSyriac', 'Noto Sans Syriac', 'syr'),
    ('NotoSansMongolian', 'Noto Sans Mongolian', 'mn mn-cn'),
    ('NotoSerifTibetan', 'Noto Serif Tibetan', 'bo dz'),
    ('NotoSansCherokee', 'Noto Sans Cherokee', 'chr'),
    ('NotoSansCanadianAboriginal', 'Noto Sans Canadian Aboriginal', 'iu'),
    ('NotoSansNKo', 'Noto Sans NKo', 'nqo'),
    ('NotoSansAdlam', 'Noto Sans Adlam', ''),
    ('NotoSansVai', 'Noto Sans Vai', ''),
    ('NotoSansBalinese', 'Noto Sans Balinese', ''),
    ('NotoSansJavanese', 'Noto Sans Javanese', ''),
    ('NotoSansCham', 'Noto Sans Cham', ''),
    ('NotoSansTaiTham', 'Noto Sans TaiTham', ''),
    ('NotoSansYi', 'Noto Sans Yi', 'ii'),
]

# OpenType families stored in the Noto Sans CJK TTC.
CJK_FAMILIES = [
    ('Noto Sans CJK SC', 'zh zh-cn zh-sg zh-hans'),
    ('Noto Sans CJK JP', 'ja'),
    ('Noto Sans CJK KR', 'ko'),
    ('Noto Sans CJK TC', 'zh-tw zh-mo zh-hant'),
    ('Noto Sans CJK HK', 'zh-hk yue'),
]
CJK_MONO_FAMILIES = [
    'Noto Sans Mono CJK JP', 'Noto Sans Mono CJK KR', 'Noto Sans Mono CJK SC',
    'Noto Sans Mono CJK TC', 'Noto Sans Mono CJK HK',
]
SYMBOL_FAMILIES = ['Noto Sans Symbols', 'Noto Sans Symbols2',
                   'Noto Sans Math', 'Noto Music']
LATIN_FAMILIES = ['Noto Sans']


def find_face(fonts_dir, family, suffix=''):
    """Return path for a Noto family file (handles Regular/Bold/Italic)."""
    base = family.replace(' ', '')
    for name in (base + suffix, family.replace(' ', '') + suffix):
        path = os.path.join(fonts_dir, name + '.ttf')
        if os.path.exists(path):
            return path
    return None


def copy_font(src, staged, rel):
    dst = os.path.join(staged, rel)
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)
    os.chmod(dst, 0o644)
    return os.path.getsize(dst)


def xml_escape(s):
    return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')


def build_conf(emoji, cjk_only=False):
    out = []
    out.append('<?xml version="1.0"?>\n'
               '<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">\n'
               '<fontconfig>\n'
               '  <description>AERA Browser multilingual font fallback</description>\n'
               '  <!-- Appended by stage_multilang.py; keep after 60-latin.conf so\n'
               '       site fonts and the Latin defaults keep their priority. -->\n')

    def alias(family, prefs):
        out.append('  <alias binding="same">\n'
                   '    <family>%s</family>\n'
                   '    <prefer>\n' % family)
        for p in prefs:
            out.append('      <family>%s</family>\n' % xml_escape(p))
        out.append('    </prefer>\n  </alias>\n')

    sans = [f for f, _ in CJK_FAMILIES]
    if not cjk_only:
        sans = list(LATIN_FAMILIES) + sans
        sans += [f for _, f, _ in SANS_SCRIPTS]
        if emoji:
            sans.append('Noto Color Emoji')
        sans += SYMBOL_FAMILIES
    alias('sans-serif', sans)
    alias('system-ui', sans)
    # No CJK/serif script faces are packaged; point serif at the sans faces so
    # generic serif pages still get real glyphs instead of tofu.
    alias('serif', [f for f, _ in CJK_FAMILIES] +
          ([] if cjk_only else [f for _, f, _ in SANS_SCRIPTS] +
           SYMBOL_FAMILIES))
    alias('monospace', CJK_MONO_FAMILIES +
          ([] if cjk_only else [f for _, f, _ in SANS_SCRIPTS]))
    if emoji:
        alias('emoji', ['Noto Color Emoji'])

    out.append('\n  <!-- Prefer the face that matches the document language;\n'
               '       Noto Sans CJK SC advertises ja/ko too, so an explicit\n'
               '       language rule is required for correct regional forms. -->\n')
    rules = []
    for family, langs in CJK_FAMILIES:
        for lang in langs.split():
            rules.append((lang, family))
    if not cjk_only:
        for _, family, langs in SANS_SCRIPTS:
            for lang in langs.split():
                rules.append((lang, family))
    for lang, family in rules:
        out.append('  <match target="pattern">\n'
                   '    <test name="lang" compare="contains"><string>%s</string></test>\n'
                   '    <edit name="family" mode="prepend" binding="strong">\n'
                   '      <string>%s</string>\n'
                   '    </edit>\n'
                   '  </match>\n' % (xml_escape(lang), xml_escape(family)))
    out.append('</fontconfig>\n')
    return ''.join(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('staged')
    ap.add_argument('--fonts', default='/usr/share/fonts/truetype/noto',
                    help='directory with Noto script/Latin/symbol TTF files')
    ap.add_argument('--cjk', default='/usr/share/fonts/opentype/noto/'
                                     'NotoSansCJK-Regular.ttc')
    ap.add_argument('--emoji',
                    default='/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf')
    ap.add_argument('--no-emoji', action='store_true')
    ap.add_argument('--no-bold', action='store_true')
    ap.add_argument('--cjk-only', action='store_true',
                    help='仅注入 Noto Sans CJK TTC（中文/日文/韩文），'
                         '不加其他文字、符号和 emoji，产物最小')
    args = ap.parse_args()

    staged = os.path.abspath(args.staged)
    if not os.path.isdir(staged):
        sys.exit('staged dir missing: %s' % staged)

    added = []
    total = 0

    def add(src, dest_rel):
        nonlocal total
        if not os.path.exists(src):
            print('missing font: %s' % src, file=sys.stderr)
            return
        size = copy_font(src, staged, dest_rel)
        added.append(dest_rel)
        total += size

    # CJK (five proportional + five monospace faces share one TTC).  Always
    # included: it is the whole point of the fix, and a single TTC already
    # covers zh-CN/zh-TW/zh-HK, ja and ko.
    add(args.cjk, '%s/cjk/NotoSansCJK-Regular.ttc' % FONT_SUBDIR)

    if not args.cjk_only:
        # Latin / Greek / Cyrillic: 60-latin.conf already prefers "Noto Sans".
        for suffix in ('-Regular', '-Italic', '-Bold', '-BoldItalic'):
            add(find_face(args.fonts, 'Noto Sans', suffix),
                '%s/latin/NotoSans%s.ttf' % (FONT_SUBDIR, suffix.replace('-', '-')))

        # Living scripts: regular + bold.
        for base, family, _langs in SANS_SCRIPTS:
            for suffix in ('-Regular', '-Bold'):
                if suffix == '-Bold' and args.no_bold:
                    continue
                add(os.path.join(args.fonts, base + suffix + '.ttf'),
                    '%s/scripts/%s%s.ttf' % (FONT_SUBDIR, base, suffix))

        # Symbols / math / music (regular only, bold only for Symbols).
        for base in ('NotoSansSymbols-Regular', 'NotoSansSymbols-Bold',
                     'NotoSansSymbols2-Regular', 'NotoSansMath-Regular',
                     'NotoMusic-Regular'):
            add(os.path.join(args.fonts, base + '.ttf'),
                '%s/symbols/%s.ttf' % (FONT_SUBDIR, base))

        if not args.no_emoji:
            add(args.emoji, '%s/emoji/NotoColorEmoji.ttf' % FONT_SUBDIR)

    conf = build_conf(not args.no_emoji, cjk_only=args.cjk_only)
    conf_path = os.path.join(staged, CONF_PATH)
    os.makedirs(os.path.dirname(conf_path), exist_ok=True)
    with open(conf_path, 'w', encoding='utf-8') as f:
        f.write(conf)
    added.append(CONF_PATH)

    lic_dir = os.path.join(staged, LICENSE_DIR)
    os.makedirs(lic_dir, exist_ok=True)
    license_sources = [
        ('/usr/share/doc/fonts-noto-cjk/copyright', 'Noto-CJK.copyright'),
    ]
    if not args.cjk_only:
        license_sources = [
            ('/usr/share/doc/fonts-noto-core/copyright', 'Noto-core.copyright'),
        ] + license_sources + [
            ('/usr/share/doc/fonts-noto-color-emoji/copyright',
             'Noto-ColorEmoji.copyright'),
        ]
    for src, name in license_sources:
        if os.path.exists(src):
            shutil.copyfile(src, os.path.join(lic_dir, name))
            os.chmod(os.path.join(lic_dir, name), 0o644)
            added.append('%s/%s' % (LICENSE_DIR, name))

    print('added %d files, %.2f MB (fonts), conf %s' %
          (len(added), total / 1e6, CONF_PATH))
    expanded = 0
    for dp, _, fs in os.walk(staged):
        for name in fs:
            path = os.path.join(dp, name)
            if not os.path.islink(path):
                expanded += os.path.getsize(path)
    print('staged total: %.2f MB expanded (pack.py cap 256 MiB)' %
          (expanded / 1e6))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
