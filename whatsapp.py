import requests
from flask import current_app
from models import db, ReminderLog

def send_template_message(to_number, task):
    """Send an approved WhatsApp template. Phone must be in international format without +."""
    token = current_app.config.get('WHATSAPP_TOKEN')
    phone_id = current_app.config.get('WHATSAPP_PHONE_NUMBER_ID')
    if not token or not phone_id:
        return False, 'WhatsApp API credentials are not configured; no message was sent.'
    number = ''.join(ch for ch in (to_number or '') if ch.isdigit())
    if not number:
        return False, 'Recipient phone number is missing.'
    version = current_app.config.get('WHATSAPP_API_VERSION', 'v22.0')
    url = f'https://graph.facebook.com/{version}/{phone_id}/messages'
    payload = {
        'messaging_product': 'whatsapp', 'to': number, 'type': 'template',
        'template': {
            'name': current_app.config['WHATSAPP_TEMPLATE_NAME'],
            'language': {'code': current_app.config['WHATSAPP_TEMPLATE_LANGUAGE']},
            'components': [{'type': 'body', 'parameters': [
                {'type': 'text', 'text': task.client.name},
                {'type': 'text', 'text': task.title},
                {'type': 'text', 'text': task.due_date.strftime('%d-%m-%Y')},
                {'type': 'text', 'text': task.assigned_user.team.name if task.assigned_user and task.assigned_user.team else 'Office Team'}
            ]}]
        }
    }
    try:
        response = requests.post(url, json=payload, headers={'Authorization': f'Bearer {token}'}, timeout=20)
        if response.ok:
            return True, response.text[:1000]
        return False, f'WhatsApp API error {response.status_code}: {response.text[:800]}'
    except requests.RequestException as exc:
        return False, str(exc)

def log_reminder(task, recipient, success, detail):
    db.session.add(ReminderLog(task_id=task.id, recipient=recipient, status='Sent' if success else 'Failed', detail=detail))
