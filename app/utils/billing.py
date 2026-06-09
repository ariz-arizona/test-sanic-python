import hashlib
import os
from typing import Dict, Any

def verify_webhook_signature(data: Dict[str, Any], received_signature: str) -> bool:
    """
    Проверяет подпись вебхука согласно алгоритму:
    1. Сортировка ключей по алфавиту.
    2. Конкатенация значений ключей и SECRET_KEY.
    3. Хеширование SHA256.
    """
    secret_key = os.getenv("BILLING_SECRET_KEY", "gfdmhghif38yrf9ew0jkf32")
    
    # 1. Получаем список ключей в алфавитном порядке
    sorted_keys = sorted(data.keys())
    
    # 2. Формируем строку конкатенации значений
    payload_str = "".join([str(data[key]) for key in sorted_keys])
    
    # 3. Добавляем секретный ключ в конец
    payload_str += secret_key
    
    # 4. Считаем хеш
    expected_signature = hashlib.sha256(payload_str.encode()).hexdigest()
    
    return received_signature == expected_signature