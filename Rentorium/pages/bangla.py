"""
Bangla for words that come from data rather than from a template.

Template text is translated with {% translate %} and the catalogue in locale/bn.
Form labels, choice names, notifications and flash messages are written in English
and some of them are stored that way for another person to read later, so they are
turned into Bangla on the way out, only when the page is being read in Bangla.
What people type themselves (titles, descriptions, messages) is left alone.
"""
import html
import json
import re

from django.utils.translation import get_language, gettext

from .bangla_words import HINTS, PATTERNS, PLACES, WORDS

DIGITS = str.maketrans('0123456789', '০১২৩৪৫৬৭৮৯')
MONTHS = {
    'Jan': 'জানুয়ারি', 'Feb': 'ফেব্রুয়ারি', 'Mar': 'মার্চ', 'Apr': 'এপ্রিল',
    'May': 'মে', 'Jun': 'জুন', 'Jul': 'জুলাই', 'Aug': 'আগস্ট', 'Sep': 'সেপ্টেম্বর',
    'Oct': 'অক্টোবর', 'Nov': 'নভেম্বর', 'Dec': 'ডিসেম্বর',
}

_LATIN = re.compile(r'[A-Za-z]')
_BANGLA = re.compile(r'[ঀ-৿]')
_DATE = re.compile(r'\b(\d{1,2}) (%s)\b' % '|'.join(MONTHS))
# a number standing on its own: not part of an email, a link, a code or a file name
_NUMBER = re.compile(r'(?<![A-Za-z0-9@_/&#-])\d[\d,.:/]*(?![A-Za-z0-9@_-])')
_ENTITY = re.compile(r'&#?\w+;')


def is_bangla():
    return (get_language() or '').startswith('bn')


def digits(text):
    return str(text).translate(DIGITS)


def _compile(source):
    """'Sent to {name}.' becomes a pattern that captures the name."""
    out = ''
    for bit in re.split(r'(\{\w+\})', source):
        if bit.startswith('{'):
            name = bit[1:-1]
            out += r'(?P<%s>%s)' % (name, r'[\d,.]+' if name in ('n', 'count', 'total') else '.+?')
        else:
            out += re.escape(bit)
    return re.compile('^' + out + '$', re.S)


_PATTERNS = [(_compile(en), bn) for en, bn in PATTERNS]


def _months(text):
    return _DATE.sub(lambda m: f'{m.group(1)} {MONTHS[m.group(2)]}', text)


def _part(text):
    """One captured piece: a known word, a date, or the person's own words."""
    known = _exact(text)
    if known is not None:
        return known
    dated = _months(text)
    return digits(dated) if not _LATIN.search(dated) else text


def _exact(text):
    if text in WORDS:
        return WORDS[text]
    if not text or not _LATIN.search(text):
        return None
    found = gettext(text.replace('%', '%%'))
    if found != text.replace('%', '%%') and '%(' not in found:
        return found.replace('%%', '%')
    return None


def say(text):
    """The Bangla for a piece of text, or None when there is none."""
    known = _exact(text)
    if known is not None:
        return known
    for pattern, bangla in _PATTERNS:
        m = pattern.match(text)
        if m:
            return bangla.format(**{k: _part(v) for k, v in m.groupdict().items()})
    if ' · ' in text:
        parts = text.split(' · ')
        done = [say(p) for p in parts]
        if any(done):
            return ' · '.join(d or p for d, p in zip(done, parts))
    if ', ' in text and len(text) < 140:          # House 4, Road 2, Gulshan, Dhaka
        parts = text.split(', ')
        done = [PLACES.get(p) or _place(p) for p in parts]
        if any(done):
            return ', '.join(d or p for d, p in zip(done, parts))
    timed = _time(text)
    if timed != text and not _LATIN.search(timed):
        return timed
    dated = _months(text)
    return dated if dated != text and not _LATIN.search(dated) else None


UNITS = {'year': 'বছর', 'month': 'মাস', 'week': 'সপ্তাহ', 'day': 'দিন', 'hour': 'ঘণ্টা', 'minute': 'মিনিট',
         'y': 'বছর', 'mo': 'মাস', 'w': 'সপ্তাহ', 'd': 'দিন', 'h': 'ঘণ্টা', 'm': 'মিনিট'}
