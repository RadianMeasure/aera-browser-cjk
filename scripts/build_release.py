#!/usr/bin/env python3
"""用 pack.py 的产物更新 plugin.json 并组装 .aerap。

用法: python3 build_release.py OUTPUT_DIR VERSION [PRIVATE_KEY.pem]

OUTPUT_DIR 是 pack.py 的输出目录（含 runtime.xz 和 aera_browser_payload.hpp）。
需要同目录下有一个基础 plugin.json（通常是仓库根的那份）作为模板。

.aerap 是 ZIP，条目顺序 plugin.json / plugin.json.sig / runtime.xz。
不给私钥时会生成一把临时密钥放在 OUTPUT_DIR/dev-key.pem。
"""
import hashlib
import json
import os
import re
import subprocess
import sys
import zipfile


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def main():
    if len(sys.argv) not in (3, 4):
        print(__doc__)
        return 2
    out = os.path.abspath(sys.argv[1])
    version = sys.argv[2]
    key = sys.argv[3] if len(sys.argv) == 4 else None

    hpp = open(os.path.join(out, 'aera_browser_payload.hpp')).read()
    grab = lambda p: re.search(p, hpp).group(1)
    size = int(grab(r'kCompressedBytes = (\d+)'))
    expanded = int(grab(r'kExpandedBytes = (\d+)'))
    comp_hash = grab(r'kCompressedHash\[\] = "(\w+)"')
    exp_hash = grab(r'kExpandedHash\[\] = "(\w+)"')
    members = int(grab(r'kMemberCount = (\d+)'))

    runtime = os.path.join(out, 'runtime.xz')
    if sha256(runtime) != comp_hash or os.path.getsize(runtime) != size:
        raise SystemExit('runtime.xz 与头文件不一致，pack.py 失败了吗？')

    template = os.path.join(out, 'plugin.json')
    if not os.path.exists(template):
        raise SystemExit('缺少模板 plugin.json，先放一份基础清单到 %s' % out)
    meta = json.load(open(template))
    meta.update(version=version, payload_size=size, payload_sha256=comp_hash,
                expanded_size=expanded, expanded_sha256=exp_hash,
                member_count=members)
    meta['payload_url'] = re.sub(r'/download/v[^/]+/',
                                 '/download/v%s/' % version,
                                 meta.get('payload_url', ''))
    # AERA's host policy silently drops manifests that break these limits (the
    # plugin manager then shows "no plugins installed"), so fail loudly here.
    # Lengths are UTF-8 bytes, not characters.
    def check(where, text, limit):
        if len(text.encode('utf-8')) > limit:
            raise SystemExit(
                '%s is %d UTF-8 bytes; AERA allows at most %d'
                % (where, len(text.encode('utf-8')), limit))

    check('description', meta.get('description', ''), 320)
    check('name', meta.get('name', ''), 80)
    check('version', version, 32)
    for locale, entry in meta.get('localizations', {}).items():
        check('localizations.%s.description' % locale,
              entry.get('description', ''), 320)
        check('localizations.%s.name' % locale, entry.get('name', ''), 80)
    with open(template, 'w') as f:
        f.write(json.dumps(meta, indent=2, ensure_ascii=False) + '\n')

    if key is None:
        key = os.path.join(out, 'dev-key.pem')
        subprocess.run(['openssl', 'genpkey', '-algorithm', 'Ed25519',
                        '-out', key], check=True)
        print('警告: 用临时密钥签名，签名不代表官方发布')
    sig = os.path.join(out, 'sig.bin')
    subprocess.run(['openssl', 'pkeyutl', '-sign', '-rawin', '-inkey', key,
                    '-in', template, '-out', sig], check=True)
    with open(os.path.join(out, 'plugin.json.sig'), 'w') as f:
        f.write(open(sig, 'rb').read().hex() + '\n')
    os.remove(sig)

    aerap = os.path.join(out, 'AERA-Browser-%s.aerap' % version)
    with zipfile.ZipFile(aerap, 'w', zipfile.ZIP_DEFLATED) as z:
        z.write(template, 'plugin.json')
        z.write(os.path.join(out, 'plugin.json.sig'), 'plugin.json.sig')
        z.write(runtime, 'runtime.xz', compress_type=zipfile.ZIP_STORED)
    print('生成 %s (%d 字节)' % (aerap, os.path.getsize(aerap)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
