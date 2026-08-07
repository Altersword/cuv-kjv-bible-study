# -*- coding: utf-8 -*-
"""兼容性进度更新器。

用法:
    python progress_bump.py <书卷名> <章号> <是否完卷0/1> <日志主题行>

新学习记录应优先使用 auto_batch.py commit；本脚本仅保留给不涉及
vocab.md 与 themes.md 的旧工作流。
"""
import datetime
import os
import re
import sys

from auto_batch import TOTAL_CHAPTERS, atomic_write

try:
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass


def usage():
    print(__doc__.strip())


def update_summary_line(line, book, chapter, finish):
    """Update this book's segment directly instead of relying on the last one."""
    pattern = re.compile(
        r'(\+ ' + re.escape(book) + r' )(\d+)–(\d+)( 完卷)?'
    )
    match = pattern.search(line)
    suffix = ' 完卷' if finish else ''
    if match:
        end = max(int(match.group(3)), chapter)
        replacement = f'{match.group(1)}1–{end}{suffix}'
        return line[:match.start()] + replacement + line[match.end():]

    closing = line.rfind(')')
    if closing == -1:
        raise ValueError('总体进度行格式错误，缺少右括号')
    return line[:closing] + f' + {book} 1–{chapter}{suffix}' + line[closing:]


def main(args):
    if len(args) != 4:
        usage()
        return 2
    book, raw_chapter, raw_finish, logline = args
    try:
        chapter = int(raw_chapter)
    except ValueError:
        print(f'参数错误: 章节必须是整数 ({raw_chapter})')
        return 2
    if chapter < 1 or raw_finish not in ('0', '1'):
        print('参数错误: 章节必须大于 0，是否完卷只能是 0 或 1')
        return 2
    finish = raw_finish == '1'

    progress_path = 'progress.md'
    log_path = os.path.join('tmp', 'run_log.txt')
    try:
        with open(progress_path, encoding='utf-8') as f:
            progress = f.read()
        if os.path.exists(log_path):
            with open(log_path, encoding='utf-8') as f:
                run_log = f.read()
        else:
            run_log = ''
    except OSError as exc:
        print(f'UPDATE_FAIL: 无法读取项目文件 ({exc})')
        return 1

    match = re.search(r'(?m)^- 已完成:(\d+) / (\d+) 章.*$', progress)
    if not match:
        print('UPDATE_FAIL: progress 已完成数未找到')
        return 1
    old_done, total = map(int, match.groups())
    if total != TOTAL_CHAPTERS:
        print(f'UPDATE_FAIL: progress 总章数应为 {TOTAL_CHAPTERS}, 当前为 {total}')
        return 1
    if old_done >= total:
        print(f'UPDATE_FAIL: 已完成 {old_done}/{total}, 不可继续累加')
        return 1

    summary = update_summary_line(match.group(0), book, chapter, finish)
    progress = progress[:match.start()] + summary.replace(
        f'- 已完成:{old_done} / {total} 章',
        f'- 已完成:{old_done + 1} / {total} 章',
        1,
    ) + progress[match.end():]
    next_task = (
        f'{book} 已完成；请手动指定下一任务'
        if finish else f'{book} 第{chapter + 1}章'
    )
    progress = re.sub(r'(?m)^- 当前任务:.*$', f'- 当前任务:{next_task}', progress, count=1)
    progress = progress.rstrip('\n') + (
        f'\n- {datetime.date.today().isoformat()}:{book} {chapter} 精读({logline})\n'
    )
    if run_log and not run_log.endswith('\n'):
        run_log += '\n'
    run_log += f'{book} {chapter} done\n'

    try:
        atomic_write(progress_path, progress)
        atomic_write(log_path, run_log)
    except OSError as exc:
        print(f'UPDATE_FAIL: 写入项目文件时出错 ({exc})')
        return 1
    print(f'OK {old_done}->{old_done + 1} {book} {chapter}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
