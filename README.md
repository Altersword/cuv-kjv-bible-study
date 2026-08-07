# CUV × KJV Bible Study

一个面向公开学习的中英圣经研读资料库，使用中文《和合本》（CUV）与英文《钦定本》（KJV）逐章对照，记录经文观察、英语表达、主题索引和阅读进度。

## 项目用途

这个项目适合：

- 想按书卷顺序系统阅读《圣经》的读者；
- 想同时对照中文和 KJV 英文表达的英语学习者；
- 想从文学、历史、神学和跨经文呼应角度整理阅读笔记的人；
- 希望在 Markdown 文件中搜索、复习和扩展个人研读资料的学习者。

这里的内容是学习笔记和研究线索，不是教会、宗派或学术机构的正式立场，也不能替代正式的经文版本、注释书或专业研究。

## 主要功能

| 功能 | 用途 | 入口 |
|---|---|---|
| 逐章研读笔记 | 保存每章的中英对照、结构观察、关键词和主题回应 | [`notes/`](notes/) |
| CUV × KJV 对照 | 对比中文和 KJV 的词汇、句式与叙事表达 | [`vocab.md`](vocab.md) |
| 主题索引 | 按编号积累跨章节主题、经文呼应和关键词 | [`themes.md`](themes.md) |
| 进度追踪 | 显示 66 卷、1189 章的整体完成情况 | [`progress.md`](progress.md) |
| 学习总览 | 保存阶段目标和历史导出快照 | [`学习总览.md`](学习总览.md) |
| PDF 章节提取 | 按 PDF 书签提取指定章节原文 | [`extract_chapter.py`](extract_chapter.py:60) |
| 批处理工作流 | 准备章节、提交词汇和主题内容、更新进度 | [`auto_batch.py`](auto_batch.py:180) |
| 数据完整性检查 | 根据笔记覆盖情况重建总体进度摘要 | [`rebuild_progress.py`](rebuild_progress.py:77) |
| 自动化验证 | 检查范围笔记、别名、进度解析和失败保护 | [`tests/test_workflow.py`](tests/test_workflow.py:1) |

## 当前规模

- 66 卷，1189 章；
- 1186 个笔记文件，其中包含双章范围文件和单章书卷的历史命名；
- 词汇、句式和主题索引持续累积；
- PDF 原始资料不随仓库发布。

## 快速开始

### 1. 安装依赖

```powershell
python -m pip install -r requirements.txt
```

### 2. 配置本地 PDF

PDF 被 `.gitignore` 排除。请只使用你有权保存和处理的本地文件：

```powershell
$env:BIBLE_PDF = 'D:\private\bible.pdf'
```

也可以在提取时显式指定：

```powershell
python extract_chapter.py 创世记 1 --pdf 'D:\private\bible.pdf'
```

### 3. 查看状态

```powershell
python status.py
```

### 4. 提取章节

```powershell
python extract_chapter.py 创世记 1
python extract_chapter.py 以赛亚 61 -o tmp\以赛亚-61.txt
```

### 5. 准备和提交研读内容

已有笔记会被识别并跳过，包括双章范围文件和历史别名：

```powershell
python auto_batch.py prepare 俄巴底亚 1
```

完成笔记后，将词汇块和主题块传给提交命令：

```powershell
python auto_batch.py commit 以赛亚 61 `
  --next "以赛亚 第62章" `
  --log "主题摘要" `
  --vocab tmp\vocab_block.md `
  --themes tmp\themes_block.md
```

### 6. 重建进度摘要

先预览，再写入 `progress.md`：

```powershell
python rebuild_progress.py
python rebuild_progress.py --write
```

## 目录结构

```text
notes/                 逐章研读笔记
progress.md            当前进度与阶段记录
themes.md              主题与经文呼应索引
vocab.md               CUV × KJV 词汇和句式表
学习总览.md             历史阶段目标与导出快照
extract_chapter.py     PDF 章节提取
auto_batch.py          主要批处理工作流
progress_bump.py       旧流程兼容工具
rebuild_progress.py    从笔记覆盖重建总体进度
status.py              单行状态检查
tests/                 回归测试
```

## 验证

```powershell
python -m unittest discover -v
```

测试覆盖范围笔记识别、书卷别名、1189 章进度解析、提交失败保护和摘要更新。

## 内容与版权说明

本仓库主要发布个人研读笔记、索引和辅助脚本。原始 PDF 不包含在仓库中，也不应在没有再分发许可的情况下上传到公开仓库。仓库当前没有附加开放许可证；除非另有明确授权，请不要将笔记、整理内容或衍生材料视为可自由复制或商业使用。

欢迎通过 Issue 或 Pull Request 提出勘误、脚本改进和资料整理建议。
