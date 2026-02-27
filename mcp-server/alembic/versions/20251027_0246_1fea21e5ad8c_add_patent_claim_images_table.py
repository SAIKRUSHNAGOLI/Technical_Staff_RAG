"""add_patent_claim_images_table

Revision ID: 1fea21e5ad8c
Revises: e318dcbdd5bc
Create Date: 2025-10-27 02:46:34.850999

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "1fea21e5ad8c"
down_revision: Union[str, None] = "e318dcbdd5bc"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 特許請求項画像テーブルを作成する
    op.create_table(
        "patent_claim_images",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("patent_id", sa.Integer(), nullable=False, comment="特許ID"),
        sa.Column("claim_id", sa.Integer(), nullable=True, comment="請求項ID"),
        sa.Column(
            "claim_item_id", sa.Integer(), nullable=True, comment="請求項構成要素ID"
        ),
        sa.Column("image_data", sa.LargeBinary(), nullable=False, comment="画像データ"),
        sa.Column(
            "image_format",
            sa.String(length=10),
            nullable=False,
            comment="画像形式（png, jpeg等）",
        ),
        sa.Column("page_number", sa.Integer(), nullable=False, comment="ページ番号"),
        sa.Column("position_x", sa.Float(), nullable=False, comment="X座標"),
        sa.Column("position_y", sa.Float(), nullable=False, comment="Y座標"),
        sa.Column("width", sa.Float(), nullable=False, comment="画像幅（ピクセル）"),
        sa.Column("height", sa.Float(), nullable=False, comment="画像高さ（ピクセル）"),
        sa.Column(
            "reference_tag",
            sa.String(length=50),
            nullable=True,
            comment="参照タグ（[化1]等）",
        ),
        sa.Column(
            "created_at",
            sa.DateTime(),
            server_default=sa.text("now()"),
            nullable=False,
            comment="作成日時",
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(),
            server_default=sa.text("now()"),
            nullable=False,
            comment="更新日時",
        ),
        sa.Column(
            "deleted_at", sa.DateTime(), nullable=True, comment="削除日時（論理削除）"
        ),
        sa.ForeignKeyConstraint(
            ["patent_id"],
            ["patents.id"],
            name=op.f("fk_patent_claim_images_patent_id_patents"),
        ),
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["patent_claims.id"],
            name=op.f("fk_patent_claim_images_claim_id_patent_claims"),
        ),
        sa.ForeignKeyConstraint(
            ["claim_item_id"],
            ["patent_claim_items.id"],
            name=op.f("fk_patent_claim_images_claim_item_id_patent_claim_items"),
        ),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_patent_claim_images")),
    )

    # インデックスを作成
    op.create_index(
        op.f("ix_patent_claim_images_id"),
        "patent_claim_images",
        ["id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_patent_claim_images_patent_id"),
        "patent_claim_images",
        ["patent_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_patent_claim_images_claim_id"),
        "patent_claim_images",
        ["claim_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_patent_claim_images_reference_tag"),
        "patent_claim_images",
        ["reference_tag"],
        unique=False,
    )
    op.create_index(
        op.f("ix_patent_claim_images_deleted_at"),
        "patent_claim_images",
        ["deleted_at"],
        unique=False,
    )


def downgrade() -> None:
    # インデックスを削除
    op.drop_index(
        op.f("ix_patent_claim_images_deleted_at"), table_name="patent_claim_images"
    )
    op.drop_index(
        op.f("ix_patent_claim_images_reference_tag"), table_name="patent_claim_images"
    )
    op.drop_index(
        op.f("ix_patent_claim_images_claim_id"), table_name="patent_claim_images"
    )
    op.drop_index(
        op.f("ix_patent_claim_images_patent_id"), table_name="patent_claim_images"
    )
    op.drop_index(op.f("ix_patent_claim_images_id"), table_name="patent_claim_images")

    # テーブルを削除
    op.drop_table("patent_claim_images")
