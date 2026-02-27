# 統合テスト

MCPエンドポイントのE2Eテスト（実際のサービス連携を伴う）

## テストスクリプト

### `mcp_tools/test_patent_claim_create.py`
特許請求項作成エンドポイントのE2Eテスト

```bash
docker compose exec app python scripts/tests/mcp_tools/test_patent_claim_create.py \
  --patent-number JP2021123456 \
  --invention-description "発明の説明"
```

### `mcp_tools/test_simple_claim_create.py`
シンプル版の請求項作成E2Eテスト

```bash
docker compose exec app python scripts/tests/mcp_tools/test_simple_claim_create.py \
  --invention-title "タイトル" \
  --invention-description "説明"
```

---

**Note**: Unit Test（モックを使用）は`tests/`配下にpytest形式で実装してください。
