"""insert_initial_users

Revision ID: 2b32e2368d88
Revises: 6dd94f401bb2
Create Date: 2026-06-08 11:03:52.055904

"""
import os
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

from passlib.context import CryptContext
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), '..', '..', '.env'))
pwd_context = CryptContext(schemes=["argon2"], deprecated="auto")


# revision identifiers, used by Alembic.
revision: str = '2b32e2368d88'
down_revision: Union[str, Sequence[str], None] = '6dd94f401bb2'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade():
    users_table = sa.table(
        'users',
        sa.column('email', sa.String),
        sa.column('password', sa.String),
        sa.column('full_name', sa.String),
        sa.column('is_admin', sa.Boolean)
    )
    
    # Забираем данные из .env с дефолтами
    admin_data = {
        'email': os.getenv('ADMIN_EMAIL', 'admin@admin.com'),
        'password': pwd_context.hash(os.getenv('ADMIN_PASSWORD', 'secretpassword').strip()),
        'full_name': os.getenv('ADMIN_NAME', 'Admin Admin'),
        'is_admin': True
    }

    user_data = {
        'email': os.getenv('USER_EMAIL', 'test@example.com'),
        'password': pwd_context.hash(os.getenv('USER_PASSWORD', 'password123')),
        'full_name': os.getenv('USER_NAME', 'Test User'),
        'is_admin': False
    }

    op.bulk_insert(users_table, [admin_data, user_data])

def downgrade():
    # Удаляем пользователей при откате
    op.execute("DELETE FROM users WHERE email IN ('admin@admin.com', 'test@example.com')")