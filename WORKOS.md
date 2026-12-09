# WorkOS AuthKit の共通認証基盤

PKE 上の Web アプリとリモート MCP サーバーの認証・認可に WorkOS AuthKit（Production 環境）を使用する。
WorkOS 側の設定は Dashboard で管理し、アプリごとの接続値は 1Password の `OnePasswordItem` を通じて Flux の `HelmRelease` へ注入する。

## 役割分担

| 層 | 担当 |
|---|---|
| WorkOS AuthKit / Connect | Hosted UI、ユーザー管理、パスキー / MFA、Web アプリ向け OIDC、MCP 向け OAuth 2.1（CIMD / DCR / RFC 8707 Resource Indicators） |
| 1Password（`Kubernetes` vault） | 環境固有の `issuer`・`clientId`・`allowedSubjects` をアプリ別の `values.yaml` として保管 |
| PKE（Flux） | 各アプリの `OnePasswordItem` と `HelmRelease`（`redirectUri`、`mcp.oauth.resourceUrl`、`valuesFrom`） |
| 各アプリ（[sui](flux/clusters/natsume/apps/sui/) / [hokan](flux/clusters/natsume/apps/hokan/) 等） | Authorization Code + PKCE（S256）の Web ログイン、および JWKS による RS256 / RFC 9068（`at+jwt`）の MCP Bearer 検証 |

## WorkOS Dashboard の設定（Production 環境）

本番アプリは **Production** 環境を使用する（Staging 環境とはドメイン・ユーザー・Client ID が独立する）。

### Authentication

- **Methods**
  - `Passkeys`: 有効にする。
  - `Email + Password` / `Magic Auth`: 初回パスキー登録時に一時的に有効化し、パスキー（予備を含む）を登録した後は不要であれば無効化する。パスワードを残す場合は `Compromised passwords` を有効にする。
- **Providers**
  - 利用しない外部 OAuth プロバイダ（Demo credentials を含む）はすべて無効にする。
- **Features**
  - `Hosted UI`: 有効にする。
  - `Sign-up`: **無効** にし、自己登録を禁止する。
  - `Multi-factor auth`: `Email + Password` または `Magic Auth` を有効のまま運用する場合は有効（Authenticator app / TOTP）にする。
  - `User impersonation`: 無効にする。

### Domains・Users

- **Domains**: Default（`*.authkit.app`）のまま使用する。Custom Domains や B2B 向けの Enterprise SSO / Directory Sync / Admin Portal は使用しない。
- **Users**: 利用者アカウントを管理画面から作成し、発行された User ID（`user_...`）を `allowedSubjects` に使う。

### Connect（Web OIDC / MCP OAuth 2.1）

- **Configuration**
  - **CIMD（Client ID Metadata Documents）** と互換用の **DCR（Dynamic Client Registration）** を有効にする。
  - **Resource Indicators** に各リモート MCP サーバーの公開 URL（例: `https://<app>/mcp`）を登録する。複数 MCP サーバーごとに URL を登録することで、アクセストークンの `aud` をサーバー単位で分離する。
- **Applications**
  - Web ログインを持つアプリごとに `Create application` で作成する。
  - `Application management` は **`Managed by you`**、`Client authentication` は **`Use PKCE`**（Public Client・Client Secret なし）を選択する。
  - 作成後の詳細画面で Redirect URI（`https://<app>/api/auth/callback`）を登録し、発行された `Client ID`（`client_...`）を控える。

## 1Password と Flux の連携

1Password の `Kubernetes` vault に `<app>-oidc`（例: `sui-oidc`, `hokan-oidc`）を作成し、フィールド名 **`values.yaml`** に Helm values の断片を登録する。`image` など他のブロックは含めない。

```yaml
auth:
  oidc:
    issuer: "https://<subdomain>.authkit.app"
    clientId: "<Connect Application の client_...>"
    allowedSubjects:
      - "<WorkOS の user_...>"
```

