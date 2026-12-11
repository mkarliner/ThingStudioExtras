#!/usr/bin/env python3
# docs/make-llms-txt.py -- builds llms.txt, the repository's index for language models. Stdlib only.
#
#   python3 docs/make-llms-txt.py           write llms.txt          (from the repository root)
#   python3 docs/make-llms-txt.py --check   exit 1, naming each problem; write nothing
#
# llms.txt matches the node lines of ThingStudio's own https://docs.thingstudio.net/llms.txt, led by what someone
# wants to do:  - <intent> -> [<label>](<url>): <first sentence of the description>
# It has two halves: "Making your own custom nodes" (the guides in docs/node-intents.json) and one section per set,
# each node from its descriptor (label, type, description) with its intents from docs/node-intents.json. A set in
# the file's "pointers" gets one line pointing elsewhere instead of its nodes. Links into this repository are GitHub
# blob URLs; a node links to its own page (<set>/<set>/docs/<node>.md) where there is one, else the bundle README.
#
# --check fails when llms.txt differs from what this would write, when a node has no intents, and when
# node-intents.json names a node, set or repository path that doesn't exist. check-docs.py runs it.

import glob
import json
import os
import re
import sys

BLOB = 'https://github.com/mkarliner/ThingStudioExtras/blob/main/'
INTENTS = os.path.join('docs', 'node-intents.json')
OUT = 'llms.txt'

HEADER = """# ThingStudioExtras

> Optional custom nodes for ThingStudio, and worked examples for writing your own. Custom nodes need the ThingStudio
> App; ThingStudio Web has none. To install a set, copy its bundle folder into ~/.thingstudio/custom-nodes/ and click
> Reload custom nodes in the editor. The built-in nodes are in https://docs.thingstudio.net/llms.txt.

Each line reads: what you want to do -> the node or page that does it: what it is.
"""


def sets():
    for d in sorted(os.listdir('.')):
        if not d.startswith('.') and glob.glob(os.path.join(d, d, '*.node.json')):
            yield d


def first_sentence(text):
    return re.split(r'(?<=[.!?])\s+(?=[A-Z])', text.strip(), maxsplit=1)[0]


def link(target, problems, where):
    if re.match(r'^https?://', target):
        return target
    if not os.path.exists(target):
        problems.append('%s: %s: no such file in the repository' % (INTENTS, where))
    return BLOB + target


def heading(s):
    with open(os.path.join(s, 'README.md'), encoding='utf-8') as f:
        line = f.readline().strip()
    return line[2:] if line.startswith('# ') else s


def build(problems):
    with open(INTENTS, encoding='utf-8') as f:
        spec = json.load(f)
    nodes, pointers = spec.get('nodes', {}), spec.get('pointers', {})
    out = [HEADER, '## Making your own custom nodes', '']
    for g in spec.get('guides', []):
        out.append('- %s -> [%s](%s)' % (g['intent'], g['title'], link(g['url'], problems, g['title'])))

    found_sets, found_types = list(sets()), set()
    for s in found_sets:
        out += ['', '## %s' % heading(s), '']
        if s in pointers:
            p = pointers[s]
            out.append('- %s -> [%s](%s): %s' % (p['intent'], p['title'], link(p['url'], problems, s), p['text']))
            for path in glob.glob(os.path.join(s, s, '*.node.json')):
                with open(path, encoding='utf-8') as f:
                    found_types.add(json.load(f).get('type'))
            continue
        for path in sorted(glob.glob(os.path.join(s, s, '*.node.json'))):
            with open(path, encoding='utf-8') as f:
                d = json.load(f)
            kind = d.get('type')
            found_types.add(kind)
            entry = nodes.get(kind)
            if not entry or not entry.get('intents'):
                problems.append("%s: node '%s' (%s) has no intents" % (INTENTS, kind, path))
                continue
            page = os.path.join(s, s, 'docs', os.path.basename(path)[:-len('.node.json')].replace('_', '-') + '.md')
            target = page if os.path.exists(page) else os.path.join(s, s, 'README.md')
            label = d.get('label') or kind
            text = first_sentence(d.get('description', ''))
            if entry.get('note'):
                text += ' ' + entry['note']
            out.append('- %s -> [%s](%s): `%s`. %s' % ('; '.join(entry['intents']), label, BLOB + target, kind, text))

    for kind in sorted(set(nodes) - found_types):
        problems.append("%s: node '%s' isn't in any set's bundle" % (INTENTS, kind))
    for s in sorted(set(pointers) - set(found_sets)):
        problems.append("%s: pointer for '%s', which isn't a set" % (INTENTS, s))
    return '\n'.join(out) + '\n'


def check():
    """The problems with llms.txt and node-intents.json, as a list of lines."""
    problems = []
    text = build(problems)
    current = open(OUT, encoding='utf-8').read() if os.path.exists(OUT) else None
    if current != text:
        problems.append('%s is out of date: run python3 docs/make-llms-txt.py' % OUT)
    return problems


def main():
    if '--check' in sys.argv[1:]:
        problems = check()
        for p in problems:
            print(p)
        return 1 if problems else 0
    problems = []
    text = build(problems)
    for p in problems:
        print(p)
    if problems:
        return 1
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write(text)
    print('wrote %s' % OUT)
    return 0


if __name__ == '__main__':
    sys.exit(main())
