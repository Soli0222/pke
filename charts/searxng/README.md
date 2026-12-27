# searxng

SearXNG をクラスタ内メタ検索エンジンとして稼働させるための最小 Helm chart です。

- `searxng.settings` は `tpl` 経由で `/etc/searxng-config/settings.yml` にマウントし、`SEARXNG_SETTINGS_PATH` で参照します。
- `checksum/config` アノテーションにより `searxng.settings` 更新時に自動で Pod をローリング更新します。
- `SEARXNG_SECRET` などの機密値は `env` / `envFrom` で既存 Secret から注入してください。
- 既定の UID/GID は `977:977` です。ルート FS は読み取り専用で、`/etc/searxng`、`/var/cache/searxng`、`/tmp` は書き込み用の `emptyDir` です。
