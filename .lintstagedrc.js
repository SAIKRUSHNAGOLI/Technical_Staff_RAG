/**
 * lint-staged configuration
 * 変更されたファイルのみを対象に Lint チェックを実行
 */
module.exports = {
  // Frontend - TypeScript/TSX ファイル
  'frontend/**/*.{ts,tsx}': [
    'cd frontend && npm run lint --',
  ],

  // System Server - TypeScript ファイル
  'system-server/**/*.ts': [
    'cd system-server && npm run lint --',
  ],

  // AI Agent Server - Python ファイル
  'ai-agent-server/**/*.py': [
    'cd ai-agent-server && uv run ruff check',
    'cd ai-agent-server && uv run black --check',
  ],

  // MCP Server - Python ファイル
  'mcp-server/**/*.py': [
    'cd mcp-server && uv run ruff check',
    'cd mcp-server && uv run black --check',
  ],
};
