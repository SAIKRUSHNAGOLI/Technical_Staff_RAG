#!/bin/bash

###############################################
# 環境変数セットアップスクリプト
#
# 各サービスの .env ファイルを対話的に作成します
###############################################

set -e

# 色定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# プロジェクトルートディレクトリ
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

echo -e "${BLUE}========================================${NC}"
echo -e "${BLUE}  環境変数セットアップ${NC}"
echo -e "${BLUE}========================================${NC}"
echo ""

###############################################
# ヘルパー関数
###############################################

# .envファイルが存在するかチェック
check_env_exists() {
    local service_dir=$1
    local env_file="$service_dir/.env"

    if [ -f "$env_file" ]; then
        return 0  # 存在する
    else
        return 1  # 存在しない
    fi
}

# .envファイルを作成（.env.exampleからコピー）
create_env_from_example() {
    local service_dir=$1
    local service_name=$2
    local example_file="$service_dir/.env.example"
    local env_file="$service_dir/.env"

    if [ ! -f "$example_file" ]; then
        echo -e "${RED}エラー: $example_file が見つかりません${NC}"
        return 1
    fi

    cp "$example_file" "$env_file"
    echo -e "${GREEN}✓ $service_name/.env を作成しました${NC}"
}

# ユーザーに確認を求める
ask_confirmation() {
    local message=$1
    local default=${2:-"y"}

    if [ "$default" = "y" ]; then
        prompt="[Y/n]"
    else
        prompt="[y/N]"
    fi

    read -p "$message $prompt: " answer
    answer=${answer:-$default}

    if [[ "$answer" =~ ^[Yy]$ ]]; then
        return 0
    else
        return 1
    fi
}

# ユーザーに値の入力を求める
ask_value() {
    local message=$1
    local default=$2
    local value

    if [ -n "$default" ]; then
        read -p "$message [$default]: " value
        value=${value:-$default}
    else
        read -p "$message: " value
    fi

    echo "$value"
}

# .envファイルの環境変数を更新
update_env_value() {
    local env_file=$1
    local key=$2
    local value=$3

    # 値が空の場合はスキップ
    if [ -z "$value" ]; then
        return
    fi

    # キーが存在する場合は置換、存在しない場合は追加
    if grep -q "^${key}=" "$env_file"; then
        # macOSとLinuxで互換性のあるsed
        if [[ "$OSTYPE" == "darwin"* ]]; then
            sed -i '' "s|^${key}=.*|${key}=${value}|" "$env_file"
        else
            sed -i "s|^${key}=.*|${key}=${value}|" "$env_file"
        fi
    else
        echo "${key}=${value}" >> "$env_file"
    fi
}

###############################################
# セットアップモードの選択
###############################################

echo -e "${YELLOW}セットアップモードを選択してください:${NC}"
echo ""
echo "  1) シンプルモード（推奨）"
echo "     → .env.example をそのままコピー"
echo "     → ローカル開発用のデフォルト設定を使用"
echo ""
echo "  2) カスタムモード"
echo "     → 本番環境用の設定を手動で入力"
echo "     → Azure OpenAI API キーなどを個別に設定"
echo ""

read -p "モードを選択 (1 または 2) [1]: " setup_mode
setup_mode=${setup_mode:-1}

###############################################
# Frontend のセットアップ
###############################################

echo ""
echo -e "${BLUE}[1/4] Frontend のセットアップ${NC}"

if check_env_exists "$PROJECT_ROOT/frontend"; then
    echo -e "${YELLOW}frontend/.env は既に存在します${NC}"
    if ask_confirmation "上書きしますか？" "n"; then
        create_env_from_example "$PROJECT_ROOT/frontend" "frontend"
    else
        echo -e "${GREEN}スキップしました${NC}"
    fi
else
    create_env_from_example "$PROJECT_ROOT/frontend" "frontend"
fi

###############################################
# System Server のセットアップ
###############################################

echo ""
echo -e "${BLUE}[2/4] System Server のセットアップ${NC}"

if check_env_exists "$PROJECT_ROOT/system-server"; then
    echo -e "${YELLOW}system-server/.env は既に存在します${NC}"
    if ask_confirmation "上書きしますか？" "n"; then
        if [ "$setup_mode" = "1" ]; then
            create_env_from_example "$PROJECT_ROOT/system-server" "system-server"
        else
            # カスタムモード（将来的に実装）
            create_env_from_example "$PROJECT_ROOT/system-server" "system-server"
            echo -e "${YELLOW}カスタムモードは未実装です。.env.example をコピーしました。${NC}"
            echo -e "${YELLOW}必要に応じて system-server/.env を編集してください。${NC}"
        fi
    else
        echo -e "${GREEN}スキップしました${NC}"
    fi
