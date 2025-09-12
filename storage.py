import json
from typing import Dict, Any

DATA_FILE = 'data.json'


def load_topics() -> Dict[str, Any]:
    """Загрузить все темы из JSON файла.
    Если файл не существует, вернуть пустой словарь."""
    try:
        with open(DATA_FILE, 'r', encoding='utf-8') as file:
            return json.load(file)
    except FileNotFoundError:
        return {}


def save_topics(topics: Dict[str, Any]) -> None:
    """Сохранить все темы в JSON файл."""
    with open(DATA_FILE, 'w', encoding='utf-8') as file:
        json.dump(topics, file, ensure_ascii=False, indent=2)


def get_user_topics(user_id: int) -> list:
    """Получить список тем пользователя по его user_id.
    Если пользователя нет, вернуть пустой список."""
    topics = load_topics()
    user_key = str(user_id)
    return topics.get(user_key, [])

def add_user_topic(user_id: int, topic_data: dict) -> None:
    """Добавить новую тему пользователю и сохранить изменения."""
    topics = load_topics()
    user_key = str(user_id)
    if user_key not in topics:
        topics[user_key] = []
    topics[user_key].append(topic_data)
    save_topics(topics)

def update_user_topic(user_id: int, user_topics: list) -> None:
    """Обновить весь список тем пользователя и сохранить изменения."""
    topics = load_topics()
    user_key = str(user_id)
    topics[user_key] = user_topics
    save_topics(topics)
