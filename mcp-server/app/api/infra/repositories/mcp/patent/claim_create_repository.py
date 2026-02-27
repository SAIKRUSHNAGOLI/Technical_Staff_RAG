import logging

from app.api.application.prompt_builders.patent import ClaimCreatePromptBuilder
from app.api.application.repositories.mcp.patent import ClaimCreateRepositoryProtocol
from app.api.domain.entities.patent import ClaimTableEntity
from app.api.infra.services import PatentAnalysisService
from app.decorators.access_control import private

__all__ = [
    "ClaimCreateRepository",
]

logger = logging.getLogger(__name__)


class ClaimCreateRepository(ClaimCreateRepositoryProtocol):
    """
    リポジトリ（特許請求項作成ツール）
    """

    def __init__(
        self,
        analysis_service: PatentAnalysisService,
    ):
        """
        コンストラクタ

        Args:
            analysis_service: 特許分析サービス
        """
        self._service = analysis_service

    async def create_claims_from_patents(
        self,
        patent_numbers: list[str],
        invention_description: str,
        temperature: float = 0.1,
    ) -> ClaimTableEntity:
        # 特許情報を取得する
        patent_info_list = await self._fetch_patent_information(patent_numbers)

        # プロンプトビルダーを使用してプロンプトを構築
        prompt_builder = ClaimCreatePromptBuilder()
        system_prompt = prompt_builder.build_system_prompt()
        user_prompt = prompt_builder.build_user_prompt(
            patent_info_list=patent_info_list,
            invention_description=invention_description,
        )

        # JSON形式で請求項を生成
        result = await self._service._adapter.generate_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            response_model=ClaimTableEntity,
        )

        return ClaimTableEntity(**result)

    @private
    async def _fetch_patent_information(
        self,
        patent_numbers: list[str],
    ) -> list[str]:
        """
        特許番号リストから特許情報を取得する

        Args:
            patent_numbers: 特許番号のリスト

        Returns:
            特許情報のテキストリスト
        """

        # 特許番号のみを使用する（外部API連携は未実装）
        logger.info("特許番号のみを使用します（外部API連携は未実装）")
        patent_info_list = [
            f"特許番号: {num}\n（外部API連携未実装のため、詳細情報は取得できません）"
            for num in patent_numbers
        ]

        return patent_info_list

    @private
    def _format_patent_data(self, patent_data: dict) -> str:
        """
        特許データを読みやすいテキスト形式に整形する

        Args:
            patent_data: J-PlatPat APIから取得した特許データ

        Returns:
            整形された特許情報テキスト
        """
        parts = []

        # 基本情報
        if patent_data.get("patent_number"):
            parts.append(f"特許番号: {patent_data['patent_number']}")

        if patent_data.get("title"):
            parts.append(f"発明の名称: {patent_data['title']}")

        # 出願情報
        if patent_data.get("application_number"):
            parts.append(f"出願番号: {patent_data['application_number']}")

        if patent_data.get("filing_date"):
            parts.append(f"出願日: {patent_data['filing_date']}")

        # 要約
        if patent_data.get("abstract"):
            parts.append(f"\n【要約】\n{patent_data['abstract']}")

        # 請求項
        if patent_data.get("claims"):
            parts.append(f"\n【請求項】\n{patent_data['claims']}")

        # 発明の詳細な説明（長すぎる場合は省略）
        if patent_data.get("description"):
            description = patent_data["description"]
            if len(description) > 5000:
                description = description[:5000] + "\n...(以下省略)"
            parts.append(f"\n【発明の詳細な説明】\n{description}")

        # IPC分類
        if patent_data.get("ipc_codes"):
            ipc_codes = ", ".join(patent_data["ipc_codes"])
            parts.append(f"\nIPC分類: {ipc_codes}")

        return "\n".join(parts)
