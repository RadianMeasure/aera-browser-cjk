#!/usr/bin/env python3
"""解包 AERAWEB1 容器到真实文件系统（pack.py 的逆操作）。

用法: python3 unpack_runtime.py runtime.xz OUTPUT_DIR

注意符号链接：容器里存的目标是「相对于 payload 根目录」的路径，
本脚本会换算成相对于链接所在目录的真实相对路径，否则打包器会挂。
"""
import lzma
import os
import struct
import sys


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    src, out = sys.argv[1], sys.argv[2]
    root = os.path.abspath(out)
    with open(src, 'rb') as f:
        raw = lzma.decompress(f.read())
    if raw[:8] != b'AERAWEB1':
        raise SystemExit('bad magic: %r' % raw[:8])
    (count,) = struct.unpack_from('<I', raw, 8)
    pos, links = 12, []
    for _ in range(count):
        nl, mode, dl = struct.unpack_from('<HHQ', raw, pos)
        pos += 12
        name = raw[pos:pos + nl].decode()
        pos += nl
        pos += -pos % 4
        data = raw[pos:pos + dl]
        pos += dl
        if len(data) != dl:
            raise SystemExit('truncated member: %s' % name)
        target = os.path.normpath(os.path.join(root, name))
        if not (target == root or target.startswith(root + os.sep)):
            raise SystemExit('unsafe path: %s' % name)
        os.makedirs(os.path.dirname(target), exist_ok=True)
        if mode == 0:
            links.append((target, data.decode()))
        else:
            with open(target, 'wb') as tf:
                tf.write(data)
            os.chmod(target, mode)
    for target, link_target in links:
        rel = os.path.relpath(os.path.join(root, link_target),
                              os.path.dirname(target))
        if os.path.lexists(target):
            os.remove(target)
        os.symlink(rel, target)
    if pos != len(raw):
        print('warning: %d trailing bytes' % (len(raw) - pos), file=sys.stderr)
    print('unpacked %d members, expanded %d bytes' % (count, len(raw)))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
