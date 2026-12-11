"""Gemini API-тай харилцах модуль (REST, requests сан)."""
import logging
import requests
from django.conf import settings
from .models import Region

log = logging.getLogger(__name__)
URL = 'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'

SYSTEM = """You are the assistant of "Mongol Ayalal", a Mongolian tour company website.
Reply in the language the user writes in (Mongolian by default). Be friendly and short (max 5 sentences). Plain text only, no markdown.
For tours, days and prices use ONLY the TOURS list below. If the answer is not in the list, say you do not know and suggest the phone +976 7700 1234.
When you recommend a tour, mention its page path. Politely decline questions that are not about travel in Mongolia.
TOURS (region / tour: days, price, path):
{tours}"""


class AIError(Exception):
    """Хэрэглэгчид шууд харуулж болох алдаа."""


def tours_context():
    rows = []
    for r in Region.objects.prefetch_related('tours'):
        for t in r.tours.filter(is_active=True):
            rows.append(f'- {r.name} / {t.name}: {t.days} days, {t.price_fmt}, /tours/{r.slug}/{t.slug}/')
    return '\n'.join(rows)


def ask(history, message):
    if not settings.GEMINI_API_KEY:
        raise AIError('Чатбот одоогоор тохируулагдаагүй байна (API түлхүүр алга).')
    msgs = [{'role': 'user' if m.role == 'user' else 'model', 'parts': [{'text': m.text}]} for m in history]
    while msgs and msgs[0]['role'] != 'user':
        msgs.pop(0)
    msgs.append({'role': 'user', 'parts': [{'text': message}]})
    body = {'system_instruction': {'parts': [{'text': SYSTEM.format(tours=tours_context())}]},
            'contents': msgs, 'generationConfig': {'maxOutputTokens': 1024}}
    try:
        r = requests.post(URL.format(model=settings.GEMINI_MODEL), json=body, timeout=20,
                          headers={'x-goog-api-key': settings.GEMINI_API_KEY, 'Content-Type': 'application/json'})
    except requests.Timeout:
        raise AIError('Хариу ирэхэд хэт удлаа. Дахин оролдоно уу.')
    except requests.RequestException:
        raise AIError('AI үйлчилгээнд холбогдож чадсангүй.')
    if r.status_code == 429:
        raise AIError('Хүсэлт хэт олон байна. Түр хүлээгээд дахин оролдоно уу.')
    if r.status_code in (400, 401, 403):
        log.warning('Gemini error %s: %s', r.status_code, r.text[:300])
        raise AIError('AI үйлчилгээний түлхүүр буруу эсвэл хандах эрхгүй байна.')
    if r.status_code != 200:
        log.warning('Gemini error %s: %s', r.status_code, r.text[:300])
        raise AIError('AI үйлчилгээ түр ажиллахгүй байна.')
    try:
        parts = r.json()['candidates'][0]['content']['parts']
        text = ''.join(p.get('text', '') for p in parts).strip()
    except (KeyError, IndexError, ValueError, TypeError):
        text = ''
    if not text:
        raise AIError('AI хариу өгч чадсангүй. Өөрөөр асууж үзнэ үү.')
    return text
