import argparse
import datetime as dt
import hashlib
import json
import os
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional

from doc_tagger import DEFAULT_BASE_URL, DEFAULT_MODEL, extract_tags, generate_tags


SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    "dist",
    "build",
}


@dataclass(frozen=True)
class FileInfo:
    path: str
    mtime: float
    size: int
    sha256: str
    content: str


def iter_md_files(root: str) -> Iterable[str]:
    p = Path(root)
    if p.is_file():
        if p.suffix.lower() == ".md":
            yield str(p)
        return

    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS and not d.startswith(".")]
        for fn in filenames:
            if fn.startswith("."):
                continue
            if not fn.lower().endswith(".md"):
                continue
            yield os.path.join(dirpath, fn)


def read_file_info(path: str) -> FileInfo:
    st = os.stat(path)
    with open(path, "rb") as f:
        data = f.read()
    sha = hashlib.sha256(data).hexdigest()
    content = data.decode("utf-8", errors="replace")
    return FileInfo(path=path, mtime=st.st_mtime, size=st.st_size, sha256=sha, content=content)


def init_db(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS doc_tags (
          path TEXT PRIMARY KEY,
          sha256 TEXT NOT NULL,
          mtime REAL NOT NULL,
          size INTEGER NOT NULL,
          tags_json TEXT NOT NULL,
          raw_response TEXT NOT NULL,
          model TEXT NOT NULL,
          base_url TEXT NOT NULL,
          temperature REAL NOT NULL,
          max_content_chars INTEGER NOT NULL,
          updated_at TEXT NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_doc_tags_sha256 ON doc_tags(sha256)")
    conn.commit()


def load_existing_sha(conn: sqlite3.Connection, path: str) -> Optional[str]:
    row = conn.execute("SELECT sha256 FROM doc_tags WHERE path = ?", (path,)).fetchone()
    return row[0] if row else None


def upsert_record(
    conn: sqlite3.Connection,
    info: FileInfo,
    *,
    tags: list[str],
    raw_response: str,
    model: str,
    base_url: str,
    temperature: float,
    max_content_chars: int,
) -> None:
    now = dt.datetime.now(dt.timezone.utc).isoformat()
    conn.execute(
        """
        INSERT INTO doc_tags (
          path, sha256, mtime, size, tags_json, raw_response,
          model, base_url, temperature, max_content_chars, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(path) DO UPDATE SET
          sha256=excluded.sha256,
          mtime=excluded.mtime,
          size=excluded.size,
          tags_json=excluded.tags_json,
          raw_response=excluded.raw_response,
          model=excluded.model,
          base_url=excluded.base_url,
          temperature=excluded.temperature,
          max_content_chars=excluded.max_content_chars,
          updated_at=excluded.updated_at
        """,
        (
            info.path,
            info.sha256,
            info.mtime,
            info.size,
            json.dumps(tags, ensure_ascii=True),
            raw_response,
            model,
            base_url,
            float(temperature),
            int(max_content_chars),
            now,
        ),
    )
    conn.commit()


def main(argv: Optional[list[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        description="Batch tag Markdown files and store results in a local SQLite sidecar DB."
    )
    parser.add_argument("root", help="A Markdown file or a directory to scan recursively.")
    parser.add_argument("--db", default="tags.sqlite", help="SQLite file path (default: tags.sqlite).")
    parser.add_argument("--force", action="store_true", help="Re-tag even if content hash matches.")
    parser.add_argument("--limit", type=int, default=0, help="Process at most N files (0 = no limit).")
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--base-url", default=DEFAULT_BASE_URL)
    parser.add_argument("--max-content-chars", type=int, default=2000)
    parser.add_argument("--temperature", type=float, default=0.2)
    parser.add_argument("--max-tokens", type=int, default=160)
    args = parser.parse_args(argv)

    root = Path(args.root).expanduser()
    if not root.exists():
        print(f"[error] path does not exist: {root}", file=sys.stderr)
        return 1

    conn = sqlite3.connect(args.db)
    try:
        init_db(conn)

        processed = 0
        skipped = 0
        failed = 0

        for path in iter_md_files(str(root)):
            if args.limit and processed + skipped + failed >= args.limit:
                break

            try:
                info = read_file_info(path)
            except Exception as e:
                failed += 1
                print(f"[fail] {path}: read/stat error: {e}", file=sys.stderr)
                continue

            existing_sha = load_existing_sha(conn, info.path)
            if (not args.force) and existing_sha == info.sha256:
                skipped += 1
                continue

            try:
                raw = generate_tags(
                    info.content,
                    base_url=args.base_url,
                    model=args.model,
                    temperature=args.temperature,
                    max_tokens=args.max_tokens,
                    max_content_chars=args.max_content_chars,
                )
                tags = extract_tags(raw)
                upsert_record(
                    conn,
                    info,
                    tags=tags,
                    raw_response=raw,
                    model=args.model,
                    base_url=args.base_url,
                    temperature=args.temperature,
                    max_content_chars=args.max_content_chars,
                )
                processed += 1
                print(f"[ok] {path} -> {tags}")
            except Exception as e:
                failed += 1
                print(f"[fail] {path}: {e}", file=sys.stderr)

        print(f"done: ok={processed} skipped={skipped} failed={failed} db={args.db}")
        return 0 if failed == 0 else 1
    finally:
        conn.close()


if __name__ == "__main__":
    raise SystemExit(main())

