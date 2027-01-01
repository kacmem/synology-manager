"""Small, dependency-free UI catalog. Privileged helper does not import this."""
import json
import os
import tempfile
from pathlib import Path

LANGUAGES = {'ru': 'Русский', 'en': 'English', 'de': 'Deutsch', 'fr': 'Français',
             'es': 'Español', 'pt': 'Português', 'zh_CN': '简体中文'}
SETTINGS = Path.home() / '.config/synology-manager/language.json'
CATALOGS = Path(__file__).resolve().parent / 'locales'


def system_language():
    value = (os.environ.get('LANGUAGE') or os.environ.get('LC_ALL') or
             os.environ.get('LC_MESSAGES') or os.environ.get('LANG') or 'en')
    for candidate in value.split(':'):
        code = candidate.split('.')[0].split('@')[0].replace('-', '_').split('_')[0].lower()
        if code == 'zh':
            return 'zh_CN'
        if code in LANGUAGES:
            return code
    return 'en'


def preference():
    try:
        code = json.loads(SETTINGS.read_text(encoding='utf-8'))['language']
        return code if code in LANGUAGES else system_language()
    except (OSError, ValueError, TypeError, KeyError):
        return system_language()


def save_language(code):
    if code not in LANGUAGES:
        raise ValueError('Unknown language')
    SETTINGS.parent.mkdir(parents=True, exist_ok=True)
    fd, name = tempfile.mkstemp(dir=SETTINGS.parent, prefix='.language-')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump({'language': code}, stream)
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(name, SETTINGS)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def activate(code):
    global language, catalog
    language = code if code in LANGUAGES else 'ru'
    catalog = {}
    if language != 'ru':
        try:
            catalog = json.loads((CATALOGS / (language + '.json')).read_text(encoding='utf-8'))
            if not isinstance(catalog, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in catalog.items()):
                raise ValueError("Invalid translation catalog")
        except (OSError, ValueError):
            language = 'ru'
            catalog = {}


def tr(message):
    return catalog.get(message, message)


activate(preference())
