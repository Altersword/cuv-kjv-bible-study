# -*- coding: utf-8 -*-
"""自动批处理辅助脚本(断点续跑 + 一次性落盘机械更新)。

用法:
  python auto_batch.py prepare <书卷> <章号>
      幂等检查 notes/{书卷}-{章号}.md 是否存在;不存在则提取原文到 tmp/ 并打印就绪,
      存在则打印 SKIP(该章已完成,仅需核对 progress)。

  python auto_batch.py commit <书卷> <章号> --next "下一任务行" --log "日志正文" \
        --vocab tmp/vocab_block.md --themes tmp/themes_block.md
      一次性完成:progress.md 三处更新 / vocab.md 插入 / themes.md 编号追加 / run_log 追加。
      --vocab / --themes 为必填(内容由 agent 先写好)。
"""
import sys
import os
import re
import glob
import datetime
import subprocess
import tempfile

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

ROOT = os.path.dirname(os.path.abspath(__file__))
os.chdir(ROOT)

DATE = datetime.date.today().isoformat()
TOTAL_CHAPTERS = 1189

# Filenames from earlier study sessions are kept as-is.  These aliases let
# the automation recognise them instead of generating duplicate notes.
BOOK_ALIASES = {
    '俄巴底亚': ('俄巴底亚书',),
}

# canonical order:书卷名 -> 总章数(从当前进度起,含远卷以兼容)
CANON = [
    ('以赛亚', 66), ('耶利米', 52), ('耶利米哀歌', 5), ('以西结', 48), ('但以理', 12),
    ('何西阿', 14), ('约珥', 3), ('阿摩司', 9), ('俄巴底亚', 1), ('约拿', 4),
    ('弥迦', 7), ('那鸿', 3), ('哈巴谷', 3), ('西番雅', 3), ('哈该', 2),
    ('撒迦利亚', 14), ('玛拉基', 4),
    ('马太福音', 28), ('马可福音', 16), ('路加福音', 24), ('约翰福音', 21), ('使徒行传', 28),
    ('罗马书', 16), ('哥林多前书', 16), ('哥林多后书', 13), ('加拉太书', 6), ('以弗所书', 6),
    ('腓立比书', 4), ('歌罗西书', 4), ('帖撒罗尼迦前书', 5), ('帖撒罗尼迦后书', 3),
    ('提摩太前书', 6), ('提摩太后书', 4), ('提多书', 3), ('腓利门书', 1),
    ('希伯来书', 13), ('雅各书', 5), ('彼得前书', 5), ('彼得后书', 3),
    ('约翰壹书', 5), ('约翰贰书', 1), ('约翰叁书', 1), ('犹大书', 1), ('启示录', 22),
]
TOTAL_BOOKS = dict(CANON)

# 书卷表行:书卷名 -> (行前缀, 样式)
# 'solo' = 独立行;'gospel' = 四福音合并行;'minor' = 十二小先知合并行
TABLE = {
    '以赛亚':     ('| 以赛亚 Isaiah |', 'solo'),
    '耶利米':     ('| 耶利米书 Jeremiah |', 'solo'),
    '耶利米哀歌': ('| 耶利米哀歌 |', 'solo'),
    '以西结':     ('| 以西结书 Ezekiel |', 'solo'),
    '但以理':     ('| 但以理书 Daniel |', 'solo'),
    '马太福音':   ('| 马太/马可/路加/约翰 |', 'gospel'),
    '马可福音':   ('| 马太/马可/路加/约翰 |', 'gospel'),
    '路加福音':   ('| 马太/马可/路加/约翰 |', 'gospel'),
    '约翰福音':   ('| 马太/马可/路加/约翰 |', 'gospel'),
    '使徒行传':   ('| 使徒行传 Acts |', 'solo'),
}
MINOR_ORDER = ['何西阿', '约珥', '阿摩司', '俄巴底亚', '约拿', '弥迦', '那鸿', '哈巴谷', '西番雅', '哈该', '撒迦利亚', '玛拉基']
MINOR_TOTAL = 67
GOSPEL_TOTAL = 28 + 16 + 24 + 21  # 89


def next_book(book):
    for i, (b, _) in enumerate(CANON):
        if b == book and i + 1 < len(CANON):
            return CANON[i + 1][0]
    return None


def note_chapters(book):
    """Return chapters covered by notes, including ranged filenames and aliases."""
    chapters = set()
    aliases = (book, *BOOK_ALIASES.get(book, ()))
    for f in glob.glob('notes/*.md'):
        stem = os.path.splitext(os.path.basename(f))[0]
        for alias in aliases:
            if stem == alias:
                chapters.add(1)
                break
            match = re.fullmatch(
                re.escape(alias) + r'-(\d+)(?:-(\d+))?', stem
            )
            if not match:
                continue
            start = int(match.group(1))
            end = int(match.group(2) or start)
            if end >= start:
                chapters.update(range(start, end + 1))
            break
    return chapters


