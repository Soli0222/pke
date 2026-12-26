# searxng

SearXNG をクラスタ内メタ検索エンジンとして稼働させるための最小 Helm chart です。

- `searxng.settings` は `tpl` 経由で `/etc/searxng-config/settings.yml` にマウントし、`SEARXNG_SETTINGS_PATH` で参照します。
- `checksum/config` アノテーションにより `searxng.settings` 更新時に自動で Pod をローリング更新します。
- `SEARXNG_SECRET` などの機密値は `env` / `envFrom` で既存 Secret から注入してください。
