from datetime import datetime, timezone
from urllib.parse import unquote

from bs4 import BeautifulSoup
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from markdownify import markdownify as md
from playwright.async_api import async_playwright

app = FastAPI(title="playwright-fetch-api")


@app.get("/fetch")
async def fetch_url(url: str):
    url = unquote(url)
    try:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=True)
            page = await browser.new_page()
            await page.goto(url, wait_until="networkidle", timeout=30000)

            html = await page.content()
            title_tag = await page.title()
            await browser.close()

        soup = BeautifulSoup(html, "html.parser")

        # タイトル取得: <title> → <h1>
        title = title_tag.strip() if title_tag else ""
        if not title:
            h1 = soup.find("h1")
            title = h1.get_text(strip=True) if h1 else ""

        # 本文抽出: <article> → <main> → <body>
        content = soup.find("article") or soup.find("main") or soup.find("body")
        if content is None:
            content = soup

        # 不要要素を除去
        for tag in content.find_all(["nav", "footer", "aside", "script", "style"]):
            tag.decompose()

        markdown = md(str(content), heading_style="ATX", strip=["a"]).strip()

        return {
            "url": url,
            "title": title,
            "markdown": markdown,
            "fetched_at": datetime.now(timezone.utc).isoformat(),
        }

    except Exception as e:
        return JSONResponse(
            status_code=500,
            content={"error": "fetch_failed", "message": str(e), "url": url},
        )
