# crawl4ai

セルフホスト Crawl4AI（Web コンテンツ Markdown 抽出）を稼働させるための最小 Helm chart です。

- v0.9.0 以降は `CRAWL4AI_API_TOKEN` 未設定時に `127.0.0.1` のみへ bind するため、`env` / `envFrom` で既存 Secret から注入してください。
- Headless Chromium の安定稼働のため、既定で `/dev/shm` にメモリ `emptyDir`（`1Gi`）をマウントします。
- Chromium と同梱 Redis が書き込むため、ルート FS は読み取り専用にしていません。Pod はイメージ既定のユーザーで起動します。
