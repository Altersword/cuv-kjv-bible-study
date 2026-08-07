# -*- coding: utf-8 -*-
"""一行式状态读取:每回合只需跑一次,替代"全量 ls + 重读大文件"的过度准备。

用法(工作目录为本文件夹):
    python status.py
输出(单行):
    DONE=<已完成章数> CUR=<当前任务> THEMES_MAX=<themes 最大编号> NOTES=<notes 文件数> LAST_LOG=<run_log 最后一行>
"""
import os
import re
import glob
import sys

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

BASE = os.path.dirname(os.path.abspath(__file__))


def head(path, n=12):
    with open(path, encoding='utf-8') as f:
        return ''.join(f.readline() for _ in range(n))


def note_stats():
    """Return note-file count and chapter coverage, including ranged filenames."""
    files = glob.glob(os.path.join(BASE, 'notes', '*.md'))
    covered = set()
    for path in files:
        stem = os.path.splitext(os.path.basename(path))[0]
        match = re.fullmatch(r'(.+?)-(\d+)(?:-(\d+))?', stem)
        if match:
            book = match.group(1)
            start = int(match.group(2))
            end = int(match.group(3) or start)
            if end >= start:
                covered.update((book, chapter) for chapter in range(start, end + 1))
        else:
            # A bare filename is a legacy convention for a single-chapter book.
            covered.add((stem, 1))
    return len(files), len(covered)


def main():
    done = cur = '?'
    try:
        h = head(os.path.join(BASE, 'progress.md'))
        m1 = re.search(r'已完成:\s*(\d+)\s*/\s*\d+', h)
        m2 = re.search(r'当前任务:\s*([^\n]+)', h)
        done = m1.group(1) if m1 else '?'
        cur = m2.group(1).strip() if m2 else '?'
    except Exception as e:
        done = f'ERR:{e}'

    mx = 0
    try:
        with open(os.path.join(BASE, 'themes.md'), encoding='utf-8') as f:
            for line in f:
                mm = re.match(r'^## (\d+)\.', line)
                if mm:
                    v = int(mm.group(1))
                    if v > mx:
                        mx = v
    except Exception:
        mx = -1

    try:
        n, covered = note_stats()
    except Exception:
        n = covered = -1

    last = ''
    log = os.path.join(BASE, 'tmp', 'run_log.txt')
    try:
        if os.path.exists(log):
            with open(log, encoding='utf-8') as f:
                lines = f.read().splitlines()
            last = lines[-1] if lines else ''
    except Exception:
        last = 'ERR'

    print(
        f'DONE={done} CUR={cur} THEMES_MAX={mx} '
        f'NOTE_FILES={n} COVERED_CHAPTERS={covered} LAST_LOG={last}'
    )


if __name__ == '__main__':
    main()
