"""create_patent_import_histories_table

Revision ID: e318dcbdd5bc
Revises: 99c734664219
Create Date: 2025-10-23 06:57:47.433873

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op
from app.enums import ExtractionMethod, ExtractionMode, ImportStatus, SourceType

# revision identifiers, used by Alembic.
revision: str = "e318dcbdd5bc"
down_revision: Union[str, None] = "550bff1d1341"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# Enum型オブジェクトを取得
source_type_enum = SourceType.sa_enum_type()
extraction_mode_enum = ExtractionMode.sa_enum_type()
extraction_method_enum = ExtractionMethod.sa_enum_type()
import_status_enum = ImportStatus.sa_enum_type()


def upgrade() -> None:
    # Enum型を作成
    source_type_enum.create(op.get_bind(), checkfirst=True)
    extraction_mode_enum.create(op.get_bind(), checkfirst=True)
    extraction_method_enum.create(op.get_bind(), checkfirst=True)
    import_status_enum.create(op.get_bind(), checkfirst=True)

    # 特許インポート履歴テーブル
    op.create_table(
        "patent_import_histories",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "patent_id",
            sa.Integer(),
            nullable=True,
            comment="特許ID（成功時のみ）",
        ),
        sa.Column(
            "patent_number",
            sa.String(length=50),
            nullable=False,
            comment="特許番号",
        ),
        sa.Column(
            "source_type",
            source_type_enum,
            nullable=False,
            comment="ソースタイプ（local/gcs）",
        ),
        sa.Column(
            "source_path",
            sa.String(length=1000),
            nullable=False,
            comment="ソースパス（ローカルパスまたはGCS blob名）",
        ),
        sa.Column(
            "extraction_mode",
            extraction_mode_enum,
            nullable=False,
            comment="抽出モード（text/vision）",
        ),
        sa.Column(
            "extraction_method",
            extraction_method_enum,
            nullable=True,
            comment="実際の抽出方法（text_embedded/ocr/vision_api）",
        ),
        sa.Column(
            "temperature",
            sa.Float(),
            nullable=False,
            comment="温度パラメータ（0.0-2.0）",
        ),
        sa.Column(
            "status",
            import_status_enum,
            nullable=False,
            comment="処理ステータス（success/error/skipped）",
        ),
        sa.Column(
            "is_overwrite",
            sa.Boolean(),
            nullable=False,
            server_default=sa.false(),
            comment="上書きフラグ（False=新規登録、True=上書き）",
        ),
        sa.Column(
            "error_message",
            sa.Text(),
            nullable=True,
            comment="エラーメッセージ",
        ),
        sa.Column(
            "pdf_size_bytes",
            sa.Integer(),
            nullable=True,
            comment="PDFファイルサイズ（Bytes）",
        ),
        sa.Column(
            "started_at",
            sa.DateTime(timezone=True),
            nullable=False,
            comment="処理開始時刻",
        ),
        sa.Column(
            "completed_at",
            sa.DateTime(timezone=True),
            nullable=True,
            comment="処理完了時刻",
        ),
        sa.Column(
            "processing_time_seconds",
            sa.Float(),
            nullable=True,
            comment="処理時間（秒）",
        ),
        sa.Column(
            "claims_count",
            sa.Integer(),
            nullable=True,
            comment="抽出された請求項数",
        ),
        sa.Column(
            "claim_items_count",
            sa.Integer(),
            nullable=True,
            comment="抽出された構成要素数",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("deleted_at", sa.TIMESTAMP(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(
            ["patent_id"],
            ["patents.id"],
        ),
    )
    op.create_index(
        op.f("ix_patent_import_histories_id"),
        "patent_import_histories",
        ["id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_patent_import_histories_patent_id"),
        "patent_import_histories",
        ["patent_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_patent_import_histories_patent_number"),
        "patent_import_histories",
        ["patent_number"],
        unique=False,
    )
    op.create_index(
        op.f("ix_patent_import_histories_source_type"),
        "patent_import_histories",
        ["source_type"],
        unique=False,
    )
    op.create_index(
        op.f("ix_patent_import_histories_extraction_mode"),
        "patent_import_histories",
        ["extraction_mode"],
        unique=False,
    )
    op.create_index(
        op.f("ix_patent_import_histories_extraction_method"),
        "patent_import_histories",
        ["extraction_method"],
        unique=False,
    )
    op.create_index(
        op.f("ix_patent_import_histories_status"),
        "patent_import_histories",
        ["status"],
        unique=False,
    )
    op.create_index(
        op.f("ix_patent_import_histories_deleted_at"),
        "patent_import_histories",
        ["deleted_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        op.f("ix_patent_import_histories_deleted_at"),
        table_name="patent_import_histories",
    )
    op.drop_index(
        op.f("ix_patent_import_histories_status"),
        table_name="patent_import_histories",
    )
    op.drop_index(
        op.f("ix_patent_import_histories_extraction_method"),
        table_name="patent_import_histories",
    )
    op.drop_index(
        op.f("ix_patent_import_histories_extraction_mode"),
        table_name="patent_import_histories",
    )
    op.drop_index(
        op.f("ix_patent_import_histories_source_type"),
        table_name="patent_import_histories",
    )
    op.drop_index(
        op.f("ix_patent_import_histories_patent_number"),
        table_name="patent_import_histories",
    )
    op.drop_index(
        op.f("ix_patent_import_histories_patent_id"),
        table_name="patent_import_histories",
    )
    op.drop_index(
        op.f("ix_patent_import_histories_id"), table_name="patent_import_histories"
    )
    op.drop_table("patent_import_histories")

    # Enum型を削除
    import_status_enum.drop(op.get_bind(), checkfirst=True)
    extraction_method_enum.drop(op.get_bind(), checkfirst=True)
    extraction_mode_enum.drop(op.get_bind(), checkfirst=True)
    source_type_enum.drop(op.get_bind(), checkfirst=True)
