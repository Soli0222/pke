# AGENTS.md

PKE は Ansible、Helmfile、Flux CD、Terraform で K3s 基盤を管理する。
構成の入口は [README.md](README.md)、DB 運用は [CNPG.md](CNPG.md)、監視運用は [MONITORING.md](MONITORING.md) を参照する。
バージョン・アプリ一覧・IP は設定ファイルを正とし、この文書に複製しない。

## 変更の基本

- YAML は `.yaml`、Helmfile の Go template は `.gotmpl` を使う。
- Ansible built-in module は FQCN を優先し、既存の role boundary を保つ。
- Secret は 1Password Operator の `OnePasswordItem` を基本とする。平文の認証情報をコード、ログ、PR に残さない。
- Git commit は Conventional Commits を使う。ドキュメントとコメントは日本語でよい。
- 文書には現在の構成・操作・制約を書く。変更経緯、Issue ごとの作業記録、検証日時は本文に蓄積しない。
- 複数クラスタへの変更は、natsume / meruto それぞれの適用範囲と差分を確認する。

## Ansible とクラスタの識別

inventory は `ansible/inventories/hosts.yaml` の `all.children` 配下に置く。
K3s ノードの host_vars に `cluster: <name>` を必ず指定し、etcd は `<cluster>_etcd` グループに所属させる。
`setup-etcd` と `k3s_datastore_endpoint` は `groups[cluster + '_etcd']` を参照する。
クラスタ固有値は host_vars、group_vars、クラスタ別グループで管理する。

natsume は `natsume-03` が server / etcd の1台構成。
meruto は `meruto-02` が server / etcd。
現在 agent はないが、`k3s_agent` グループと join 先の `ansible/inventories/group_vars/k3s_agent.yaml` は追加に備えて残す。
Ubuntu 26.04 の既定の sudo は sudo-rs で、パスワードを入力する become（`-K`）では Ansible がプロンプトを検出できず待ち続ける。
`ssh-agent-sudo` を入れる前の初回だけ `-K -e ansible_become_exe=sudo.ws` を付け、host_vars には書かない。
`sudo.ws` は Falco の信頼済みプログラムに含まれず、実行のたびに `Read sensitive file untrusted` を検知させる。
`lune-02` は `edge_gateway` グループの VPS で K3s ノードではない。監視のラベルとして `cluster: meruto` を持つが、`k3s_cluster` / `etcd` 向けの playbook の対象にしない。
ホストの Alloy と Falco の playbook（`install-alloy` / `update-alloy-monitoring` / `configure-falco` / `update-falco`）は `k3s_cluster:edge_gateway` を対象にする。

ストレージの対象を実ディスクの存在だけで拡張しない。
`natsume-03` は TopoLVM が `/dev/vda5` と `/dev/vda4`（`topolvm_storage`）。パーティションを作るのは `/dev/vda5` だけ。
TopoLVM のパーティションと PV はノードごとに異なるため、host_vars に書く。
natsume / meruto とも既定の StorageClass は `topolvm`。
`meruto-02` の TopoLVM は T500 を by-id で指定し、`/var/lib/rancher` と `/var/lib/kubelet` は `ubuntu-vg` の LV（`k3s_data_volumes`）にする。

ネットワークは host_vars の `network_netplan` に定義する。
meruto は public interface を持たない。外への通信は IPv4 / IPv6 とも `wg0` から lune-02 を通り、LAN にはデフォルトルートを置かない。K3s の 6443 は `k3s_bind_all_interfaces: false`、SSH は `sshd_listen_addresses` で LAN のアドレスだけで待ち受ける。UFW は適用のたびに reset して一時的に無効になるため、UFW だけに頼らず待ち受けも絞る。
meruto の LoadBalancer は K3s の servicelb ではなく MetalLB が担う。lune-02 経由で公開する Service は `lune` pool（annotation 指定、広告なし）を使い、lune-02 の HAProxy から wg0 の NodePort（`nodeport-addresses` で wg0 のアドレスに限定）で受ける。LAN だけの Service は `lan` pool（`192.168.50.200-249`、enp3s0 で L2 広告、IPv4 の SingleStack）を使う。LAN だけの Ingress は IngressClass `traefik-local`（`lan` pool の `192.168.50.201`）を使い、ホスト名は `*.home.str08.net` の下に置く。
K3s の external IP と TLS SAN は host_vars の設定を尊重する。

## Flux と Helm chart

