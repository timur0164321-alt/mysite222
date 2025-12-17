import requests
from django.conf import settings


def send_unisender_email(to_email, subject, html_body, text_body=''):
    """
    Отправка email через UniSender API

    :param to_email: Email получателя
    :param subject: Тема письма
    :param html_body: HTML содержимое письма
    :param text_body: Текстовое содержимое письма (опционально)
    :return: True если отправка успешна, False иначе
    """
    api_key = settings.UNISENDER_API_KEY
    sender_email = settings.DEFAULT_FROM_EMAIL
    sender_name = settings.SITE_NAME

    url = 'https://api.unisender.com/ru/api/sendEmail'

    data = {
        'format': 'json',
        'api_key': api_key,
        'email': to_email,
        'sender_name': sender_name,
        'sender_email': sender_email,
        'subject': subject,
        'body': html_body,
        'list_id': '',  # Можно оставить пустым для разовой отправки
    }

    try:
        response = requests.post(url, data=data, timeout=10)
        result = response.json()

        if result.get('result'):
            return True
        else:
            error = result.get('error', 'Unknown error')
            print(f"UniSender error: {error}")
            return False

    except Exception as e:
        print(f"UniSender exception: {str(e)}")
        return False
