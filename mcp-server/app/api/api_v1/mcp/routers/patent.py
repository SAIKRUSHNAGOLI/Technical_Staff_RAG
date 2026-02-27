"""
特許関連ツール用MCPルーター

- claim-extract: 特許請求項抽出
- claim-create: 特許請求項作成
- clearance: 特許クリアランス分析
- whitespace-search: 特許ホワイトスペース / 探索
- whitespace-clearance: 特許ホワイトスペース / クリアランス分析
"""

from fastapi import APIRouter, Depends, status

from app.api.application.presenters import PresenterProtocol
from app.api.application.usecases.mcp.patent import (
    ClaimCreateUsecase,
    ClaimExtractUsecase,
    ClearanceUsecase,
    KeywordClearanceUsecase,
    WhitespaceClearanceUsecase,
    WhitespaceSearchUsecase,
    WhitespaceSearchV2Phase1Usecase,
    WhitespaceSearchV2Phase2Usecase,
)
from app.api.di.mcp.patent import (
    provide_claim_create_presenter,
    provide_claim_create_usecase,
    provide_claim_extract_presenter,
    provide_claim_extract_usecase,
    provide_clearance_presenter,
    provide_clearance_usecase,
    provide_keyword_clearance_presenter,
    provide_keyword_clearance_usecase,
    provide_whitespace_clearance_presenter,
    provide_whitespace_clearance_usecase,
    provide_whitespace_search_presenter,
    provide_whitespace_search_usecase,
    provide_whitespace_search_v2_phase1_presenter,
    provide_whitespace_search_v2_phase1_usecase,
    provide_whitespace_search_v2_phase2_presenter,
    provide_whitespace_search_v2_phase2_usecase,
)
from app.api.presentation.request.mcp.patent import (
    ClaimCreateRequest,
    ClaimExtractRequest,
    ClearanceRequest,
    KeywordClearanceRequest,
    WhitespaceClearanceRequest,
    WhitespaceSearchRequest,
    WhitespaceSearchV2Phase1Request,
    WhitespaceSearchV2Phase2Request,
)
from app.api.presentation.response.mcp.patent import (
    ClaimCreateResponse,
    ClaimExtractResponse,
    ClearanceResponse,
    KeywordClearanceResponse,
    WhitespaceClearanceResponse,
    WhitespaceSearchResponse,
    WhitespaceSearchV2Phase1Response,
    WhitespaceSearchV2Phase2Response,
)

router = APIRouter()


@router.post(
    "/claim-extract",
    operation_id="patent_claim_extract",
    description="PDFファイルから特許のクレーム（請求項）を抽出します。PDFはBase64エンコード文字列として送信してください。",
    summary="特許クレーム抽出ツール",
    response_model=ClaimExtractResponse,
    status_code=status.HTTP_200_OK,
)
async def claim_extract(
    request: ClaimExtractRequest,
    presenter: PresenterProtocol[
        ClaimExtractRequest,
        ClaimExtractResponse,
    ] = Depends(provide_claim_extract_presenter),
    usecase: ClaimExtractUsecase = Depends(provide_claim_extract_usecase),
) -> ClaimExtractResponse:
    """
    特許請求項抽出（MCPツール）

    PDFファイルから特許のクレーム（請求項）を抽出し、構造化されたデータとして返します。

    Args:
        request: リクエストデータ（PDFはBase64エンコード文字列）
        presenter: プレゼンター
        usecase: ユースケース

    Returns:
        抽出された請求項情報

    Note:
        このエンドポイントは /mcp 経由でMCPツールとして利用可能です
        PDFファイルはBase64エンコード文字列として送信してください
    """

    presenter.request = request
    await usecase.execute(presenter)
    return presenter.response


@router.post(
    "/claim-create",
    operation_id="patent_claim_create",
    description="指定された特許番号リストの特許情報を参考に、新しい特許請求項を作成します。",
    summary="特許請求項作成ツール",
    response_model=ClaimCreateResponse,
    status_code=status.HTTP_200_OK,
)
async def claim_create(
    request: ClaimCreateRequest,
    presenter: PresenterProtocol[
        ClaimCreateRequest,
        ClaimCreateResponse,
    ] = Depends(provide_claim_create_presenter),
    usecase: ClaimCreateUsecase = Depends(provide_claim_create_usecase),
) -> ClaimCreateResponse:
    """
    特許請求項作成（MCPツール）

    指定された特許番号リストの特許情報を参考に、新規発明の説明から新しい特許請求項を作成します。

    Args:
        request: リクエストデータ（特許番号リスト、新規発明の説明）
        presenter: プレゼンター
        usecase: ユースケース

    Returns:
        作成された特許請求項情報

    Note:
        このエンドポイントは /mcp 経由でMCPツールとして利用可能です
        参考特許の構造を活用しながら、新規発明の特徴を盛り込んだ請求項を生成します
    """

    presenter.request = request
    await usecase.execute(presenter)
    return presenter.response


