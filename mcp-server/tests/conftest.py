"""
テスト用の共通fixture

全テストで使用する共通のfixtureを定義します。
"""

from io import BytesIO

import pytest


@pytest.fixture
def sample_pdf_binary() -> bytes:
    """
    サンプルPDFのバイナリデータ

    特許文書風のテキストを含むPDFを生成します。
    """
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfbase import pdfmetrics
        from reportlab.pdfbase.ttfonts import TTFont
        from reportlab.pdfgen import canvas
    except ImportError:
        pytest.skip("reportlab is not installed (optional dev dependency)")

    # 日本語フォントの登録（IPAフォントを使用）
    # 注: 実際の環境では適切な日本語フォントが必要です
    try:
        # Dockerコンテナ内のフォントパスを試す
        pdfmetrics.registerFont(
            TTFont("Japanese", "/usr/share/fonts/truetype/fonts-japanese-gothic.ttf")
        )
        font_name = "Japanese"
    except Exception:
        # フォントが見つからない場合はHelveticaを使用（英語のみ）
        font_name = "Helvetica"

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4

    # 特許文書風のコンテンツを作成
    y_position = height - 50

    # タイトル
    pdf.setFont(font_name, 16)
    pdf.drawString(50, y_position, "Patent Document Sample")
    y_position -= 30

    pdf.setFont(font_name, 10)
    pdf.drawString(50, y_position, "Patent Number: JP-2024-123456")
    y_position -= 20
    pdf.drawString(50, y_position, "Title: Advanced Data Processing System")
    y_position -= 40

    # 請求項
    pdf.setFont(font_name, 12)
    pdf.drawString(50, y_position, "[Claims]")
    y_position -= 25

    pdf.setFont(font_name, 10)
    claims_text = [
        "Claim 1: A data processing system comprising:",
        "  (1) A data input unit for receiving data input from users,",
        "      supporting multiple formats including CSV, Excel, and JSON;",
        "",
        "  (2) A data processing unit for analyzing input data and",
        "      classifying it using machine learning models,",
        "      wherein the machine learning models are based on neural networks;",
        "",
        "  (3) A data output unit for graphically displaying processing results",
        "      on an interactive dashboard with real-time updates.",
        "",
        "Claim 2: The system of claim 1, wherein the data input unit",
        "         supports batch processing of multiple files.",
        "",
        "Claim 3: The system of claim 1, wherein the machine learning models",
        "         are trained using TensorFlow framework.",
    ]

    for line in claims_text:
        if y_position < 100:  # 改ページ
            pdf.showPage()
            pdf.setFont(font_name, 10)
            y_position = height - 50
        pdf.drawString(70, y_position, line)
        y_position -= 15

    # 詳細な説明
    y_position -= 20
    pdf.setFont(font_name, 12)
    pdf.drawString(50, y_position, "[Detailed Description]")
    y_position -= 25

    pdf.setFont(font_name, 10)
    description_text = [
        "The present invention relates to a data processing system that",
        "efficiently handles various types of data input and provides",
        "intelligent analysis using artificial intelligence.",
        "",
        "Component 1: Data Input Unit (Reference numbers: 10, 11, 12)",
        "  This component receives data from various sources and formats.",
        "  It includes parsers for CSV, Excel, JSON, and XML formats.",
        "",
        "Component 2: Data Processing Unit (Reference numbers: 20, 21, 22, 23)",
        "  This component analyzes the input data using machine learning.",
        "  The ML engine is based on TensorFlow and includes pre-trained models",
        "  for classification, regression, and clustering tasks.",
        "",
        "Component 3: Data Output Unit (Reference numbers: 30, 31, 32)",
        "  This component visualizes the results using interactive charts.",
        "  It supports real-time updates and responsive design.",
    ]

    for line in description_text:
        if y_position < 100:  # 改ページ
            pdf.showPage()
            pdf.setFont(font_name, 10)
            y_position = height - 50
        pdf.drawString(70, y_position, line)
        y_position -= 15

    pdf.save()
    buffer.seek(0)
    return buffer.getvalue()
