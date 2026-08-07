# -*- coding: utf-8 -*-
"""提取《圣经》中英对照 PDF 指定章节原文(按书签定位)。

用法(在 PowerShell 中,工作目录为本文件夹):
    $env:PYTHONIOENCODING='utf-8'
    python extract_chapter.py 出埃及记 27
    python extract_chapter.py 以赛亚 61 -o tmp\以赛亚-61.txt   # 写文件不进对话(省 context)

参数:
    argv[1] = 书卷中文名,如:创世记 / 出埃及记 / 利未记 / 马太福音 ...
    argv[2] = 章号(整数)

输出:
    从该章起始页打印到下一章前一页,带 ===== PAGE N ===== 页标记。
    找不到章节时打印 NOT_FOUND 及书签前若干条,便于排查书卷名写法。
"""
import sys
import re
import os
from pathlib import Path
from pypdf import PdfReader

try:
    sys.stdout.reconfigure(encoding='utf-8')
except Exception:
    pass

ROOT = Path(__file__).resolve().parent


def resolve_pdf(args):
    """Resolve the source PDF without tying the script to one Windows path."""
    if '--pdf' in args:
        index = args.index('--pdf')
        if index + 1 >= len(args):
            raise ValueError('--pdf 缺少文件路径')
        path = Path(args[index + 1])
    elif os.environ.get('BIBLE_PDF'):
        path = Path(os.environ['BIBLE_PDF'])
    else:
        candidates = sorted(ROOT.glob('*.pdf'))
        if len(candidates) != 1:
            raise ValueError('请使用 --pdf 指定源文件，或在项目根目录保留唯一 PDF')
        path = candidates[0]
    if not path.is_file():
        raise ValueError(f'PDF 不存在: {path}')
    return path


def flat(outline):
    res = []
    for it in outline:
        if isinstance(it, list):
            res += flat(it)
        else:
            res.append(it)
    return res


def main():
    if len(sys.argv) < 3:
        print('用法: python extract_chapter.py <书卷名> <章号> [-o 输出文件] [--pdf 路径]')
        return 2
    book = sys.argv[1].strip()
    try:
        chapter = int(sys.argv[2])
    except ValueError:
        print('章号必须是整数')
        return 2
    if chapter < 1:
        print('章号必须大于 0')
        return 2
    out_file = None
    if '-o' in sys.argv:
        i = sys.argv.index('-o')
        if i + 1 >= len(sys.argv):
            print('-o 缺少输出文件路径')
            return 2
        out_file = sys.argv[i + 1]

    try:
        pdf_path = resolve_pdf(sys.argv[3:])
        reader = PdfReader(str(pdf_path))
    except (OSError, ValueError) as exc:
        print(f'PDF_FAIL: {exc}')
        return 1

    items = flat(reader.outline)
    pat = re.compile(re.escape(book) + r'.*?第\s*(\d+)\s*章')

    target_idx = None
    for i, it in enumerate(items):
        m = pat.search(it.title or '')
        if m and int(m.group(1)) == chapter:
            target_idx = i
            break

    if target_idx is None:
        print(f'NOT_FOUND: {book} 第{chapter}章(未匹配到书签)')
        print('--- 书签样本(前 40 条,检查书卷名写法)---')
        for it in items[:40]:
            print(repr(it.title))
        return 1

    start = reader.get_destination_page_number(items[target_idx])
    if start is None:
        print(f'PDF_FAIL: 无法定位 {book} 第{chapter}章的页码')
        return 1
    end = start + 1
    if target_idx + 1 < len(items):
        nxt = reader.get_destination_page_number(items[target_idx + 1])
        if nxt is not None and nxt > start:
            end = nxt

    lines = [f'### {book} 第{chapter}章 · PDF 页 {start}–{end - 1} ###']
    for p in range(start, end):
        try:
            txt = reader.pages[p].extract_text() or ''
        except Exception:
            txt = ''
        if not txt.strip():
            continue
        lines.append(f'===== PAGE {p} =====')
        lines.append(txt)

    text = '\n'.join(lines) + '\n'
    if out_file:
        output_path = Path(out_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        with output_path.open('w', encoding='utf-8', newline='\n') as f:
            f.write(text)
        print(f'已写入 {out_file} ({len(text)} 字符)')
    else:
        sys.stdout.write(text)
    return 0


if __name__ == '__main__':
    sys.exit(main())
