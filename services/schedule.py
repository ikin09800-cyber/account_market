from datetime import datetime, time
from config import TIMEZONE

OPEN = time(8, 0)
CLOSE = time(23, 0)

def is_open(now=None):
    now = now or datetime.now(TIMEZONE)
    local = now.astimezone(TIMEZONE)
    return OPEN <= local.time().replace(tzinfo=None) < CLOSE

def closed_message():
    return ("🌙 Упс!\n\nК сожалению, наш сервис сейчас на отдыхе.\n\n"
            "Принимаем заявки ежедневно с 08:00 до 23:00 по московскому времени.\n\n"
            "Пожалуйста, приходите в рабочее время ❤️")
