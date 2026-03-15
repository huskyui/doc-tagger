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
