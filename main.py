from datetime import datetime, timezone
from urllib.parse import unquote

from bs4 import BeautifulSoup
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from markdownify import markdownify as md
from playwright.async_api import async_playwright

app = FastAPI(title="playwright-fetch-api")

# 本文候補セレクタ (優先順)
CONTENT_SELECTORS = [
    "article",
    '[role="main"]',
    ".article-body",
    ".article-content",
    ".entry-content",
    ".post-content",
    ".story-body",
    "#article-body",
    "#main-content",
    ".content-body",
    "main",
]

# 除去するタグ
NOISE_TAGS = [
    "nav", "footer", "aside", "script", "style",
    "header", "noscript", "iframe", "form",
    "button", "input", "select", "textarea",
]

# 除去するクラス/ID (部分一致)
NOISE_CLASS_PATTERNS = [
    "nav", "menu", "sidebar", "breadcrumb", "related",
    "recommend", "advertisement", "ad-", "banner",
    "social", "share", "comment", "footer", "header",
    "cookie", "popup", "modal", "overlay",
]


def clean_soup(soup: BeautifulSoup) -> BeautifulSoup:
    """不要要素を除去"""
    # タグベースで除去
    for tag in soup.find_all(NOISE_TAGS):
        tag.decompose()

    # クラス/ID ベースで除去 (decompose 済みタグを再参照しないようリストを先にコピー)
    for tag in list(soup.find_all(True)):
        if tag.parent is None:
            continue  # 既に decompose 済み
        try:
            classes = " ".join(tag.get("class", [])).lower()
            tag_id = (tag.get("id") or "").lower()
        except Exception:
            continue
        for pattern in NOISE_CLASS_PATTERNS:
            if pattern in classes or pattern in tag_id:
                tag.decompose()
                break

    return soup


def extract_content(soup: BeautifulSoup):
    """本文エリアを優先セレクタで抽出"""
    for selector in CONTENT_SELECTORS:
        el = soup.select_one(selector)
        if el and len(el.get_text(strip=True)) > 200:
            return el

    # フォールバック: body
    return soup.find("body") or soup


@app.get("/fetch")
async def fetch_url(url: str):
    url = unquote(url)
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            context = await browser.new_context(
                user_agent=(
                    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                    "AppleWebKit/537.36 (KHTML, like Gecko) "
                    "Chrome/122.0.0.0 Safari/537.36"
                ),
                locale="ja-JP",
                java_script_enabled=True,
            )
            page = await context.new_page()

            # networkidle を待つ、タイムアウト時は domcontentloaded にフォールバック
            try:
                await page.goto(url, wait_until="networkidle", timeout=25000)
            except Exception:
                await page.goto(url, wait_until="domcontentloaded", timeout=15000)

            html = await page.content()
            title_tag = await page.title()
            await browser.close()

        soup = BeautifulSoup(html, "html.parser")

        # タイトル取得
        title = title_tag.strip() if title_tag else ""
        if not title:
            h1 = soup.find("h1")
            title = h1.get_text(strip=True) if h1 else ""

        # 本文抽出
        content = extract_content(soup)

        # 不要要素を除去
        clean_soup(content)

        # Markdown 変換
        markdown_text = md(
            str(content),
            heading_style="ATX",
            strip=["a", "img"],          # リンクと画像は除去
            newline_style="backslash",
        ).strip()

        # 連続空行を 2 行に圧縮
        import re
        markdown_text = re.sub(r"\n{3,}", "\n\n", markdown_text)

        # 先頭のナビゲーション系テキストを除去 (箇条書きが 5 行以上続いたら除去)
        lines = markdown_text.split("\n")
        # 最初の実質的な段落を探す (20 文字以上の非リスト行)
        start_idx = 0
        bullet_run = 0
        for i, line in enumerate(lines):
            stripped = line.strip()
            if stripped.startswith(("* ", "- ", "+ ")) or stripped.startswith("#"):
                bullet_run += 1
            else:
                if stripped and len(stripped) > 20:
                    # 長い段落が来たらここを開始点とする
                    if bullet_run > 8:
                        start_idx = i
                        bullet_run = 0
                else:
                    bullet_run = 0

        markdown_text = "\n".join(lines[start_idx:]).strip()

        # 10000 字切り詰め
        if len(markdown_text) > 10000:
            markdown_text = markdown_text[:10000] + "\n\n...(truncated)"

        return {
            "url": url,
            "title": title,
            "markdown": markdown_text,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": "fetch_failed", "message": str(e), "url": url},
        )
