"""add_patent_tables

Revision ID: 550bff1d1341
Revises:
Create Date: 2025-10-21 19:29:38.846084

"""

from typing import Sequence, Union

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "550bff1d1341"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 特許テーブル
    op.create_table(
        "patents",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column(
            "patent_code",
            sa.String(length=50),
            nullable=False,
            comment="特許コード",
        ),
        sa.Column(
            "patent_number",
            sa.String(length=50),
            nullable=False,
            comment="特許番号",
        ),
        sa.Column(
            "kind_code", sa.String(length=10), nullable=True, comment="公報種別コード"
        ),
        sa.Column("title", sa.String(length=500), nullable=False, comment="発明の名称"),
        sa.Column("summary", sa.Text(), nullable=True, comment="全体の概要"),
        sa.Column("application_date", sa.Date(), nullable=True, comment="出願日"),
        sa.Column("publication_date", sa.Date(), nullable=True, comment="公開日"),
        sa.Column("registration_date", sa.Date(), nullable=True, comment="登録日"),
        sa.Column("applicant", sa.String(length=500), nullable=True, comment="出願人"),
        sa.Column("inventor", sa.String(length=500), nullable=True, comment="発明者"),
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
    )
    op.create_index(op.f("ix_patents_id"), "patents", ["id"], unique=False)
    op.create_index(
        op.f("ix_patents_patent_code"), "patents", ["patent_code"], unique=True
    )
    op.create_index(
        op.f("ix_patents_patent_number"), "patents", ["patent_number"], unique=False
    )
    op.create_index(
        op.f("ix_patents_deleted_at"), "patents", ["deleted_at"], unique=False
    )

    # 特許請求項テーブル
    op.create_table(
        "patent_claims",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("patent_id", sa.Integer(), nullable=False, comment="特許ID"),
        sa.Column(
            "claim_number", sa.String(length=20), nullable=False, comment="請求項番号"
        ),
        sa.Column("claim_text", sa.Text(), nullable=False, comment="請求項全文"),
        sa.Column(
            "claim_type",
            sa.Enum("independent", "dependent", name="claimtype"),
            nullable=False,
            comment="請求項種別",
        ),
        sa.Column(
            "dependent_claim_numbers",
            sa.ARRAY(sa.String()),
            nullable=True,
            comment="従属元請求項番号リスト",
        ),
        sa.Column("summary", sa.Text(), nullable=True, comment="請求項概要"),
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
        sa.ForeignKeyConstraint(
            ["patent_id"],
            ["patents.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_patent_claims_id"), "patent_claims", ["id"], unique=False)
    op.create_index(
        op.f("ix_patent_claims_patent_id"),
        "patent_claims",
        ["patent_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_patent_claims_deleted_at"),
        "patent_claims",
        ["deleted_at"],
        unique=False,
    )

    # 特許請求項項目テーブル
    op.create_table(
        "patent_claim_items",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("claim_id", sa.Integer(), nullable=False, comment="請求項ID"),
        sa.Column(
            "item_number",
            sa.String(length=20),
            nullable=False,
            comment="構成要素番号",
        ),
        sa.Column("description", sa.Text(), nullable=False, comment="構成要素の説明"),
        sa.Column(
            "reference_numbers",
            sa.ARRAY(sa.String()),
            nullable=True,
            comment="参照符号のリスト",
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
        sa.ForeignKeyConstraint(
            ["claim_id"],
            ["patent_claims.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_patent_claim_items_id"),
        "patent_claim_items",
        ["id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_patent_claim_items_claim_id"),
        "patent_claim_items",
        ["claim_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_patent_claim_items_deleted_at"),
        "patent_claim_items",
        ["deleted_at"],
        unique=False,
    )


def downgrade() -> None:
    # テーブルの削除（逆順）
    op.drop_index(
        op.f("ix_patent_claim_items_deleted_at"),
        table_name="patent_claim_items",
    )
    op.drop_index(
        op.f("ix_patent_claim_items_claim_id"),
        table_name="patent_claim_items",
    )
    op.drop_index(op.f("ix_patent_claim_items_id"), table_name="patent_claim_items")
    op.drop_table("patent_claim_items")

    op.drop_index(op.f("ix_patent_claims_deleted_at"), table_name="patent_claims")
    op.drop_index(op.f("ix_patent_claims_patent_id"), table_name="patent_claims")
    op.drop_index(op.f("ix_patent_claims_id"), table_name="patent_claims")
    op.drop_table("patent_claims")

    op.drop_index(op.f("ix_patents_deleted_at"), table_name="patents")
    op.drop_index(op.f("ix_patents_patent_number"), table_name="patents")
    op.drop_index(op.f("ix_patents_patent_code"), table_name="patents")
    op.drop_index(op.f("ix_patents_id"), table_name="patents")
    op.drop_table("patents")

    # Enumの削除
    sa.Enum(name="claimtype").drop(op.get_bind())
