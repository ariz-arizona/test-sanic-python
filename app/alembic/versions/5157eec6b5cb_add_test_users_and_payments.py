"""add test users and payments

Revision ID: 5157eec6b5cb
Revises: e4e50e494504
Create Date: 2026-06-09 10:10:22.682696

"""
import os
from typing import Sequence, Union
import uuid
from alembic import op
import sqlalchemy as sa
from sqlalchemy.sql import table, column


# revision identifiers, used by Alembic.
revision: str = '5157eec6b5cb'
down_revision: Union[str, Sequence[str], None] = 'ccdb4c6b5e54'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

user_email = os.getenv("USER_EMAIL", "test@example.com")

def upgrade():
    # Определяем таблицы для вставки данных
    # ИСПРАВЛЕНИЕ: Добавили column('external_id') в accounts_table
    users_table = table('users', column('id'), column('email')) # Добавили id для удобства
    accounts_table = table('accounts', 
        column('user_id'), 
        column('balance'), 
        column('external_id') # <--- ЭТОГО не хватало
    )
    payments_table = table('payments', 
        column('account_id'), 
        column('external_id'), 
        column('amount')
    )

    conn = op.get_bind()
    
    # 1. ПРОВЕРКА: Проверяем, существует ли уже такой пользователь
    result = conn.execute(sa.text(f"SELECT id FROM users WHERE email = '{user_email}'")).fetchone()
    user_id = result[0]

    # 2. ПРОВЕРКА: Проверяем, есть ли уже счета у пользователя
    existing_accounts = conn.execute(sa.text(f"SELECT id FROM accounts WHERE user_id = {user_id}")).fetchall()

    if not existing_accounts:
        # Если счетов нет, создаем два
        op.execute(accounts_table.insert().values(user_id=user_id, balance=0, external_id=1001))
        op.execute(accounts_table.insert().values(user_id=user_id, balance=0, external_id=1002))
        
        # Получаем их ID после создания
        existing_accounts = conn.execute(sa.text(f"SELECT id FROM accounts WHERE user_id = {user_id}")).fetchall()

    # Теперь безопасно присваиваем ID
    acc1_id = existing_accounts[0][0]
    acc2_id = existing_accounts[1][0]

    # 3. Добавляем от 5 до 10 транзакций
    for i in range(1, 8):
        target_account = acc1_id if i % 2 == 0 else acc2_id
        
        # Генерируем валидный UUID для external_id
        new_uuid = str(uuid.uuid4())
        
        op.execute(payments_table.insert().values(
            account_id=target_account,
            external_id=new_uuid, # Теперь это строка формата UUID
            amount=i * 100.00
        ))
        
        # Обновляем баланс
        conn.execute(sa.text(f"UPDATE accounts SET balance = balance + {i * 100.00} WHERE id = {target_account}"))

def downgrade():
    # Логика отката (очистка)
    op.execute("DELETE FROM payments")
    op.execute("DELETE FROM accounts")
    op.execute(f"DELETE FROM users WHERE email = '{user_email}'")