_LONG = re.compile(r'(\d+)\s(year|month|week|day|hour|minute)s?(,\s?)?')
_SHORT = re.compile(r'^(\d+)(y|mo|w|d|h|m) ago$')


def _time(text):
    m = _SHORT.match(text)
    if m:
        return f'{digits(m.group(1))} {UNITS[m.group(2)]} আগে'
    return _LONG.sub(lambda m: f'{digits(m.group(1))} {UNITS[m.group(2)]}' + (' ' if m.group(3) else ''), text)


def _place(text):
    m = re.match(r'^(House|Road|Block|Sector) (\w+)$', text)
    if m:
        return f"{WORDS[m.group(1)]} {digits(m.group(2))}"
    return None


def _numbers(text):
    """Bangla digits, piece by piece, so an English title keeps its English ones."""
    return ''.join(
        _piece(p) if _BANGLA.search(p) or not _LATIN.search(_ENTITY.sub('', p)) else p
        for p in re.split(r'( · | &middot; |, )', text))


def _piece(text):
    # never inside an entity such as &#x27;
    out, pos = '', 0
    for m in _ENTITY.finditer(text):
        out += _NUMBER.sub(lambda n: digits(n.group(0)), text[pos:m.start()]) + m.group(0)
        pos = m.end()
    return out + _NUMBER.sub(lambda n: digits(n.group(0)), text[pos:])


_SPLIT = re.compile(
    r'(<!--.*?-->|<(?:script|style|textarea|pre)\b.*?</(?:script|style|textarea|pre)>'
    r'|<(?:[^<>"\']|"[^"]*"|\'[^\']*\')*>)', re.S | re.I)
_ATTR = re.compile(r'(?<![\w-])(placeholder|title|aria-label|alt|data-confirm|label)="([^"]+)"')
_EDGE = re.compile(r'^((?:\s|&nbsp;|&middot;|·)*)(.*?)((?:\s|&nbsp;|&middot;|·)*)$', re.S)


def _text(chunk):
    lead, core, trail = _EDGE.match(chunk).groups()
    if not core:
        return chunk
    if _LATIN.search(core):
        said = say(html.unescape(re.sub(r'\s+', ' ', core)))
        if said is not None:
            core = html.escape(said)
    return lead + _numbers(core) + trail


def _attr(m):
    plain = html.unescape(m.group(2))
    said = (HINTS.get(plain) if m.group(1) == 'placeholder' else None) or say(plain)
    text = html.escape(said) if said is not None else m.group(2)
    return f'{m.group(1)}="{_numbers(text) if _BANGLA.search(text) else text}"'


def translate_html(page):
    out = []
    quiet = False
    for chunk in _SPLIT.split(page):
        if chunk.startswith('<'):
            quiet = 'translate="no"' in chunk
            out.append(chunk if chunk.startswith(('<!--', '<script', '<style')) else _ATTR.sub(_attr, chunk))
        else:
            out.append(chunk if quiet else _text(chunk))
    return ''.join(out)


_KEEP = {'url', 'kind', 'term', 'img'}


def translate_data(value, key=None):
    if isinstance(value, dict):
        return {k: translate_data(v, k) for k, v in value.items()}
    if isinstance(value, list):
        return [translate_data(v, key) for v in value]
    if isinstance(value, str) and key not in _KEEP:
        said = say(value)
        if said is not None:
            return _numbers(said)
        return digits(value) if not _LATIN.search(value) else value
    return value


class BanglaMiddleware:
    """Runs on finished pages, so it sees every word whichever view wrote it."""

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if (not is_bangla() or getattr(response, 'streaming', False)
                or request.path.startswith('/admin/')
                or response.has_header('Content-Disposition')):
            return response
        kind = response.get('Content-Type', '')
        if kind.startswith('text/html'):
            response.content = translate_html(response.content.decode('utf-8')).encode('utf-8')
        elif kind.startswith('application/json'):
            response.content = json.dumps(
                translate_data(json.loads(response.content)), ensure_ascii=False).encode('utf-8')
        if response.has_header('Content-Length'):
            response['Content-Length'] = str(len(response.content))
        return response
