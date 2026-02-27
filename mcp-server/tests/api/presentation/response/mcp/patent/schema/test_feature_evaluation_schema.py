import pytest
from pydantic import ValidationError

from app.api.presentation.response.mcp.patent.schema import FeatureEvaluationSchema


class TestFeatureEvaluationSchema:
    """
    テストクラス（製品特徴評価スキーマ）

    テスト内容:
    - スキーマのバリデーションが正しく動作するか
    - 必須フィールドが正しく検証されるか
    - デフォルト値が正しく設定されるか
    """

    def test_valid_schema(self) -> None:
        """
        正常系-有効なスキーマ

        Verifies that:
            - すべての必須フィールドを含むデータが正しく検証されること
        """

        data = {
            "category": "分子構造",
            "evaluation_points": [
                "芳香族ジアミン（p-フェニレンジアミン）を主骨格とする",
                "ビフェニル型テトラカルボン酸二無水物（BPDA）を使用",
            ],
            "match_score": 85,
            "rationale": "開発製品と特許の分子構造が高度に一致している",
        }

        schema = FeatureEvaluationSchema(**data)

        assert schema.category == "分子構造"
        assert len(schema.evaluation_points) == 2
        assert schema.match_score == 85
        assert schema.rationale == "開発製品と特許の分子構造が高度に一致している"

    def test_default_evaluation_points(self) -> None:
        """
        正常系-evaluation_pointsのデフォルト値

        Verifies that:
            - evaluation_pointsが省略された場合、空リストになること
        """

        data = {
            "category": "その他",
            "match_score": 50,
            "rationale": "該当なし",
        }

        schema = FeatureEvaluationSchema(**data)

        assert schema.evaluation_points == []

    def test_match_score_range_valid(self) -> None:
        """
        正常系-match_scoreの範囲（有効値）

        Verifies that:
            - 0-100の範囲内のmatch_scoreが受け入れられること
        """

        # 最小値
        schema_min = FeatureEvaluationSchema(
            category="test",
            match_score=0,
            rationale="test",
        )
        assert schema_min.match_score == 0

        # 最大値
        schema_max = FeatureEvaluationSchema(
            category="test",
            match_score=100,
            rationale="test",
        )
        assert schema_max.match_score == 100

        # 中間値
        schema_mid = FeatureEvaluationSchema(
            category="test",
            match_score=50,
            rationale="test",
        )
        assert schema_mid.match_score == 50

    def test_match_score_range_invalid(self) -> None:
        """
        異常系-match_scoreの範囲（無効値）

        Verifies that:
            - 0未満のmatch_scoreが拒否されること
            - 100超のmatch_scoreが拒否されること
        """

        # 0未満
        with pytest.raises(ValidationError) as exc_info:
            FeatureEvaluationSchema(
                category="test",
                match_score=-1,
                rationale="test",
            )
        assert "match_score" in str(exc_info.value)

        # 100超
        with pytest.raises(ValidationError) as exc_info:
            FeatureEvaluationSchema(
                category="test",
                match_score=101,
                rationale="test",
            )
        assert "match_score" in str(exc_info.value)

    def test_missing_required_fields(self) -> None:
        """
        異常系-必須フィールドの欠落

        Verifies that:
            - 必須フィールドが欠落している場合、ValidationErrorが発生すること
        """

        # categoryの欠落
        with pytest.raises(ValidationError) as exc_info:
            FeatureEvaluationSchema(
                match_score=85,
                rationale="test",
            )
        assert "category" in str(exc_info.value)

        # match_scoreの欠落
        with pytest.raises(ValidationError) as exc_info:
            FeatureEvaluationSchema(
                category="test",
                rationale="test",
            )
        assert "match_score" in str(exc_info.value)

        # rationaleの欠落
        with pytest.raises(ValidationError) as exc_info:
            FeatureEvaluationSchema(
                category="test",
                match_score=85,
            )
        assert "rationale" in str(exc_info.value)

    def test_empty_evaluation_points(self) -> None:
        """
        正常系-空のevaluation_points

        Verifies that:
            - evaluation_pointsが空リストでも有効であること
        """

        data = {
            "category": "その他",
            "evaluation_points": [],
            "match_score": 0,
            "rationale": "該当する評価ポイントなし",
        }

        schema = FeatureEvaluationSchema(**data)

        assert schema.evaluation_points == []

    def test_multiple_evaluation_points(self) -> None:
        """
        正常系-複数のevaluation_points

        Verifies that:
            - 複数の評価ポイントが正しく保持されること
        """

        points = [
            "固形分 35 wt%",
            "NMP/GBL混合溶媒（NMP:GBL=7:3）",
            "光酸発生剤（トリフェニルスルホニウム...） 2 wt%",
        ]

        data = {
            "category": "組成",
            "evaluation_points": points,
            "match_score": 70,
            "rationale": "組成比率が部分的に一致",
        }

        schema = FeatureEvaluationSchema(**data)

        assert len(schema.evaluation_points) == 3
        assert schema.evaluation_points == points

    def test_schema_dict_conversion(self) -> None:
        """
        正常系-辞書への変換

        Verifies that:
            - スキーマが辞書形式に変換できること
        """

        data = {
            "category": "物性・特性",
            "evaluation_points": ["Tg：280 ℃", "CTE：25 ppm/K"],
            "match_score": 95,
            "rationale": "物性値が一致",
        }

        schema = FeatureEvaluationSchema(**data)
        schema_dict = schema.model_dump()

        assert schema_dict["category"] == "物性・特性"
        assert len(schema_dict["evaluation_points"]) == 2
        assert schema_dict["match_score"] == 95
        assert schema_dict["rationale"] == "物性値が一致"
