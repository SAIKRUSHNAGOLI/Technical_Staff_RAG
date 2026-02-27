"""
Pytest configuration and shared fixtures for AI Agent Server tests
"""

import os
import sys
from pathlib import Path
from typing import Generator
from unittest.mock import AsyncMock, Mock, patch

import pytest

# Add project root to Python path for imports
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Mock google.cloud.bigquery module before any imports
mock_bigquery = Mock()
sys.modules["google.cloud"] = Mock()
sys.modules["google.cloud.bigquery"] = mock_bigquery


@pytest.fixture
def mock_env_vars() -> Generator:
    """
    Mock environment variables for tests
    """
    env_vars = {
        "AZURE_OPENAI_API_KEY": "test-api-key",
        "AZURE_OPENAI_ENDPOINT": "https://test.openai.azure.com",
        "AZURE_OPENAI_MODEL_DEPLOYMENT_NAME": "test-gpt-4",
    }

    with patch.dict(os.environ, env_vars, clear=False):
        yield env_vars


@pytest.fixture
def mock_azure_chat_completion():
    """
    Mock AzureChatCompletion for tests
    """
    mock_completion = AsyncMock()
    mock_response = Mock()
    mock_response.__str__ = Mock(return_value="Test AI response")
    mock_completion.get_chat_message_content = AsyncMock(return_value=mock_response)

    return mock_completion


@pytest.fixture
def mock_kernel():
    """
    Mock Semantic Kernel for tests
    """
    mock = Mock()
    mock.add_service = Mock()
    return mock


@pytest.fixture
def sample_task_data():
    """
    Sample task data for tests
    """
    return {
        "task_id": "test_task_123",
        "thread_id": "test_thread_456",
        "user_id": "test_user_789",
        "user_message": "テストメッセージ",
    }


@pytest.fixture
def sample_search_results():
    """
    Sample BigQuery search results for tests
    """
    return [
        {
            "title": "テスト特許1",
            "material_text": "テスト素材1",
            "example_name": "実施例1",
            "claim_text": "請求項1",
            "usage_text": "用途1",
        },
        {
            "title": "テスト特許2",
            "material_text": "テスト素材2",
            "example_name": "実施例2",
            "claim_text": "請求項2",
            "usage_text": "用途2",
        },
    ]