各アプリの `HelmRelease` は `spec.valuesFrom`（`valuesKey: values.yaml`、`optional: false`）で Secret を読み込む。
`HelmRelease` の `spec.values.auth.oidc` 側には `redirectUri` と `allowedEmails: []` のみを書き、`issuer`・`clientId`・`allowedSubjects` は重複させない。

同じ vault 内に同名のアイテムが複数存在すると 1Password Operator が意図しない UUID に同期する場合がある。
アイテムを入れ替えた際に Secret のキーや値が切り替わらない場合は、対象の `Secret` と `OnePasswordItem` を再作成し、`HelmRelease` を reconcile する。

## 新しいアプリ・MCP サーバーを追加する

1. WorkOS の **Production** 環境で以下を登録する。
   - Web ログイン用: Connect → Applications（`Managed by you`、`Use PKCE`、Redirect URI）
   - MCP 用: Connect → Configuration の Resource Indicators（公開 `/mcp` URL）
2. 1Password の `Kubernetes` vault に `<app>-oidc` を作成し、`values.yaml` フィールドへ `issuer`・`clientId`・`allowedSubjects` を登録する。
3. PKE の `flux/clusters/<cluster>/apps/<app>/` に `onepassworditem-oidc.yaml` を追加し、`kustomization.yaml` と `HelmRelease`（`valuesFrom`・`redirectUri`・`mcp.oauth.resourceUrl`）を設定する。

## 制約とセキュリティ前提

- **カスタム scope を使わない**: WorkOS Connect は CIMD / DCR の動的クライアントに対してダッシュボードや API からカスタム scope を割り当てられない（標準 OIDC scope のみ）。MCP のアクセス制御は `iss`・`aud`（Resource Indicator URL）・`sub`（`allowedSubjects`）の一致検証で行い、アプリ側でカスタム scope を必須にしない。
- **無料枠の境界**: AuthKit の基本認証・パスキー・TOTP・Connect は無料枠内で運用する。Custom Domains・Enterprise SSO・Directory Sync などの有料機能は有効化しない。
- **即時アクセス遮断**: 発行済みの自己完結型 JWT は `exp` まで有効になり得る。即時停止が必要な場合は、1Password の `allowedSubjects` から対象 `user_...` を除外してアプリへ反映する。
- **パスキー紛失時の復旧**: WorkOS Dashboard 自体は別の管理者認証でログインできるため、必要に応じて一時的に `Magic Auth` を有効化してパスキーを再登録する。緊急時のクラスタ操作経路（[RECOVERY.md](RECOVERY.md)）は外部 IdP に依存しない。

## 運用確認

WorkOS 側の discovery と、各アプリの Protected Resource Metadata・Flux 状態を確認する。

```sh
# WorkOS の OIDC / OAuth 認可サーバー metadata（<subdomain> を実環境に置換）
curl --fail "https://<subdomain>.authkit.app/.well-known/openid-configuration"
curl --fail "https://<subdomain>.authkit.app/.well-known/oauth-authorization-server"

# アプリ側の Protected Resource Metadata と無認証時の challenge
curl --fail "https://sui.str08.net/.well-known/oauth-protected-resource/mcp"
curl --fail "https://hokan.pstr.space/.well-known/oauth-protected-resource/mcp"
curl -sS -D - -o /dev/null -X POST "https://sui.str08.net/mcp" | grep -i "www-authenticate"

# natsume 側の Flux・Secret キー名確認（値は出力しない）
kubectl --context soli.natsume -n flux-system get kustomization sui hokan
kubectl --context soli.natsume -n sui get helmrelease,onepassworditem,pod
kubectl --context soli.natsume -n hokan get helmrelease,onepassworditem,pod
kubectl --context soli.natsume -n sui get secret sui-oidc -o jsonpath='{.data}' | python3 -c 'import json,sys; print(list(json.load(sys.stdin).keys()))'
```

`/.well-known/oauth-authorization-server` に `client_id_metadata_document_supported: true`、`authorization_response_iss_parameter_supported: true`、`issuer` と同一オリジンの `jwks_uri` が含まれること、および各 Secret のキーが `['values.yaml']` であることを確認する。