アプリは `flux/clusters/<cluster>/apps/<app>/` に置く。
追加時は `kustomizations/<app>.yaml` と root `kustomization.yaml` への登録をそろえ、CRD や Secret などの依存を `dependsOn` で表す。
Helmfile は Cilium、1Password Connect / Operator、Flux Operator の bootstrap を担当する。
その後のアプリは Flux で管理する。
Ingress の証明書は Traefik の default TLSStore の wildcard を使い、Ingress に `spec.tls` と `cert-manager.io/cluster-issuer` を書かない。wildcard で覆えない深いホスト名だけ個別に発行する。

| chart の種類 | 参照元 |
|---|---|
| upstream が配布する chart | upstream の `HelmRepository` |
| 別リポジトリで開発する自作アプリ | `oci://ghcr.io/soli0222/charts` の OCI `HelmRepository` |
| PKE 内で管理する chart | `flux-system` の `GitRepository` と `chart: ./charts/<name>` |

upstream が公式 Helm chart を配布していないアプリは、生のワークロードマニフェストを `flux/` に直接並べず、`charts/<name>` に自作 Helm chart を置いて `HelmRelease` から参照する（`crawl4ai` などと同様）。
HelmRelease の chart version は Renovate が追跡できる形で明示する。
`charts/` の chart を変更したら `Chart.yaml` の `version` を上げる。
Flux は `ChartVersion` で artifact を更新するため、version 据え置きでは反映されない。
README だけの変更は version 更新を要しない。
`appVersion` はアプリのバージョンであり、chart version と区別する。

## ノード・クラスタを追加する

ノードの増減では `hosts.yaml` と `host_vars/<node>.yaml` を更新する。
natsume の node DNS は `flux/clusters/natsume/apps/external-dns-config/node-dnsendpoints.yaml` も確認する。
常駐サービスを変えたら `alloy_systemd_units` を更新する。
ホスト・unit・netplan・CNPG 定義を変えたら `python3 scripts/sync-monitoring-inventory.py` で監視の期待対象を再生成する。HelmRelease の生成ブロックは直接編集しない。

新規 K3s クラスタには以下をそろえる。

- inventory の `<cluster>_etcd` と host_vars の `cluster`
- `helmfile/environments/<cluster>.yaml` と `helmfile/manifests/flux/<cluster>/fluxinstance.yaml`
- `flux/clusters/<cluster>/` のアプリと root 登録
- Alloy のクラスタラベル、Mimir の保存先 prefix、通知経路

## DB と監視の変更

CNPG の DB はアプリ用を natsume、Grafana・ntfy 用を meruto に置き、すべて1 instance。
DB を追加・変更するときはバックアップ、PodMonitor、`cnpg_cluster` ラベルをそろえ、監視の期待対象を再生成する。あわせて[CNPG.md](CNPG.md) を更新する。
operator の存在だけで DB の存在を判断しない。

メトリクスの `cluster` は Kubernetes クラスタ、`cnpg_cluster` は DB 名に使う。
Alloy の共通 relabel 経路と、ルールの入力 matcher・出力 label・保存先 prefix の分離を維持する。
共通ルールの定義は `charts/monitoring-rules/`、クラスタ別設定は各 `apps/monitoring-rules/` に置く。
本番への障害注入は実施しない。本番への合成通知テストは通常実施せず、ユーザーが明示的に依頼した場合のみ、影響のない一時ルールで行い確認後に必ず削除する。

## 検証と反映

変更に対応する確認を行い、結果と未確認の範囲を PR に記載する。

| 変更 | 確認 |
|---|---|
| GitHub Actions | `actionlint`（リポジトリのルートで実行。ShellCheck があればシェルも検証） |
| Ansible | 対象 playbook の `--syntax-check`、対象ホストを限定した `--check --diff` |
| Helmfile | environment ごとの template / diff。1Password を使うため認証情報を出力しない |
| Flux / chart | 対象クラスタの Kustomize build、chart の lint / render、CI の `flux-diff` と `chart-version-guard` |
| 監視ルール・通知 | `scripts/validate-monitoring-rules.py`、`scripts/validate-slack-alerts.py` |
| Alloy のラベル・ホスト収集 | `scripts/validate-cluster-labels.py` |
| Terraform | 対象ディレクトリで fmt / validate / plan |
| 文書 | 設定との整合、リンクとコマンドの確認、`git diff --check` |

`actionlint` はクラスタ接続や認証情報なしで実行でき、問題がなければ出力なしで終了する。Lefthook を使う場合は `lefthook install` で任意で有効化できる。

適用先は `soli.natsume` / `soli.meruto` を明示する。
Flux の反映は Ready に加えて適用 revision と対象リソースの generation を確認し、実際の収集・評価・アプリ状態まで照合する。
ホストの Alloy 更新は `ansible/update-alloy-monitoring.yaml` で1台ずつ行う。