else
    if [ "$setup_mode" = "1" ]; then
        create_env_from_example "$PROJECT_ROOT/system-server" "system-server"
    else
        # カスタムモード（将来的に実装）
        create_env_from_example "$PROJECT_ROOT/system-server" "system-server"
        echo -e "${YELLOW}カスタムモードは未実装です。.env.example をコピーしました。${NC}"
        echo -e "${YELLOW}必要に応じて system-server/.env を編集してください。${NC}"
    fi
fi

###############################################
# AI Agent Server のセットアップ
###############################################

echo ""
echo -e "${BLUE}[3/4] AI Agent Server のセットアップ${NC}"

if check_env_exists "$PROJECT_ROOT/ai-agent-server"; then
    echo -e "${YELLOW}ai-agent-server/.env は既に存在します${NC}"
    if ask_confirmation "上書きしますか？" "n"; then
        if [ "$setup_mode" = "1" ]; then
            create_env_from_example "$PROJECT_ROOT/ai-agent-server" "ai-agent-server"
        else
            # カスタムモード
            create_env_from_example "$PROJECT_ROOT/ai-agent-server" "ai-agent-server"
            echo ""
            echo -e "${YELLOW}System Server URL 設定:${NC}"
            system_url=$(ask_value "System Server URL" "http://localhost:3755")
            update_env_value "$PROJECT_ROOT/ai-agent-server/.env" "SYSTEM_SERVER_URL" "$system_url"

            echo ""
            echo -e "${YELLOW}MCP Server URL 設定:${NC}"
            mcp_url=$(ask_value "MCP Server URL" "http://localhost:8030")
            update_env_value "$PROJECT_ROOT/ai-agent-server/.env" "MCP_SERVER_URL" "$mcp_url"

            echo -e "${GREEN}✓ AI Agent Server のカスタム設定が完了しました${NC}"
        fi
    else
        echo -e "${GREEN}スキップしました${NC}"
    fi
else
    if [ "$setup_mode" = "1" ]; then
        create_env_from_example "$PROJECT_ROOT/ai-agent-server" "ai-agent-server"
    else
        # カスタムモード
        create_env_from_example "$PROJECT_ROOT/ai-agent-server" "ai-agent-server"
        echo ""
        echo -e "${YELLOW}System Server URL 設定:${NC}"
        system_url=$(ask_value "System Server URL" "http://localhost:3755")
        update_env_value "$PROJECT_ROOT/ai-agent-server/.env" "SYSTEM_SERVER_URL" "$system_url"

        echo ""
        echo -e "${YELLOW}MCP Server URL 設定:${NC}"
        mcp_url=$(ask_value "MCP Server URL" "http://localhost:8030")
        update_env_value "$PROJECT_ROOT/ai-agent-server/.env" "MCP_SERVER_URL" "$mcp_url"

        echo -e "${GREEN}✓ AI Agent Server のカスタム設定が完了しました${NC}"
    fi
fi

###############################################
# MCP Server のセットアップ
###############################################

echo ""
echo -e "${BLUE}[4/4] MCP Server のセットアップ${NC}"