@router.post(
    "/clearance",
    operation_id="patent_clearance",
    description="発明製品の請求項と比較対象特許を比較し、一致可能性を分析します。分析結果はJSONサマリー（items/total_patents/high_risk_count）で返却します。",
    summary="特許クリアランス分析ツール",
    response_model=ClearanceResponse,
    status_code=status.HTTP_200_OK,
)
async def clearance(
    request: ClearanceRequest,
    presenter: PresenterProtocol[
        ClearanceRequest,
        ClearanceResponse,
    ] = Depends(provide_clearance_presenter),
    usecase: ClearanceUsecase = Depends(provide_clearance_usecase),
) -> ClearanceResponse:
    """
    特許クリアランス分析（MCPツール）

    発明製品の請求項と比較対象特許を比較し、一致可能性を分析します。
    分析結果は対比表のJSONサマリーとして返却されます。

    Args:
        request: リクエストデータ（発明製品の請求項、対象特許番号リスト）
        presenter: プレゼンター
        usecase: ユースケース

    Returns:
        対比表項目（items）、分析統計情報（total_patents, high_risk_count）

    Note:
        このエンドポイントは /mcp 経由でMCPツールとして利用可能です
        各項目: 特許番号, 特許名, 一致可能性, 要約, Google Patents URL
    """

    presenter.request = request
    await usecase.execute(presenter)
    return presenter.response


@router.post(
    "/keyword-clearance",
    operation_id="patent_keyword_clearance",
    description="キーワードを軸に発明製品と比較対象特許を比較し、一致可能性を分析します。分析結果は対比表（サマリー表）と請求項・構成要件ごとの評価リストで返却します。",
    summary="キーワード特許クリアランス分析ツール",
    response_model=KeywordClearanceResponse,
    status_code=status.HTTP_200_OK,
)
async def keyword_clearance(
    request: KeywordClearanceRequest,
    presenter: PresenterProtocol[
        KeywordClearanceRequest,
        KeywordClearanceResponse,
    ] = Depends(provide_keyword_clearance_presenter),
    usecase: KeywordClearanceUsecase = Depends(provide_keyword_clearance_usecase),
) -> KeywordClearanceResponse:
    """
    キーワード特許クリアランス分析（MCPツール）

    キーワードを軸に発明製品と比較対象特許を比較し、一致可能性を分析します。
    分析結果は対比表（サマリー表）と請求項・構成要件ごとの評価リストとして返却されます。

    Args:
        request: リクエストデータ（キーワード情報、対象特許番号リスト）
        presenter: プレゼンター
        usecase: ユースケース

    Returns:
        対比表（サマリー表）、請求項・構成要件ごとの評価リスト、統計情報

    Note:
        このエンドポイントは /mcp 経由でMCPツールとして利用可能です
        キーワードが一切含まれない場合は × として判定されます
        キーワードが含まれる場合は、キーワードを軸に特許クリアランスを実行します
    """

    presenter.request = request
    await usecase.execute(presenter)
    return presenter.response


@router.post(
    "/whitespace-search",
    operation_id="whitespace_search",
    description="仮請求項を元に、類似度の高い特許を上位1000件まで抽出します。",
    summary="特許ホワイトスペース / 探索ツール",
    response_model=WhitespaceSearchResponse,
    status_code=status.HTTP_200_OK,
)
async def whitespace_search(
    request: WhitespaceSearchRequest,
    presenter: PresenterProtocol[
        WhitespaceSearchRequest,
        WhitespaceSearchResponse,
    ] = Depends(provide_whitespace_search_presenter),
    usecase: WhitespaceSearchUsecase = Depends(provide_whitespace_search_usecase),
) -> WhitespaceSearchResponse:
    """
    特許ホワイトスペース / 探索（MCPツール）

    申請予定の特許の仮請求項を元に、類似度の高い特許を検索します。

    Args:
        request: リクエストデータ（仮請求項リスト、取得件数）
        presenter: プレゼンター
        usecase: ユースケース

    Returns:
        類似特許リスト（特許番号、タイトル、要約、請求項、類似度スコア）
        類似度スコアは0.0-1.0の範囲で、1.0が最も類似

    Note:
        このエンドポイントは /mcp 経由でMCPツールとして利用可能です
        複数の仮請求項を結合して1つのクエリとして処理します

        再ランキング（デフォルト有効）:
        - LLMで上位候補を再評価し、精度を大幅向上
        - 処理時間: 10-30秒程度（候補数による）
        - 高速化したい場合は enable_reranking=false を指定
    """

    presenter.request = request
    await usecase.execute(presenter)
    return presenter.response


