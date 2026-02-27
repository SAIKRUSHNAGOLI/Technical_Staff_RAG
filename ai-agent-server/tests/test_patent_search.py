"""
特許検索API のテスト
"""

import pytest
from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


class TestPatentSearchAPI:
    """特許検索APIのテストクラス"""

    def test_generate_jplatpat_search_query_success(self):
        """J-PlatPat検索式生成の成功テスト"""
        request_data = {
            "invention_description": "AI を用いた画像認識システム",
            "search_type": "J_PLATPAT",
            "thread_id": "test-thread-id",
            "task_id": "test-task-id",
        }

        # 環境変数が設定されていない場合はスキップ
        # 実際のテストでは環境変数のモックまたは設定が必要
        pytest.skip("Azure OpenAI環境変数が必要なためスキップ")

        response = client.post("/patent-search/generate", json=request_data)

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "search_query" in data
        assert data["search_type"] == "J_PLATPAT"
        assert data["task_id"] == "test-task-id"

    def test_generate_google_patents_search_query_success(self):
        """Google Patents検索式生成の成功テスト"""
        request_data = {
            "invention_description": "リチウムイオン電池の高容量化",
            "search_type": "GOOGLE_PATENTS",
            "thread_id": "test-thread-id",
            "task_id": "test-task-id",
        }

        pytest.skip("Azure OpenAI環境変数が必要なためスキップ")

        response = client.post("/patent-search/generate", json=request_data)

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "success"
        assert "search_query" in data
        assert data["search_type"] == "GOOGLE_PATENTS"

    def test_generate_search_query_invalid_type(self):
        """不正な検索タイプでのエラーテスト"""
        request_data = {
            "invention_description": "テスト発明",
            "search_type": "INVALID_TYPE",
            "thread_id": "test-thread-id",
            "task_id": "test-task-id",
        }

        pytest.skip("Azure OpenAI環境変数が必要なためスキップ")

        response = client.post("/patent-search/generate", json=request_data)

        assert response.status_code == 400

    def test_generate_search_query_empty_description(self):
        """発明内容が空の場合のテスト"""
        request_data = {
            "invention_description": "",
            "search_type": "J_PLATPAT",
            "thread_id": "test-thread-id",
            "task_id": "test-task-id",
        }

        pytest.skip("Azure OpenAI環境変数が必要なためスキップ")

        response = client.post("/patent-search/generate", json=request_data)

        # 発明内容が空でもリクエストは受け付けられるが、
        # 生成される検索式が有用でない可能性がある
        # バリデーションを追加する場合は400エラーを期待
        assert response.status_code in [200, 400]


class TestPatentSearchPrompts:
    """特許検索プロンプトのテスト"""

    def test_jplatpat_prompt_generation(self):
        """J-PlatPatプロンプト生成のテスト"""
        from prompts.patent_search.gen_query_jplatpat import (
            gen_query_jplatpat_system_prompt,
        )

        user_input = "AI を用いた画像認識システム"
        prompt = gen_query_jplatpat_system_prompt(user_input)

        assert user_input in prompt
        assert "J-PlatPat" in prompt
        assert "検索式" in prompt

    def test_google_patents_prompt_generation(self):
        """Google Patentsプロンプト生成のテスト"""
        from prompts.patent_search.gen_query_google_patents import (
            gen_query_google_patents_system_prompt,
        )

        user_input = "リチウムイオン電池の高容量化"
        prompt = gen_query_google_patents_system_prompt(user_input)

        assert user_input in prompt
        assert "Google Patents" in prompt
        assert "検索式" in prompt
