# セットアップスクリプト

MCPサーバーの初期セットアップ

## RSA鍵ペア生成

JWT認証（RS256）用のRSA鍵ペア生成

```bash
# デフォルト設定（2048 bits）
python scripts/setup/generate_rsa_keys.py

# カスタム設定
python scripts/setup/generate_rsa_keys.py \
  --key-size 4096 \
  --private-key keys/private.pem \
  --public-key keys/public.pem \
  --force

# ヘルプ
python scripts/setup/generate_rsa_keys.py --help
```

## Makefile

```bash
# 鍵生成
make -C scripts/setup generate-keys

# その他のコマンド
make -C scripts/setup help
```