@router.post(
    "/whitespace-clearance",
    operation_id="whitespace_clearance",
    description="ホワイトスペース探索で確定した仮請求項と比較対象特許を比較し、一致可能性を分析します。",
    summary="ホワイトスペース / クリアランス分析ツール",
    response_model=WhitespaceClearanceResponse,
    status_code=status.HTTP_200_OK,
)
async def whitespace_clearance(
    request: WhitespaceClearanceRequest,
    presenter: PresenterProtocol[
        WhitespaceClearanceRequest,
        WhitespaceClearanceResponse,
    ] = Depends(provide_whitespace_clearance_presenter),
    usecase: WhitespaceClearanceUsecase = Depends(provide_whitespace_clearance_usecase),
) -> WhitespaceClearanceResponse:
    """
    ホワイトスペースクリアランス分析（MCPツール）

    ホワイトスペース探索で確定した仮請求項と比較対象特許を比較し、一致可能性を分析します。
    分析結果は対比表のJSONサマリーとして返却されます。

    Args:
        request: リクエストデータ（仮請求項リスト、対象特許番号リスト）
        presenter: プレゼンター
        usecase: ユースケース

    Returns:
        対比表項目（items）、分析統計情報（total_patents, high_risk_count）

    Note:
        このエンドポイントは /mcp 経由でMCPツールとして利用可能です
        ホワイトスペース探索で類似度を確認しながら調整した仮請求項に対して、
        クリアランス分析を実行する用途を想定しています。

        ワークフロー:
        1. whitespace_search で類似特許を探索
        2. 類似度を確認しながら仮請求項を調整・確定
        3. whitespace_clearance で確定した仮請求項のクリアランス分析を実行
    """

    presenter.request = request
    await usecase.execute(presenter)
    return presenter.response


@router.post(
    "/whitespace-search-v2-phase1",
    operation_id="whitespace_search_v2_phase1",
    description="仮請求項を構成要件に分解し、類似特許に対して構成要件ごとの ○/△/× 判定と記載場所を抽出します（Ver.2 Phase 1）。",
    summary="特許ホワイトスペース探索 Ver.2 - Phase 1",
    response_model=WhitespaceSearchV2Phase1Response,
    status_code=status.HTTP_200_OK,
)
async def whitespace_search_v2_phase1(
    request: WhitespaceSearchV2Phase1Request,
    presenter: PresenterProtocol[
        WhitespaceSearchV2Phase1Request,
        WhitespaceSearchV2Phase1Response,
    ] = Depends(provide_whitespace_search_v2_phase1_presenter),
    usecase: WhitespaceSearchV2Phase1Usecase = Depends(
        provide_whitespace_search_v2_phase1_usecase
    ),
) -> WhitespaceSearchV2Phase1Response:
    """
    特許ホワイトスペース探索 Ver.2 - Phase 1（MCPツール）

    仮請求項を構成要件に分解し、類似特許に対して構成要件ごとの ○/△/× 判定と記載場所を抽出します。

    Args:
        request: リクエストデータ（仮請求項リスト、取得件数）
        presenter: プレゼンター
        usecase: ユースケース

    Returns:
        比較表データ（仮請求項の構成要件分解、各特許の判定結果、記載場所）

    Note:
        このエンドポイントは /mcp 経由でMCPツールとして利用可能です
        Phase 1では、構成要件分解、判定、記載場所の抽出までを実行します
    """

    presenter.request = request
    await usecase.execute(presenter)
    return presenter.response


@router.post(
    "/whitespace-search-v2-phase2",
    operation_id="whitespace_search_v2_phase2",
    description="Step1の結果を活用して、スコア(%)と根拠を追加します（Ver.2 Phase 2）。",
    summary="特許ホワイトスペース探索 Ver.2 - Phase 2",
    response_model=WhitespaceSearchV2Phase2Response,
    status_code=status.HTTP_200_OK,
)
async def whitespace_search_v2_phase2(
    request: WhitespaceSearchV2Phase2Request,
    presenter: PresenterProtocol[
        WhitespaceSearchV2Phase2Request,
        WhitespaceSearchV2Phase2Response,
    ] = Depends(provide_whitespace_search_v2_phase2_presenter),
    usecase: WhitespaceSearchV2Phase2Usecase = Depends(
        provide_whitespace_search_v2_phase2_usecase
    ),
) -> WhitespaceSearchV2Phase2Response:
    """
    特許ホワイトスペース探索 Ver.2 - Phase 2（MCPツール）

    Step1の結果を活用して、スコア(%)と根拠を追加します。

    Args:
        request: リクエストデータ（仮請求項リスト、対象特許番号リスト、Step1の比較表結果）
        presenter: プレゼンター
        usecase: ユースケース

    Returns:
        詳細比較表データ（スコア(%)と根拠を含む）

    Note:
        このエンドポイントは /mcp 経由でMCPツールとして利用可能です
        Phase 2では、Step1の結果を基にスコア(%)と根拠を追加します
        対象特許番号リストは最大20件までです
    """

    presenter.request = request
    await usecase.execute(presenter)
    return presenter.response