def notes_done(book):
    """Return completed chapter count for a book, not merely note-file count."""
    total = TOTAL_BOOKS.get(book, 10 ** 9)
    return sum(1 for chapter in note_chapters(book) if 1 <= chapter <= total)


def progress_done_count(text):
    m = re.search(r'- 已完成:(\d+) / (\d+) 章', text)
    if not m:
        return None
    return int(m.group(1)), int(m.group(2))


def atomic_write(path, content):
    """Replace one UTF-8 text file without exposing a partially written file."""
    directory = os.path.dirname(os.path.abspath(path))
    fd, tmp_path = tempfile.mkstemp(prefix='.study-', suffix='.tmp', dir=directory)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8', newline='\n') as f:
            f.write(content)
        os.replace(tmp_path, path)
    except Exception:
        try:
            os.unlink(tmp_path)
        except FileNotFoundError:
            pass
        raise


def update_summary_line(line, book, chapter):
    """更新总体进度行末尾的 '… + 以赛亚 1–63)' 累计列表。"""
    total = TOTAL_BOOKS.get(book, chapter)
    matches = list(re.finditer(r'([\u4e00-\u9fff]+) 1–(\d+)', line))
    if not matches:
        return line
    last = matches[-1]
    cur_book = last.group(1)
    if cur_book != book:
        # 当前卷尚未出现在累计列表中(跨卷首章):把上一卷标完卷,再追加当前卷 1–1
        prev_item = f'{cur_book} 1–{TOTAL_BOOKS.get(cur_book, 0)}'
        if prev_item not in line[last.start():last.end()]:
            line = line[:last.start()] + f'{cur_book} 1–{TOTAL_BOOKS.get(cur_book, 0)} 完卷' + line[last.end():]
        line = line.rstrip(')') + f' + {book} 1–1)'
        return line
    if chapter >= total:
        nxt = next_book(book)
        suffix = f' + {nxt} 1–1' if nxt else ''
        line = line[:last.start()] + f'{book} 1–{total} 完卷' + suffix + line[last.end():]
    else:
        line = line[:last.start()] + f'{book} 1–{chapter}' + line[last.end():]
    return line


def table_new_row(book, chapter, text):
    """计算书卷表该卷状态列的新整行。"""
    if book in MINOR_ORDER:
        prefix, kind = TABLE.get(book, ('| 十二小先知 |', 'minor'))
        if kind == 'minor' or True:
            done = sum(notes_done(b) for b in MINOR_ORDER)
            status = f'✅ {MINOR_TOTAL}/{MINOR_TOTAL} 完卷 🎉' if done >= MINOR_TOTAL else f'🔄 1–{done} 已完成({done}/{MINOR_TOTAL})'
            return f'| 十二小先知 | {MINOR_TOTAL} | 混合 | {status} |'
    prefix, kind = TABLE.get(book, (None, None))
    if prefix is None:
        return None
    if kind == 'gospel':
        done = sum(notes_done(b) for b in ['马太福音', '马可福音', '路加福音', '约翰福音'])
        status = f'✅ {GOSPEL_TOTAL}/{GOSPEL_TOTAL} 完卷 🎉' if done >= GOSPEL_TOTAL else f'🔄 1–{done} 已完成({done}/{GOSPEL_TOTAL})'
        return f'| 马太/马可/路加/约翰 | 28+16+24+21 | 精读 | {status} |'
    total = TOTAL_BOOKS.get(book, chapter)
    style = '主题精选' if book == '以赛亚' else ('混合' if book == '以西结' else '精读')
    if chapter >= total:
        status = f'✅ 1–{total} 已完成({total}/{total}) 完卷 🎉'
    else:
        status = f'🔄 1–{chapter} 已完成({chapter}/{total})'
    return f'| {prefix.strip(" |")} | {total} | {style} | {status} |'


def do_prepare(book, chapter):
    if chapter < 1:
        print(f'PREPARE_FAIL: 章节必须大于 0 ({chapter})')
        return 1
    total = TOTAL_BOOKS.get(book)
    if total and chapter > total:
        print(f'PREPARE_FAIL: {book} 只有 {total} 章')
        return 1
    if chapter in note_chapters(book):
        print(f'SKIP: {book} 第{chapter}章 已由现有笔记覆盖')
        return 0
    os.makedirs('tmp', exist_ok=True)
    tmp = f'tmp/{book}-{chapter}.txt'
    if not os.path.exists(tmp):
        result = subprocess.run(
            [sys.executable, os.path.join(ROOT, 'extract_chapter.py'), book,
             str(chapter), '-o', tmp],
            cwd=ROOT,
            check=False,
        )
        if result.returncode != 0:
            print(f'EXTRACT_FAIL: {book} {chapter}')
            return 1
    with open(tmp, encoding='utf-8') as f:
        print(f'READY: {tmp} ({len(f.read())} chars)')
    return 0


