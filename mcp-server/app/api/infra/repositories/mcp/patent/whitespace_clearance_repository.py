import asyncio
import re

from app.api.application.prompt_builders.patent import NoveltyPromptBuilder
from app.api.application.repositories.mcp.patent import (
    WhitespaceClearanceRepositoryProtocol,
)
from app.api.domain.entities.patent import NoveltyResultEntity
from app.api.infra.repositories.mcp.patent.base_clearance_repository import (
    BaseClearanceRepository,
)
from app.utils.patent_utils import calculate_product_match, generate_uuid

__all__ = [
    "WhitespaceClearanceRepository",
]


class WhitespaceClearanceRepository(
    BaseClearanceRepository, WhitespaceClearanceRepositoryProtocol
):
    """
    リポジトリ（ホワイトスペース / クリアランス分析ツール）

    - ホワイトスペース探索で確定した仮請求項の新規性評価に使用する
    """

    async def analyze_patent_clearance(
        self,
        invention_claims: str,
        target_patent_numbers: list[str],
        temperature: float = 0.1,
        use_latest_analysis: bool = False,
    ) -> NoveltyResultEntity:
        """
        特許新規性評価を実行する

        Args:
            invention_claims: 仮請求項
            target_patent_numbers: 比較対象特許番号リスト
            temperature: 温度パラメータ
            use_latest_analysis: このパラメータは無視されます（後方互換性のため残しています）

        Returns:
            新規性評価結果エンティティ
        """

        # 比較対象特許情報を取得する
        target_patents_info = await self._fetch_target_patents(target_patent_numbers)

        # 新規性評価用プロンプトを構築する
        prompt_builder = NoveltyPromptBuilder()
        system_prompt = prompt_builder.build_system_prompt()
        user_prompt = prompt_builder.build_user_prompt(
            invention_claims=invention_claims,
            target_patents_info=target_patents_info,
        )

        # バッチサイズに応じてmax_tokensを動的に調整
        # GPT-5-mini対応: コンテキスト長400Kに対応してmax_tokensを大幅に増加
        # - 1-5件: 100000トークン（詳細な評価が可能）
        # - 6-10件: 80000トークン（標準）
        # - 11-15件: 60000トークン（中程度）
        # - 16-20件: 50000トークン（簡潔）
        # - 21件以上: 40000トークン（最小限）
        batch_size = len(target_patent_numbers)
        if batch_size <= 5:
            max_tokens = 100000
        elif batch_size <= 10:
            max_tokens = 80000
        elif batch_size <= 15:
            max_tokens = 60000
        elif batch_size <= 20:
            max_tokens = 50000
        else:
            max_tokens = 40000

        self._logger.info(
            f"新規性評価のmax_tokensを設定: {max_tokens} (バッチサイズ: {batch_size}件, GPT-5-mini対応)"
        )

        # JSON形式で新規性評価を実行する
        result = await self._service._adapter.generate_json(
            system_prompt=system_prompt,
            user_prompt=user_prompt,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        # 対比表IDを設定する
        for item in result.get("items", []):
            for table in item.get("comparison_tables", []):
                if "comparison_id" not in table or not table["comparison_id"]:
                    table["comparison_id"] = generate_uuid()

                # product_match を match_score から自動生成する
                for claim_detail in table.get("claim_details", []):
                    match_score = claim_detail.get("match_score", 0)
                    claim_detail["product_match"] = calculate_product_match(match_score)

        # フェーズ2-4を並列実行して速度改善
        await asyncio.gather(
            # フェーズ2: 構成要件ごとの詳細評価
            self._evaluate_claim_item_details(
                result=result,
                invention_claims=invention_claims,
                target_patents_info=target_patents_info,
                temperature=temperature,
            ),
            # フェーズ3: 構成要件レベルの製品特徴評価
            self._evaluate_claim_item_feature_evaluations(
                result=result,
                invention_claims=invention_claims,
                target_patents_info=target_patents_info,
                temperature=temperature,
            ),
            # フェーズ4: 請求項レベルの製品特徴評価
            self._evaluate_feature_evaluations(
                result=result,
                invention_claims=invention_claims,
                temperature=temperature,
            ),
        )

        # エンティティに変換する
        result_entity = NoveltyResultEntity(**result)

        # Google Patents URLを設定する（patent_codeを使用）
        # patent_numberからpatent_codeを逆引き
        patent_code_map = {
            p.get("patent_number"): p.get("patent_code", p.get("patent_number"))
            for p in target_patents_info
        }
        for item in result_entity.items:
            patent_code = patent_code_map.get(item.patent_number, item.patent_number)
            item.google_patents_url = self._generate_google_patents_url(patent_code)

        return result_entity

    def _migrate_cached_data(self, data: dict) -> dict:
        """
        古い形式のキャッシュデータを新しい形式に変換する

        Args:
            data: キャッシュから取得したデータ

        Returns:
            マイグレーション後のデータ
        """
        # claim_number フィールドが欠落している場合は claim_item から自動抽出
        for item in data.get("items", []):
            for table in item.get("comparison_tables", []):
                for detail in table.get("claim_details", []):
                    if "claim_number" not in detail or not detail.get("claim_number"):
                        claim_item = detail.get("claim_item", "")
                        detail["claim_number"] = self._extract_claim_number(claim_item)
                        self._logger.debug(
                            f"マイグレーション: claim_number を補完: "
                            f"claim_item={claim_item} -> claim_number={detail['claim_number']}"
                        )

        return data

    @staticmethod
    def _extract_claim_number(claim_item: str) -> str:
        """
        請求項番号から番号部分を抽出する

        Args:
            claim_item: 請求項番号（例: "請求項1", "1", "Claim 1"）

        Returns:
            番号部分（例: "1"）
        """
        # 数字を抽出する
        match = re.search(r"\d+", claim_item)
        if match:
            return match.group()

        # 数字が見つからない場合は元の文字列を返す
        return claim_item
