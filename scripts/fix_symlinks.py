#!/usr/bin/env python3
"""校验并修复 staged 目录里的符号链接（打包前必做）。

用法: python3 fix_symlinks.py STAGED_RUNTIME

pack.py 会对每个成员做 resolve(strict=True)，任何悬空链接都会让它崩在
FileNotFoundError。解包脚本算错相对路径、或手工搬过目录时，用这个兜底。
"""
import os
import sys


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    root = os.path.abspath(sys.argv[1])
    if not os.path.isdir(root):
        raise SystemExit('not a directory: %s' % root)
    bad = 0
    for dirpath, dirnames, filenames in os.walk(root):
        for name in filenames + dirnames:
            p = os.path.join(dirpath, name)
            if not os.path.islink(p):
                continue
            try:
                os.stat(p)
                continue
            except OSError:
                pass
            bad += 1
            print('悬空链接: %s -> %s' % (os.path.relpath(p, root), os.readlink(p)))
    if bad:
        print('\n共 %d 个悬空链接。确认它们的真实目标后用 ln -sfn 重建，'
              '目标必须落在 staged 根目录内。' % bad)
        return 1
    print('所有符号链接可解析')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
