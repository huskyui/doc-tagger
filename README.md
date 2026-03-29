# 文档打标项目（doc-tagger）

使用 SiliconFlow OpenAI 兼容接口，为 Markdown 文档生成技术标签（输出 YAML 风格的 `tags:` 列表）。

## 环境准备（conda）

建议使用 Python 3.10+。

```bash
conda create -n doc-tagger python=3.11 -y
conda activate doc-tagger
```

## 安装依赖

```bash
pip install -r requirements.txt
```

## 配置密钥

脚本默认读取环境变量 `SILICONFLOW_API_KEY`。

```bash
export SILICONFLOW_API_KEY="YOUR_KEY"
```

Windows PowerShell：

```powershell
$env:SILICONFLOW_API_KEY="YOUR_KEY"
```

## 启动/运行

### 1) 对单个 Markdown 文件打标

```bash
python3 doc_tagger.py /path/to/article.md
```

### 2) 从 stdin 读取内容打标

```bash
cat /path/to/article.md | python3 doc_tagger.py -
```

## 批量遍历目录并存储（方法2：不改原文）

使用 `tag_batch.py` 递归扫描目录下的 `.md` 文件，把 tags 写入本地 SQLite 文件（默认 `tags.sqlite`），不会修改原始 Markdown。

```bash
python3 tag_batch.py /path/to/docs_dir
```

自定义数据库路径：

```bash
python3 tag_batch.py /path/to/docs_dir --db /path/to/tags.sqlite
```

增量策略：默认按文件内容 `sha256` 判断是否需要重打；内容未变会跳过。强制重打：

```bash
python3 tag_batch.py /path/to/docs_dir --force
```

## 导出到 Hugo（归档、分门别类）

Hugo 常用做法是：每篇文章是一个带 Front Matter 的 Markdown。我们不改原始文档，而是从 `tags.sqlite` 导出一份 Hugo 可直接使用的 Markdown 到 Hugo 的 `content/` 目录下。

示例（导出到 `content/posts`）：

```bash
python3 export_hugo.py --db tags.sqlite --root /path/to/docs_dir --out /path/to/hugo-site/content/posts
```

分类（categories）策略：默认用“相对路径的第 1 层文件夹”作为分类（例如 `backend/java/a.md` 会得到 `categories: ["backend"]`）。可调整：

```bash
python3 export_hugo.py --out /path/to/hugo-site/content/posts --categories-from-path 2
```

如果目标文件已存在默认跳过；强制覆盖：

```bash
python3 export_hugo.py --out /path/to/hugo-site/content/posts --force
```

## 导出到 Obsidian（保留图片相对路径）

如果你的目标是先在 Obsidian 里整理归档，推荐导出到一个新的 Vault 目录，而不是直接改原始文档。

```bash
python3 export_obsidian.py --db tags.sqlite --root /path/to/docs_dir --out /path/to/obsidian_vault
```

导出规则：

- 每篇文档会生成到 `obsidian_vault/<category>/note.md`
- `category` 默认取源文件相对路径的第一层目录；没有目录的文件会放到 `inbox/`
- 会自动补上 YAML front matter：`title`、`date`、`tags`、`category`、`source_path`
- Markdown 里的相对路径图片会被复制到 `obsidian_vault/_assets/`，并自动重写链接

预览但不写文件：

```bash
python3 export_obsidian.py --db tags.sqlite --root /path/to/docs_dir --out /path/to/obsidian_vault --dry-run
```

强制覆盖已存在的导出文件：

```bash
python3 export_obsidian.py --db tags.sqlite --root /path/to/docs_dir --out /path/to/obsidian_vault --force
```

## 可选参数

```bash
python3 doc_tagger.py /path/to/article.md \
  --model deepseek-ai/DeepSeek-V3 \
  --base-url https://api.siliconflow.cn/v1 \
  --max-content-chars 2000 \
  --temperature 0.2 \
  --max-tokens 160
```

## 常见问题

- 提示 `Missing API key`：请确认已设置 `SILICONFLOW_API_KEY`，或在代码里传入 `api_key=...`。
- 输出为空：请确认输入 Markdown 内容不为空；stdin 模式下别忘了传 `-`。