def do_commit(book, chapter, next_task, log, vocab_file, themes_file):
    if chapter < 1:
        print(f'COMMIT_FAIL: 章节必须大于 0 ({chapter})')
        return 1
    if not vocab_file or not themes_file:
        print('COMMIT_FAIL: --vocab 和 --themes 均为必填')
        return 1

    # Read every required input before changing any project file.
    p = 'progress.md'
    vp = 'vocab.md'
    tp = 'themes.md'
    try:
        with open(p, encoding='utf-8') as f:
            text = f.read()
        with open(vp, encoding='utf-8') as f:
            vtext = f.read()
        with open(tp, encoding='utf-8') as f:
            ttext = f.read()
        with open(vocab_file, encoding='utf-8') as f:
            block = f.read().strip()
        with open(themes_file, encoding='utf-8') as f:
            tblock = f.read().strip()
    except OSError as exc:
        print(f'COMMIT_FAIL: 无法读取输入文件 ({exc})')
        return 1

    progress = progress_done_count(text)
    if progress is None:
        print('COMMIT_FAIL: progress 已完成数未找到')
        return 1
    done, total_chapters = progress
    if total_chapters != TOTAL_CHAPTERS:
        print(f'COMMIT_FAIL: progress 总章数应为 {TOTAL_CHAPTERS}, 当前为 {total_chapters}')
        return 1
    if done >= total_chapters:
        print(f'COMMIT_FAIL: 已完成 {done}/{total_chapters}, 不可继续累加')
        return 1

    total = TOTAL_BOOKS.get(book, chapter)
    new_done = done + 1
    text = re.sub(
        rf'- 已完成:(\d+) / {total_chapters} 章',
        f'- 已完成:{new_done} / {total_chapters} 章',
        text,
        count=1,
    )
    text = re.sub(r'- 当前任务:.*$', f'- 当前任务:{next_task}', text, count=1, flags=re.M)
    # 总体进度行末尾累计列表
    text = re.sub(rf'(?m)^- 已完成:\d+ / {total_chapters} 章.*$',
                  lambda m: update_summary_line(m.group(0), book, chapter), text, count=1)
    # 书卷表
    row = table_new_row(book, chapter, text)
    if row:
        if book in MINOR_ORDER:
            pat = re.compile(r'(?m)^\| 十二小先知 \|.*$')
            if not pat.search(text):
                pat = re.compile(r'(?m)^\| 十二小先知.*$')
            text, cnt = pat.subn(row, text)
        else:
            prefix, _kind = TABLE.get(book)
            pat = re.compile(r'(?m)^' + re.escape(prefix) + r'.*$')
            text, cnt = pat.subn(lambda m: row, text)
    # 日志追加
    if not text.endswith('\n'):
        text += '\n'
    text += f'- {DATE}:{log}\n'
    # ---- vocab.md ----
    idx = vtext.find('## 句式规律')
    if idx == -1:
        vtext = vtext.rstrip() + '\n\n' + block + '\n'
    else:
        vtext = vtext[:idx] + block + '\n\n' + vtext[idx:]
    # ---- themes.md ----
    nums = [int(m) for m in re.findall(r'^## (\d+)\. ', ttext, re.M)]
    n = max(nums) if nums else 0
    out = []
    for line in tblock.split('\n'):
        m = re.match(r'^## @(.*)$', line)
        if m:
            n += 1
            out.append(f'## {n}. {m.group(1)}')
        else:
            out.append(line)
    ttext = ttext.rstrip() + '\n\n' + '\n'.join(out) + '\n'
    # ---- run_log ----
    log_path = os.path.join('tmp', 'run_log.txt')
    try:
        with open(log_path, encoding='utf-8') as f:
            run_log = f.read()
    except FileNotFoundError:
        run_log = ''
    if run_log and not run_log.endswith('\n'):
        run_log += '\n'
    run_log += f'{book} {chapter} done\n'

    try:
        atomic_write(p, text)
        atomic_write(vp, vtext)
        atomic_write(tp, ttext)
        atomic_write(log_path, run_log)
    except OSError as exc:
        print(f'COMMIT_FAIL: 写入更新时出错 ({exc})')
        return 1
    print(f'COMMIT_OK: {book} {chapter} -> progress {new_done}/{total_chapters}, themes max {n}')
    return 0


if __name__ == '__main__':
    args = sys.argv[1:]
    if len(args) < 3 or args[0] not in ('prepare', 'commit'):
        print(__doc__)
        sys.exit(2)
    op = args[0]
    book = args[1]
    try:
        chapter = int(args[2])
    except ValueError:
        print(f'参数错误: 章节必须是整数 ({args[2]})')
        sys.exit(2)
    if op == 'prepare':
        sys.exit(do_prepare(book, chapter))
    elif op == 'commit':
        kv = {}
        i = 3
        while i < len(args):
            if args[i] in ('--next', '--log', '--vocab', '--themes') and i + 1 < len(args):
                kv[args[i][2:]] = args[i + 1]
                i += 2
            else:
                i += 1
        sys.exit(do_commit(book, chapter, kv.get('next', f'{book} 第{chapter + 1}章'),
                           kv.get('log', ''), kv.get('vocab'), kv.get('themes')))
