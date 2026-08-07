import os
import tempfile
import unittest
from pathlib import Path

import auto_batch
from progress_bump import update_summary_line


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.cwd = os.getcwd()
        self.temp_dir = tempfile.TemporaryDirectory()
        os.chdir(self.temp_dir.name)
        Path('notes').mkdir()

    def tearDown(self):
        os.chdir(self.cwd)
        self.temp_dir.cleanup()

    def test_note_ranges_and_aliases_are_counted(self):
        Path('notes/创世记-01-02.md').write_text('range', encoding='utf-8')
        Path('notes/俄巴底亚书.md').write_text('single', encoding='utf-8')

        self.assertEqual(auto_batch.note_chapters('创世记'), {1, 2})
        self.assertEqual(auto_batch.note_chapters('俄巴底亚'), {1})
        self.assertEqual(auto_batch.notes_done('创世记'), 2)

    def test_prepare_skips_a_chapter_covered_by_a_range(self):
        Path('notes/创世记-01-02.md').write_text('range', encoding='utf-8')

        self.assertEqual(auto_batch.do_prepare('创世记', 1), 0)
        self.assertFalse(Path('tmp/创世记-1.txt').exists())

    def test_progress_parser_reads_current_total(self):
        self.assertEqual(
            auto_batch.progress_done_count('- 已完成:1189 / 1189 章'),
            (1189, 1189),
        )

    def test_commit_rejects_missing_blocks_before_writing(self):
        progress = Path('progress.md')
        original = '- 已完成:1 / 1189 章\n- 当前任务:以赛亚 第1章\n'
        progress.write_text(original, encoding='utf-8')
        Path('vocab.md').write_text('## 句式规律\n', encoding='utf-8')
        Path('themes.md').write_text('## 1. existing\n', encoding='utf-8')

        result = auto_batch.do_commit(
            '以赛亚', 1, '以赛亚 第2章', 'log',
            'missing-vocab.md', 'missing-themes.md',
        )

        self.assertEqual(result, 1)
        self.assertEqual(progress.read_text(encoding='utf-8'), original)

    def test_summary_updates_the_requested_book(self):
        line = '- 已完成:1 / 1189 章(A 1–1 完卷)'
        result = update_summary_line(line, 'B', 1, False)
        self.assertIn('+ B 1–1', result)
        self.assertNotIn('B 2–2', result)


if __name__ == '__main__':
    unittest.main()
