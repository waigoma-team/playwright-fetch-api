# playwright-fetch-api

Playwright (Chromium headless) で URL を取得し、Markdown に変換して返す FastAPI サーバーですの。

## Docker (GHCR) で起動する

### GHCR イメージを使う場合 (推奨)

```bash
docker compose -f compose.yml -f compose.ghcr.yml up -d
```

### ローカルビルドする場合

```bash
docker compose -f compose.yml -f compose.build.yml up -d --build
```

## ローカルセットアップ

```bash
pip install -r requirements.txt
playwright install --with-deps chromium
```

## 起動方法

```bash
uvicorn main:app --host 0.0.0.0 --port 7998
```

## systemd user service として起動する

```bash
cp playwright-fetch-api.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now playwright-fetch-api
```

## API

### GET /fetch

| パラメータ | 型 | 説明 |
|-----------|-----|------|
| `url` | string | 取得する URL (URL エンコード可) |

**成功レスポンス:**

```json
{
  "url": "https://example.com",
  "title": "Example Domain",
  "markdown": "# Example Domain\n\nThis domain is for use in illustrative examples...",
  "fetched_at": "2024-01-01T00:00:00+00:00"
}
```

**エラーレスポンス (HTTP 500):**

```json
{
  "error": "fetch_failed",
  "message": "エラーの詳細",
  "url": "https://example.com"
}
```

## 使用例

```bash
curl "http://localhost:7998/fetch?url=https://example.com"
```
