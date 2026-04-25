# AWS CDK for Python Sample

This repository provides an AWS CDK for Python sample that deploys a private connectivity architecture with Amazon RDS for PostgreSQL, VPC Lattice, a consumer VPC, a private EC2 instance, and Systems Manager VPC endpoints. It demonstrates a multi-stack deployment pattern with cross-stack references for secure access to private resources without a bastion host.

このリポジトリは、AWS CDK for Python を使って、以下の構成をデプロイするサンプルです。

- Resource Gateway 側 VPC と Amazon RDS for PostgreSQL
- Consumer 側 VPC と VPC Lattice Service Network
- プライベートサブネット上の EC2 インスタンス
- Systems Manager 接続用の VPC Interface Endpoint

4つのスタックを順番にデプロイすることで、VPC Lattice を介してプライベートな RDS へアクセスするためのネットワーク構成を再現します。

## 構成概要

本アプリケーションは [app.py](app.py) から次の4スタックを生成します。

1. `RG-Network`
   Resource Gateway 側の VPC、プライベートサブネット、セキュリティグループ、RDS PostgreSQL、VPC Lattice Resource Gateway / Resource Configuration を作成します。
2. `CS-ServiceNetwork`
   Consumer 側の VPC、プライベートサブネット、Internet Gateway、NAT Gateway、VPC Lattice Service Network、Service Network 用 VPC Endpoint を作成します。
3. `CS-PrivateEC2`
   Consumer 側 VPC のプライベートサブネットに EC2 インスタンスを作成します。
4. `SSM-Endpoint`
   SSM 接続用の Interface VPC Endpoint (`ssm`, `ssmmessages`, `ec2messages`) を作成します。

スタック依存関係は次の通りです。

`RG-Network` -> `CS-ServiceNetwork` -> `CS-PrivateEC2`

`CS-ServiceNetwork` -> `SSM-Endpoint`

## ディレクトリ構成

```text
.
|-- app.py
|-- cdk.json
|-- requirements.txt
`-- stacks/
    |-- __init__.py
    |-- cs_private_ec2_stack.py
    |-- cs_service_network_stack.py
    |-- rg_network_stack.py
    `-- ssm_endpoint_stack.py
```

## 前提条件

以下を事前に準備してください。

- Python 3.11 以降
- Node.js と AWS CDK CLI
- AWS CLI の認証設定
- CDK Bootstrap 済みの AWS アカウント / リージョン

また、このコードでは一部の値を前提として参照しています。

- SSM Parameter Store に `MyKMSKeyID` が登録されていること
  - RDS のマスターユーザーシークレット暗号化用 KMS Key ID として参照します。
- `EC2Instance_Role` という IAM Instance Profile が存在すること
  - EC2 インスタンスにアタッチされます。
- EC2 用 AMI ID が対象リージョンで有効であること
  - 現在のコードでは `ami-0b2cd2a95639e0e5b` を使用しています。
- デフォルトの Availability Zone として `ap-northeast-1a`, `ap-northeast-1c` を使用する想定であること

## セットアップ

### 1. 依存関係のインストール

仮想環境を作成して依存関係をインストールします。

```bash
python -m venv .venv
```

Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

macOS / Linux:

```bash
source .venv/bin/activate
pip install -r requirements.txt
```

### 2. AWS CDK CLI のインストール

未導入の場合はインストールします。

```bash
npm install -g aws-cdk
```

グローバルインストールを行わない場合は、各コマンドを `npx aws-cdk` で置き換えても実行できます。

### 3. Bootstrap

対象アカウント / リージョンで未実施の場合のみ実行します。

```bash
cdk bootstrap
```

## Windows での実行に関する補足

[cdk.json](cdk.json) では CDK アプリの実行コマンドが `python3 app.py` になっています。Windows 環境で `python3` コマンドが解決できない場合は、次のいずれかで対応してください。

- `python3` コマンドが使えるように Python ランチャーや PATH を設定する
- `npx aws-cdk --app ".venv\\Scripts\\python.exe app.py" <subcommand>` の形式で実行する
- 必要に応じて [cdk.json](cdk.json) の `app` を Windows 向けコマンドに変更する

例:

```powershell
npx aws-cdk --app ".venv\Scripts\python.exe app.py" ls
npx aws-cdk --app ".venv\Scripts\python.exe app.py" synth
```

## 使い方

### スタック一覧の確認

```bash
cdk ls
```

Windows で CDK CLI をグローバルインストールしていない場合や `python3` が使えない場合は、以下の形式で実行してください。

```powershell
npx aws-cdk --app ".venv\Scripts\python.exe app.py" ls
```

### CloudFormation テンプレートの生成

```bash
cdk synth
```

### 差分確認

```bash
cdk diff
```

### デプロイ

```bash
cdk deploy --all
```

個別にデプロイする場合は依存順で実行してください。

```bash
cdk deploy RG-Network
cdk deploy CS-ServiceNetwork
cdk deploy CS-PrivateEC2
cdk deploy SSM-Endpoint
```

### 削除

```bash
cdk destroy --all
```

## 実装メモ

- [app.py](app.py) でスタック生成順とクロススタック参照を管理しています。
- [stacks/rg_network_stack.py](stacks/rg_network_stack.py) で RDS と VPC Lattice Resource Configuration を作成し、後続スタックへ ID を渡しています。
- [stacks/cs_service_network_stack.py](stacks/cs_service_network_stack.py) で Consumer 側ネットワークと Service Network Endpoint を作成しています。
- [stacks/cs_private_ec2_stack.py](stacks/cs_private_ec2_stack.py) の EC2 は PostgreSQL クライアントをインストールする UserData を持ちます。
- [stacks/ssm_endpoint_stack.py](stacks/ssm_endpoint_stack.py) により、踏み台なしで Systems Manager 経由の接続を想定しています。

## 注意事項

- NAT Gateway や RDS を作成するため、AWS 利用料金が発生します。
- ハードコードされた AMI ID や AZ 名は、利用リージョンや時期によって変更が必要です。
- 本番利用前に、セキュリティグループ、暗号化設定、バックアップ設定、パラメータ設定を見直してください。

## 参考コマンド

```bash
cdk doctor
cdk context
cdk watch
```

## License

必要に応じて、このセクションを利用するライセンスに合わせて更新してください。
