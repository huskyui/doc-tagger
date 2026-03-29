import argparse
import os
import re
import sys
from typing import Optional

from openai import OpenAI


DEFAULT_BASE_URL = "https://api.siliconflow.cn/v1"
DEFAULT_MODEL = "deepseek-ai/DeepSeek-V3"

PROMPT_TEMPLATE = """
你是一个软件工程知识库整理助手。

任务：
根据提供的 Markdown 技术文章内容，为文章生成合适的技术标签。

要求：
1. 生成 3-6 个标签
2. 标签必须是英文小写
3. 标签应反映技术领域、技术组件或核心概念
4. 不要生成重复标签

输出格式：

tags:
- tag1
- tag2
- tag3
- tag4

文章内容：
{content}
""".lstrip()


def _build_client(api_key: str, base_url: str) -> OpenAI:
    return OpenAI(api_key=api_key, base_url=base_url)


def generate_tags(
    markdown_content: str,
    *,
    api_key: Optional[str] = None,
    base_url: str = DEFAULT_BASE_URL,
    model: str = DEFAULT_MODEL,
    temperature: float = 0.2,
    max_tokens: int = 160,
    max_content_chars: int = 2000,
) -> str:
    """
    Returns the model's raw text response (expected to be YAML-like).
    """
    resolved_key = api_key or os.getenv("SILICONFLOW_API_KEY")
    if not resolved_key:
        raise RuntimeError(
            "Missing API key. Set env var SILICONFLOW_API_KEY or pass api_key=..."
        )

    client = _build_client(resolved_key, base_url)
    prompt = PROMPT_TEMPLATE.format(content=markdown_content[:max_content_chars])

    response = client.chat.completions.create(
        model=model,
        messages=[
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": prompt},
        ],
        temperature=temperature,
        max_tokens=max_tokens,
    )
    return response.choices[0].message.content or ""


def extract_tags(raw_response: str) -> list[str]:
    """Parse tags from the model's YAML-like response."""
    tags: list[str] = []
    for line in raw_response.splitlines():
        m = re.match(r"^\s*-\s+(.+)$", line)
        if m:
            tag = m.group(1).strip().lower()
            if tag:
                tags.append(tag)
    return tags


def _read_input(path: Optional[str]) -> str:
    if path and path != "-":
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return sys.stdin.read()


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Generate tags for a Markdown document.")
    parser.add_argument(
        "path",
        nargs="?",
        default="-",
        help="Markdown file path, or '-' to read from stdin (default).",
    )
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--max-content-chars", type=int, default=2000)
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--max-tokens", type=int, default=160)
    args = parser.parse_args(argv)

    content = _read_input(args.path)
    if not content.strip():
        print("Empty input.", file=sys.stderr)
        return 2

    try:
        out = generate_tags(
            content,
            base_url=args.base_url,
            model=args.model,
            temperature=args.temperature,
            max_tokens=args.max_tokens,
            max_content_chars=args.max_content_chars,
        )
    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1

    print(out.strip())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
