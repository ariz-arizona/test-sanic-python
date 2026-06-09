import os
import logging

# ============ НАСТРОЙКА ЛОГГЕРА (только консоль) ============
def setup_console_logger():
    """Настройка цветного консольного логгера"""
    
    # ANSI color codes
    COLORS = {
        'DEBUG': '\033[96m',      # Cyan
        'INFO': '\033[92m',       # Green
        'WARNING': '\033[93m',    # Yellow
        'ERROR': '\033[91m',      # Red
        'CRITICAL': '\033[95m',   # Magenta
        'RESET': '\033[0m',       # Reset
        'BOLD': '\033[1m',        # Bold
        'BLUE': '\033[94m',       # Blue
        'GRAY': '\033[90m',       # Gray
    }
    
    class ColoredFormatter(logging.Formatter):
        def format(self, record):
            # Сохраняем оригинальный уровень
            levelname = record.levelname
            
            # Добавляем цвет для уровня
            if levelname in COLORS:
                record.levelname = f"{COLORS[levelname]}{levelname}{COLORS['RESET']}"
            
            # Добавляем цвет для времени
            time_str = self.formatTime(record, '%H:%M:%S')
            record.asctime = f"{COLORS['GRAY']}{time_str}{COLORS['RESET']}"
            
            # Добавляем цвет для имени логгера
            record.name = f"{COLORS['BLUE']}{record.name}{COLORS['RESET']}"
            
            # Добавляем иконки в зависимости от уровня
            icons = {
                'DEBUG': '🔍',
                'INFO': 'ℹ️',
                'WARNING': '⚠️',
                'ERROR': '❌',
                'CRITICAL': '💥'
            }
            
            # Находим оригинальное имя уровня без цвета
            original_level = record.levelname.replace(COLORS.get(levelname, ''), '').replace(COLORS['RESET'], '')
            icon = icons.get(original_level, '📝')
            
            # Форматируем сообщение
            msg = super().format(record)
            
            # Вставляем иконку в начало сообщения
            return f"{icon} {msg}"
    
    # Создаем логгер
    logger = logging.getLogger("SanicApp")
    logger.setLevel(logging.DEBUG)
    
    # Консольный handler
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.DEBUG)
    
    # Форматтер
    formatter = ColoredFormatter(
        '%(asctime)s | %(levelname)-8s | %(name)s | %(message)s',
        datefmt='%H:%M:%S'
    )
    console_handler.setFormatter(formatter)
    
    # Очищаем существующие handler'ы
    logger.handlers.clear()
    logger.addHandler(console_handler)
    
    return logger

if not os.environ.get('TESTING', False):
    logger = setup_console_logger()
else:
    logger = logging.getLogger("SanicApp")
    logger.setLevel(logging.CRITICAL)
    logger.addHandler(logging.NullHandler())
    