if check_env_exists "$PROJECT_ROOT/mcp-server"; then
    echo -e "${YELLOW}mcp-server/.env は既に存在します${NC}"
    if ask_confirmation "上書きしますか？" "n"; then
        if [ "$setup_mode" = "1" ]; then
            create_env_from_example "$PROJECT_ROOT/mcp-server" "mcp-server"
            echo -e "${YELLOW}⚠ Azure OpenAI と BigQuery の設定が必要です${NC}"
            echo -e "${YELLOW}  mcp-server/.env を編集して以下を設定してください:${NC}"
            echo -e "${YELLOW}  - AZURE_OPENAI_ENDPOINT${NC}"
            echo -e "${YELLOW}  - AZURE_OPENAI_API_KEY${NC}"
            echo -e "${YELLOW}  - BIGQUERY_PROJECT_ID${NC}"
            echo -e "${YELLOW}  - GOOGLE_APPLICATION_CREDENTIALS${NC}"
        else
            # カスタムモード
            create_env_from_example "$PROJECT_ROOT/mcp-server" "mcp-server"
            echo ""
            echo -e "${YELLOW}Azure OpenAI 設定:${NC}"

            openai_endpoint=$(ask_value "Azure OpenAI Endpoint" "https://your-resource.openai.azure.com/")
            update_env_value "$PROJECT_ROOT/mcp-server/.env" "AZURE_OPENAI_ENDPOINT" "$openai_endpoint"

            openai_deployment=$(ask_value "Azure OpenAI Deployment Name" "gpt-5-mini")
            update_env_value "$PROJECT_ROOT/mcp-server/.env" "AZURE_OPENAI_DEPLOYMENT_NAME" "$openai_deployment"

            openai_api_key=$(ask_value "Azure OpenAI API Key (空欄の場合はEntra ID認証)" "")
            update_env_value "$PROJECT_ROOT/mcp-server/.env" "AZURE_OPENAI_API_KEY" "$openai_api_key"

            echo ""
            echo -e "${YELLOW}BigQuery 設定:${NC}"

            bq_project=$(ask_value "BigQuery Project ID" "main-design-387806")
            update_env_value "$PROJECT_ROOT/mcp-server/.env" "BIGQUERY_PROJECT_ID" "$bq_project"

            bq_dataset=$(ask_value "BigQuery Dataset" "usage_analysis")
            update_env_value "$PROJECT_ROOT/mcp-server/.env" "BIGQUERY_DATASET" "$bq_dataset"

            bq_table=$(ask_value "BigQuery Table" "bi_data_ver3")
            update_env_value "$PROJECT_ROOT/mcp-server/.env" "BIGQUERY_TABLE" "$bq_table"

            bq_creds=$(ask_value "Google Application Credentials Path" "/usr/src/app/credentials/main-design-387806-3c74c0c2745e.json")
            update_env_value "$PROJECT_ROOT/mcp-server/.env" "GOOGLE_APPLICATION_CREDENTIALS" "$bq_creds"

            echo ""
            echo -e "${YELLOW}PostgreSQL 設定（特許ワード検索用 - ローカル開発）:${NC}"

            db_host=$(ask_value "DB Host" "localhost")
            update_env_value "$PROJECT_ROOT/mcp-server/.env" "DB_HOST" "$db_host"

            db_port=$(ask_value "DB Port" "8757")
            update_env_value "$PROJECT_ROOT/mcp-server/.env" "DB_PORT" "$db_port"

            db_name=$(ask_value "DB Name" "patent-word-search-db")
            update_env_value "$PROJECT_ROOT/mcp-server/.env" "DB_NAME" "$db_name"

            db_user=$(ask_value "DB User" "postgres")
            update_env_value "$PROJECT_ROOT/mcp-server/.env" "DB_USER" "$db_user"

            db_password=$(ask_value "DB Password" "postgres")
            update_env_value "$PROJECT_ROOT/mcp-server/.env" "DB_PASSWORD" "$db_password"

            db_table=$(ask_value "DB Table" "bi_data_ver3")
            update_env_value "$PROJECT_ROOT/mcp-server/.env" "DB_TABLE" "$db_table"

            echo ""
            echo -e "${YELLOW}データソース設定:${NC}"
            data_source=$(ask_value "Patent Word Search Data Source (bigquery/db)" "db")
            update_env_value "$PROJECT_ROOT/mcp-server/.env" "PATENT_WORD_SEARCH_DATA_SOURCE" "$data_source"

            echo -e "${GREEN}✓ MCP Server のカスタム設定が完了しました${NC}"
        fi
    else
        echo -e "${GREEN}スキップしました${NC}"
    fi
