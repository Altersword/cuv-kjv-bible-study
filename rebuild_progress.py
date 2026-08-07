# -*- coding: utf-8 -*-
"""Rebuild the progress summary from the chapter notes.

Usage:
    python rebuild_progress.py          # validate and preview the summary
    python rebuild_progress.py --write  # validate and update progress.md
"""
import argparse
import re
from pathlib import Path

from auto_batch import atomic_write

ROOT = Path(__file__).resolve().parent
BOOKS = [
    ('创世记', 50), ('出埃及记', 40), ('利未记', 27), ('民数记', 36), ('申命记', 34),
    ('约书亚记', 24), ('士师记', 21), ('路得记', 4), ('撒母耳记上', 31), ('撒母耳记下', 24),
    ('列王纪上', 22), ('列王纪下', 25), ('历代志上', 29), ('历代志下', 36), ('以斯拉记', 10),
    ('尼希米记', 13), ('以斯帖记', 10), ('约伯记', 42), ('诗篇', 150), ('箴言', 31),
    ('传道书', 12), ('雅歌', 8), ('以赛亚', 66), ('耶利米', 52), ('耶利米哀歌', 5),
    ('以西结', 48), ('但以理', 12), ('何西阿', 14), ('约珥', 3), ('阿摩司', 9),
    ('俄巴底亚', 1), ('约拿', 4), ('弥迦', 7), ('那鸿', 3), ('哈巴谷', 3),
    ('西番雅', 3), ('哈该', 2), ('撒迦利亚', 14), ('玛拉基', 4), ('马太福音', 28),
    ('马可福音', 16), ('路加福音', 24), ('约翰福音', 21), ('使徒行传', 28), ('罗马书', 16),
    ('哥林多前书', 16), ('哥林多后书', 13), ('加拉太书', 6), ('以弗所书', 6), ('腓立比书', 4),
    ('歌罗西书', 4), ('帖撒罗尼迦前书', 5), ('帖撒罗尼迦后书', 3), ('提摩太前书', 6),
    ('提摩太后书', 4), ('提多书', 3), ('腓利门书', 1), ('希伯来书', 13), ('雅各书', 5),
    ('彼得前书', 5), ('彼得后书', 3), ('约翰壹书', 5), ('约翰贰书', 1), ('约翰叁书', 1),
    ('犹大书', 1), ('启示录', 22),
]
ALIASES = {'俄巴底亚': ('俄巴底亚书',)}


def covered_chapters():
    covered = {book: set() for book, _ in BOOKS}
    for path in (ROOT / 'notes').glob('*.md'):
        stem = path.stem
        for book, total in BOOKS:
            for alias in (book, *ALIASES.get(book, ())):
                if stem == alias:
                    covered[book].add(1)
                    break
                match = re.fullmatch(re.escape(alias) + r'-(\d+)(?:-(\d+))?', stem)
                if not match:
                    continue
                start = int(match.group(1))
                end = int(match.group(2) or start)
                if end >= start:
                    covered[book].update(range(start, end + 1))
                break
            else:
                continue
            break
    return covered


def build_summary():
    covered = covered_chapters()
    missing = {
        book: sorted(set(range(1, total + 1)) - covered[book])
        for book, total in BOOKS
        if set(range(1, total + 1)) - covered[book]
    }
    extra = {
        book: sorted(covered[book] - set(range(1, total + 1)))
        for book, total in BOOKS
        if covered[book] - set(range(1, total + 1))
    }
    if missing or extra:
        raise ValueError(f'章节覆盖不完整: missing={missing}, extra={extra}')

    total_chapters = sum(total for _, total in BOOKS)
    segments = ' + '.join(f'{book} 1–{total} 完卷' for book, total in BOOKS)
    return f'- 已完成:{total_chapters} / {total_chapters} 章({segments})'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true', help='write the validated summary to progress.md')
    args = parser.parse_args()

    summary = build_summary()
    progress_path = ROOT / 'progress.md'
    text = progress_path.read_text(encoding='utf-8')
    updated, count = re.subn(r'(?m)^- 已完成:\d+ / \d+ 章.*$', summary, text, count=1)
    if count != 1:
        raise ValueError('progress.md 中未找到总体进度行')
    if args.write:
        atomic_write(str(progress_path), updated)
        print(f'REBUILT: {summary[:45]}...')
    else:
        print(summary)
        print('DRY_RUN: 使用 --write 写入 progress.md')


if __name__ == '__main__':
    main()
