# GitHub の管理（廃止手続き中）

GitHub リポジトリの設定管理は `Soli0222/repo-baseline` に移る。
このディレクトリは、Terraform の state からリポジトリと default branch を外すためだけの一時構成である。
適用が終わったら、ディレクトリごと削除する。

`removed.tf` はすべてのリソースを `destroy = false` で外す。
GitHub 上のリポジトリと設定は変更しない。

## 適用

```bash
cd terraform/github
source ./setup.sh
terraform init
terraform plan -out=github.tfplan
terraform apply github.tfplan
```

plan の要約が `0 to add, 0 to change, 0 to destroy` で、64 件（`github_repository` と `github_branch_default` が 32 件ずつ）が forget になっていることを確認してから適用する。
forget 以外の操作が含まれる場合は適用しない。

適用後、`terraform state list` が何も出力しないことを確認する。