else
    if [ "$setup_mode" = "1" ]; then
        create_env_from_example "$PROJECT_ROOT/mcp-server" "mcp-server"
        echo -e "${YELLOW}⚠ Azure OpenAI と BigQuery の設定が必要です${NC}"
        echo -e "${YELLOW}  mcp-server/.env を編集して以下を設定してください:${NC}"
        echo -e "${YELLOW}  - AZURE_OPENAI_ENDPOINT${NC}"
        echo -e "${YELLOW}  - AZURE_OPENAI_API_KEY${NC}"
        echo -e "${YELLOW}  - BIGQUERY_PROJECT_ID${NC}"
        echo -e "${YELLOW}  - GOOGLE_APPLICATION_CREDENTIALS${NC}"
    else
        # カスタムモード
        create_env_from_example "$PROJECT_ROOT/mcp-server" "mcp-server"
        echo ""
        echo -e "${YELLOW}Azure OpenAI 設定:${NC}"

        openai_endpoint=$(ask_value "Azure OpenAI Endpoint" "https://your-resource.openai.azure.com/")
        update_env_value "$PROJECT_ROOT/mcp-server/.env" "AZURE_OPENAI_ENDPOINT" "$openai_endpoint"

        openai_deployment=$(ask_value "Azure OpenAI Deployment Name" "gpt-5-mini")
        update_env_value "$PROJECT_ROOT/mcp-server/.env" "AZURE_OPENAI_DEPLOYMENT_NAME" "$openai_deployment"

        openai_api_key=$(ask_value "Azure OpenAI API Key (空欄の場合はEntra ID認証)" "")
        update_env_value "$PROJECT_ROOT/mcp-server/.env" "AZURE_OPENAI_API_KEY" "$openai_api_key"

        echo ""
        echo -e "${YELLOW}BigQuery 設定:${NC}"

        bq_project=$(ask_value "BigQuery Project ID" "main-design-387806")
        update_env_value "$PROJECT_ROOT/mcp-server/.env" "BIGQUERY_PROJECT_ID" "$bq_project"

        bq_dataset=$(ask_value "BigQuery Dataset" "usage_analysis")
        update_env_value "$PROJECT_ROOT/mcp-server/.env" "BIGQUERY_DATASET" "$bq_dataset"

        bq_table=$(ask_value "BigQuery Table" "bi_data_ver3")
        update_env_value "$PROJECT_ROOT/mcp-server/.env" "BIGQUERY_TABLE" "$bq_table"

        bq_creds=$(ask_value "Google Application Credentials Path" "/usr/src/app/credentials/main-design-387806-3c74c0c2745e.json")
        update_env_value "$PROJECT_ROOT/mcp-server/.env" "GOOGLE_APPLICATION_CREDENTIALS" "$bq_creds"

        echo ""
        echo -e "${YELLOW}PostgreSQL 設定（特許ワード検索用 - ローカル開発）:${NC}"

        db_host=$(ask_value "DB Host" "localhost")
        update_env_value "$PROJECT_ROOT/mcp-server/.env" "DB_HOST" "$db_host"

        db_port=$(ask_value "DB Port" "8757")
        update_env_value "$PROJECT_ROOT/mcp-server/.env" "DB_PORT" "$db_port"

        db_name=$(ask_value "DB Name" "patent-word-search-db")
        update_env_value "$PROJECT_ROOT/mcp-server/.env" "DB_NAME" "$db_name"

        db_user=$(ask_value "DB User" "postgres")
        update_env_value "$PROJECT_ROOT/mcp-server/.env" "DB_USER" "$db_user"

        db_password=$(ask_value "DB Password" "postgres")
        update_env_value "$PROJECT_ROOT/mcp-server/.env" "DB_PASSWORD" "$db_password"

        db_table=$(ask_value "DB Table" "bi_data_ver3")
        update_env_value "$PROJECT_ROOT/mcp-server/.env" "DB_TABLE" "$db_table"

        echo ""
        echo -e "${YELLOW}データソース設定:${NC}"
        data_source=$(ask_value "Patent Word Search Data Source (bigquery/db)" "db")
        update_env_value "$PROJECT_ROOT/mcp-server/.env" "PATENT_WORD_SEARCH_DATA_SOURCE" "$data_source"

        echo -e "${GREEN}✓ MCP Server のカスタム設定が完了しました${NC}"
    fi
fi

###############################################
# 完了メッセージ
###############################################

echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}  環境変数セットアップ完了！${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo -e "${YELLOW}次のステップ:${NC}"
echo ""

if [ "$setup_mode" = "1" ]; then
    echo -e "  ${YELLOW}⚠ 以下の設定が必要です:${NC}"
    echo ""
    echo -e "  ${BLUE}[MCP Server]${NC}"
    echo -e "    mcp-server/.env を編集してください:"
    echo -e "      → AZURE_OPENAI_ENDPOINT"
    echo -e "      → AZURE_OPENAI_API_KEY"
    echo -e "      → BIGQUERY_PROJECT_ID"
    echo -e "      → GOOGLE_APPLICATION_CREDENTIALS"
    echo ""
    echo -e "  設定完了後、以下のコマンドで起動してください:"
    echo ""
    echo -e "    ${GREEN}make up${NC}"
    echo ""
else
    echo -e "  ${GREEN}✓ カスタムモードでの設定が完了しました${NC}"
    echo ""
    echo -e "  必要に応じて、各サービスの .env ファイルを確認・編集してください:"
    echo ""
    echo -e "    frontend/.env"
    echo -e "    system-server/.env"
    echo -e "    ai-agent-server/.env"
    echo -e "    mcp-server/.env"
    echo ""
    echo -e "  以下のコマンドで起動してください:"
    echo ""
    echo -e "    ${GREEN}make up${NC}"
    echo ""
fi
