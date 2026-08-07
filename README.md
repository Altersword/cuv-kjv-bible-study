# 圣经精读工作区

这是一个基于中英对照 PDF 的《圣经》逐章精读资料库，包含章节笔记、词汇表、主题索引和进度记录。

## 环境

```powershell
python -m pip install -r requirements.txt
```

源 PDF 默认保留在本机，不纳入 Git。请确认你拥有再分发权限；否则只在本机保存 PDF，并通过 `BIBLE_PDF` 或 `--pdf` 指定路径，见 [extract_chapter.py](extract_chapter.py:31)。

```powershell
$env:BIBLE_PDF = 'D:\private\bible.pdf'
```

## 常用命令

查看当前状态：

```powershell
python status.py
```

根据 `notes/` 覆盖情况重建总体进度摘要：

```powershell
python rebuild_progress.py
python rebuild_progress.py --write
```

提取章节原文：

```powershell
python extract_chapter.py 创世记 1
python extract_chapter.py 以赛亚 61 -o tmp\以赛亚-61.txt
```

准备下一章时，脚本会识别单章、双章范围文件和历史别名；已有内容会输出 `SKIP`：

```powershell
python auto_batch.py prepare 俄巴底亚 1
```

提交精读结果前，先准备 vocab 和 themes 内容，再一次性传入：

```powershell
python auto_batch.py commit 以赛亚 61 `
  --next "以赛亚 第62章" `
  --log "主题摘要" `
  --vocab tmp\vocab_block.md `
  --themes tmp\themes_block.md
```

新记录优先使用 `auto_batch.py commit`；`progress_bump.py` 仅用于不更新词汇表和主题索引的旧流程。

## 验证

运行回归测试：

```powershell
python -m unittest discover -v
```

脚本会检查范围笔记识别、书卷别名、进度总章数、提交失败时不写入，以及跨卷摘要更新。

## 发布前检查

确认 `.gitignore` 没有误排除需要提交的资料，并检查 `progress.md` 与 `学习总览.md` 是否代表同一时间点。公开仓库不要上传没有再分发许可的 PDF。
