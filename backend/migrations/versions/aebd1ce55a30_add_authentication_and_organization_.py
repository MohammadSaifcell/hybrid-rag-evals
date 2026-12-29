"""Add authentication and organization models safely.

Revision ID: aebd1ce55a30
Revises: fa2b127c4b7c
"""

from alembic import op
import sqlalchemy as sa


revision = "aebd1ce55a30"
down_revision = "fa2b127c4b7c"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 1. Create organizations
    op.create_table(
        "organizations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(200), nullable=False),
        sa.Column("slug", sa.String(100), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_organizations_slug", "organizations", ["slug"], unique=True
    )

    # 2. Create users
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("email", sa.String(255), nullable=False),
        sa.Column("full_name", sa.String(150), nullable=False),
        sa.Column("hashed_password", sa.String(255), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("is_super_admin", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_users_email", "users", ["email"], unique=True)

    # 3. Create memberships
    op.create_table(
        "memberships",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("organization_id", sa.Integer(), nullable=False),
        sa.Column("role", sa.String(30), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(
            ["user_id"], ["users.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(
            ["organization_id"], ["organizations.id"], ondelete="CASCADE"
        ),
        sa.UniqueConstraint(
            "user_id",
            "organization_id",
            name="uq_membership_user_organization",
        ),
    )
    op.create_index(
        "ix_memberships_user_id", "memberships", ["user_id"]
    )
    op.create_index(
        "ix_memberships_organization_id",
        "memberships",
        ["organization_id"],
    )

    # 4. Add nullable columns first to preserve existing documents.
    op.add_column(
        "documents",
        sa.Column("organization_id", sa.Integer(), nullable=True),
    )
    op.add_column(
        "documents",
        sa.Column("uploaded_by_user_id", sa.Integer(), nullable=True),
    )

    # 5. Create a legacy organization and assign existing documents.
    op.execute(
        sa.text("""
            INSERT INTO organizations (name, slug, is_active, created_at)
            VALUES (
                'Legacy Organization',
                'legacy-organization',
                TRUE,
                NOW()
            )
        """)
    )

    op.execute(
        sa.text("""
            UPDATE documents
            SET organization_id = (
                SELECT id
                FROM organizations
                WHERE slug = 'legacy-organization'
            )
            WHERE organization_id IS NULL
        """)
    )

    # 6. Make organization ownership mandatory.
    op.alter_column(
        "documents",
        "organization_id",
        existing_type=sa.Integer(),
        nullable=False,
    )

    # 7. Replace global SHA256 uniqueness with tenant-scoped uniqueness.
    op.drop_index("ix_documents_sha256", table_name="documents")

    op.create_index(
        "ix_documents_organization_id",
        "documents",
        ["organization_id"],
    )
    op.create_index(
        "ix_documents_uploaded_by_user_id",
        "documents",
        ["uploaded_by_user_id"],
    )

    op.create_unique_constraint(
        "uq_document_org_sha256",
        "documents",
        ["organization_id", "sha256"],
    )

    op.create_foreign_key(
        "fk_documents_uploaded_by_user",
        "documents",
        "users",
        ["uploaded_by_user_id"],
        ["id"],
        ondelete="SET NULL",
    )
    op.create_foreign_key(
        "fk_documents_organization",
        "documents",
        "organizations",
        ["organization_id"],
        ["id"],
        ondelete="CASCADE",
    )


def downgrade() -> None:
    raise RuntimeError(
        "Automatic downgrade disabled: this migration changes document ownership. "
        "Use a reviewed backup and a dedicated rollback procedure."
    )