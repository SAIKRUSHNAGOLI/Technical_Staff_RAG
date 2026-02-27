"""add_indexes_to_patent_import_histories

Revision ID: 104dfd5f808f
Revises: a1d0f6b9988f
Create Date: 2025-11-11 08:28:17.646579

"""

from typing import Sequence, Union

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "104dfd5f808f"
down_revision: Union[str, None] = "a1d0f6b9988f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """
    特許インポート履歴テーブルにパフォーマンス最適化用のインデックスを追加する

    インデックス:
    1. idx_patent_import_histories_source_type_status:
       - source_typeとstatusのコンポジットインデックス
       - 差分インポート時の処理済みファイル検索を高速化

    2. idx_patent_import_histories_source_path:
       - source_pathのインデックス
       - 特定ファイルの処理履歴検索を高速化

    3. idx_patent_import_histories_created_at:
       - created_atのインデックス
       - 時系列での検索・集計を高速化
    """

    # 1. source_type + status のコンポジットインデックス
    op.create_index(
        "idx_patent_import_histories_source_type_status",
        "patent_import_histories",
        ["source_type", "status"],
        unique=False,
    )

    # 2. source_path のインデックス
    op.create_index(
        "idx_patent_import_histories_source_path",
        "patent_import_histories",
        ["source_path"],
        unique=False,
    )

    # 3. created_at のインデックス（データパージ用）
    op.create_index(
        "idx_patent_import_histories_created_at",
        "patent_import_histories",
        ["created_at"],
        unique=False,
    )


def downgrade() -> None:
    op.drop_index(
        "idx_patent_import_histories_created_at",
        table_name="patent_import_histories",
    )
    op.drop_index(
        "idx_patent_import_histories_source_path",
        table_name="patent_import_histories",
    )
    op.drop_index(
        "idx_patent_import_histories_source_type_status",
        table_name="patent_import_histories",
    )
