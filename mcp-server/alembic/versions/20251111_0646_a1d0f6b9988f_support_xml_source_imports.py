"""support_xml_source_imports

Revision ID: a1d0f6b9988f
Revises: 63fc2cfc2b3b
Create Date: 2025-11-11 06:46:37.064544

"""

from typing import Sequence, Union

from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a1d0f6b9988f"
down_revision: Union[str, None] = "63fc2cfc2b3b"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# ExtractionMode ENUM型の定義
extraction_mode_enum = PG_ENUM(
    "text",
    "vision",
    name="extractionmode",
    create_type=False,
)


def upgrade() -> None:
    """
    XMLソースインポートをサポート

    変更内容:
    - extraction_mode カラムを Nullable に変更
      （XMLの場合は抽出モードが不要なため）
    """

    # extraction_mode カラムを Nullable に変更
    op.alter_column(
        "patent_import_histories",
        "extraction_mode",
        existing_type=extraction_mode_enum,
        nullable=True,
    )


def downgrade() -> None:
    """
    ロールバック

    変更内容:
    - extraction_mode カラムを NOT NULL に戻す
    - extraction_mode が NULL のレコードを削除

    警告: XMLソースのインポート履歴データ（extraction_mode IS NULL）は削除されます。
    """

    # extraction_mode が NULL のレコードを削除（XMLソースのデータ）
    op.execute(
        """
        DELETE FROM patent_import_histories
        WHERE extraction_mode IS NULL
        """
    )

    # extraction_mode カラムを NOT NULL に戻す
    op.alter_column(
        "patent_import_histories",
        "extraction_mode",
        existing_type=extraction_mode_enum,
        nullable=False,
    )
