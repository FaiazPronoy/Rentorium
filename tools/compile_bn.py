#!/usr/bin/env python3
"""Turns locale/bn/LC_MESSAGES/django.po into django.mo without needing GNU gettext."""
import ast
import struct
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent / 'Rentorium' / 'locale' / 'bn' / 'LC_MESSAGES'


def read(path):
    out, key, field = {}, '', None
    for line in path.read_text(encoding='utf-8').splitlines():
        line = line.strip()
        if line.startswith('msgid '):
            key, field = ast.literal_eval(line[6:]), 'id'
        elif line.startswith('msgstr '):
            out[key], field = ast.literal_eval(line[7:]), 'str'
        elif line.startswith('"'):
            if field == 'id':
                key += ast.literal_eval(line)
            else:
                out[key] += ast.literal_eval(line)
    return out


def write(words, path):
    pairs = sorted((k.encode(), v.encode()) for k, v in words.items() if v)
    n = len(pairs)
    ids = b''.join(k + b'\0' for k, _ in pairs)
    strs = b''.join(v + b'\0' for _, v in pairs)
    start = 28 + 16 * n
    table_k, table_v, at_k, at_v = [], [], start, start + len(ids)
    for k, v in pairs:
        table_k += [len(k), at_k]
        table_v += [len(v), at_v]
        at_k += len(k) + 1
        at_v += len(v) + 1
    head = struct.pack('<7I', 0x950412de, 0, n, 28, 28 + 8 * n, 0, 0)
    path.write_bytes(head + struct.pack(f'<{4 * n}I', *(table_k + table_v)) + ids + strs)


if __name__ == '__main__':
    words = read(HERE / 'django.po')
    write(words, HERE / 'django.mo')
    print(len(words) - 1, 'strings')
