"""add_file_format_to_source_type

Revision ID: 63fc2cfc2b3b
Revises: 1fea21e5ad8c
Create Date: 2025-11-11 06:07:45.517843

"""

from typing import Sequence, Union

import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM

from alembic import op
from app.enums import SourceType

# revision identifiers, used by Alembic.
revision: str = "63fc2cfc2b3b"
down_revision: Union[str, None] = "1fea21e5ad8c"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# 旧SourceType（マイグレーション前の値）
old_source_type_enum = PG_ENUM(
    "local",
    "gcs",
    name="sourcetype",
    create_type=False,
)


def upgrade() -> None:
    """
    SourceTypeにファイル形式を追加する

    変更内容:
    - local → local_pdf
    - gcs → gcs_pdf
    - azure_blob → azure_blob_xml（新規追加）
    """

    # 1. 一時的なVARCHAR型に変換（カラムの使用を解除）
    op.alter_column(
        "patent_import_histories",
        "source_type",
        type_=sa.VARCHAR(50),
        existing_type=old_source_type_enum,
    )

    # 2. 既存データを新しい値に更新
    op.execute(
        """
        UPDATE patent_import_histories
        SET source_type = 'local_pdf'
        WHERE source_type = 'local'
        """
    )
    op.execute(
        """
        UPDATE patent_import_histories
        SET source_type = 'gcs_pdf'
        WHERE source_type = 'gcs'
        """
    )

    # 3. 古いENUM型を削除（既存パターンを使用）
    old_source_type_enum.drop(op.get_bind(), checkfirst=True)

    # 4. 新しいENUM型を作成
    new_source_type_enum = SourceType.sa_enum_type()
    new_source_type_enum.create(op.get_bind(), checkfirst=True)

    # 5. カラムを新しいENUM型に変換
    op.alter_column(
        "patent_import_histories",
        "source_type",
        type_=new_source_type_enum,
        existing_type=sa.VARCHAR(50),
        postgresql_using="source_type::sourcetype",
    )


def downgrade() -> None:
    """
    SourceTypeを元の形式に戻す

    ロールバック内容:
    - local_pdf → local
    - gcs_pdf → gcs
    - azure_blob_xml → 削除（元々存在しない）
    """

    # 1. 一時的なVARCHAR型に変換（カラムの使用を解除）
    new_source_type_enum = SourceType.sa_enum_type()
    op.alter_column(
        "patent_import_histories",
        "source_type",
        type_=sa.VARCHAR(50),
        existing_type=new_source_type_enum,
    )

    # 2. データを古い値に戻す
    op.execute(
        """
        UPDATE patent_import_histories
        SET source_type = 'local'
        WHERE source_type = 'local_pdf'
        """
    )
    op.execute(
        """
        UPDATE patent_import_histories
        SET source_type = 'gcs'
        WHERE source_type = 'gcs_pdf'
        """
    )

    # azure_blob_xmlのデータが存在する場合は削除（元々存在しない値のため）
    op.execute(
        """
        DELETE FROM patent_import_histories
        WHERE source_type = 'azure_blob_xml'
        """
    )

    # 3. 新しいENUM型を削除（既存パターンを使用）
    new_source_type_enum.drop(op.get_bind(), checkfirst=True)

    # 4. 元のENUM型を再作成
    old_source_type_enum.create(op.get_bind(), checkfirst=True)

    # 5. カラムをENUM型に戻す
    op.alter_column(
        "patent_import_histories",
        "source_type",
        type_=old_source_type_enum,
        existing_type=sa.VARCHAR(50),
        postgresql_using="source_type::sourcetype",
    )
