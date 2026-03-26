# SPEC.md — playwright-fetch-api GHCR 化

## 目的

`playwright-fetch-api` を GHCR (GitHub Container Registry) でコンテナ化し、
`docker compose` 一発で 192.168.1.120 (n8n マシン) に移植できるようにする。

参考: [`waigoma/ast-treesitter-api`](https://github.com/waigoma/ast-treesitter-api) の構成に倣う。

---

## 成果物

| ファイル | 内容 |
|---|---|
| `Dockerfile` | Python + Playwright Chromium のイメージ |
| `compose.yml` | ベース compose (ポートバインド・環境変数のみ) |
| `compose.build.yml` | ビルド用オーバーライド (`build: .`) |
| `compose.ghcr.yml` | GHCR イメージ使用オーバーライド (`image: ghcr.io/<owner>/playwright-fetch-api:latest`) |
| `.github/workflows/docker-publish.yml` | main push 時に GHCR へ自動 push する CI |
| `.dockerignore` | 不要ファイル除外 |
| `README.md` | 使い方を更新 (GHCR 手順を追記) |

---

## Dockerfile 要件

- ベースイメージ: `python:3.12-slim`
- `requirements.txt` をインストール
- `playwright install --with-deps chromium` を実行 (ブラウザ込み)
- 起動コマンド: `uvicorn main:app --host 0.0.0.0 --port 7998`
- 非 root ユーザーで実行 (`appuser`)

## compose.yml 要件

```yaml
services:
  playwright-fetch-api:
    restart: unless-stopped
    ports:
      - "7998:7998"
    environment:
      - PORT=7998
```

## compose.ghcr.yml 要件

```yaml
# compose.ghcr.yml の REPLACE_OWNER を GitHub owner 名に書き換えてください
services:
  playwright-fetch-api:
    image: ghcr.io/<owner>/playwright-fetch-api:latest
```

## CI (.github/workflows/docker-publish.yml) 要件

- トリガー: `main` ブランチへの push
- GHCR へ `latest` タグで push
- `GITHUB_TOKEN` を使用 (secrets 不要)
- リポジトリは **private** なので `packages: write` 権限が必要

---

## 移植手順 (完成後)

1. 192.168.1.120 で `docker login ghcr.io`
2. `compose.ghcr.yml` の `<owner>` を `waigoma-team` に書き換え
3. `docker compose -f compose.yml -f compose.ghcr.yml up -d`
4. 既存の 192.168.1.124 の systemd サービスは移植確認後に停止

---

## 注意事項

- Playwright は Chromium の依存ライブラリが多い → `--with-deps` フラグ必須
- イメージサイズが大きくなりがち (1GB 超) → `.dockerignore` で `__pycache__` 等を除外
- `uv` は使わず `pip` で統一 (シンプルさ優先)
