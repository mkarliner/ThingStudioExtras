#!/usr/bin/env python3
# docs/check-docs.py -- the documentation check (AGENTS.md, "Documentation"). Stdlib only.
#
#   python3 docs/check-docs.py          (from the repository root)
#
# A set is a top-level folder <set>/ holding a bundle <set>/<set>/ with at least one *.node.json. For each set it
# checks the layout of its docs (its AGENTS.md included), that test/compile_test.py names every example flow, the
# descriptors' description and help text, that the user docs name every node,
# that the bundle's docs don't link out of the bundle, and that a set with a package.json names every spec in its
# requires, with its version, in the set README and the bundle README. It also checks that the root README indexes every set, and
# that llms.txt and each bundle README's node reference are current (docs/make-llms-txt.py and
# docs/make-flow-blocks.py, --check).
#
# Exit 0 when every check passes. A KNOWN GAP is a problem we know about: it's reported without failing the run, and
# fails the run once it no longer matches anything, so the entry gets removed.

import glob
import importlib.util
import json
import os
import re
import sys

# (regex matched against a problem line, why it's open)
KNOWN_GAPS = [
    (r"^home-assistant/home-assistant/ha_\w+\.node\.json: property '\w+' has no help$",
     'help text to be added to the HA descriptors'),
]

# A set's AGENTS.md opens by sending the reader to the root one (docs/templates/set-AGENTS.md).
AGENTS_OPENING = 'Read the root `AGENTS.md` first'

LINK = re.compile(r'\]\(([^)\s]+)\)')


def sets():
    for d in sorted(os.listdir('.')):
        if not d.startswith('.') and glob.glob(os.path.join(d, d, '*.node.json')):
            yield d


def bundle_docs(s):
    bundle = os.path.join(s, s)
    return [p for p in [os.path.join(bundle, 'README.md')] + sorted(glob.glob(os.path.join(bundle, 'docs', '*.md')))
            if os.path.exists(p)]


def check_set(s, problems):
    bundle = os.path.join(s, s)
    for path, what in ((os.path.join(s, 'README.md'), 'README.md'),
                       (os.path.join(bundle, 'README.md'), '%s/README.md' % s),
                       (os.path.join(s, 'docs', 'how-it-works.md'), 'docs/how-it-works.md'),
                       (os.path.join(s, 'THINGSTUDIO_VERSION'), 'THINGSTUDIO_VERSION')):
        if not os.path.exists(path):
            problems.append('%s: no %s' % (s, what))
    agents = os.path.join(s, 'AGENTS.md')
    if not os.path.exists(agents):
        problems.append('%s: no AGENTS.md' % s)
    else:
        head = open(agents, encoding='utf-8').read().split('\n')[:5]
        if not any(line.startswith(AGENTS_OPENING) for line in head):
            problems.append('%s: AGENTS.md should open with "%s"' % (agents, AGENTS_OPENING))
    test = os.path.join(s, 'test', 'compile_test.py')
    test_text = open(test, encoding='utf-8').read() if os.path.exists(test) else ''
    if not test_text:
        problems.append('%s: no test/compile_test.py' % s)
    for ex in sorted(glob.glob(os.path.join(bundle, 'examples', '*.flow.json'))):
        stem = os.path.basename(ex)[:-len('.flow.json')]
        if test_text and stem not in test_text:
            problems.append('%s: example %s is not compiled by test/compile_test.py (every example is a test case)'
                            % (s, os.path.basename(ex)))
    if os.path.exists(os.path.join(s, 'docs', 'working-notes', 'SPEC.md')):
        problems.append('%s: SPEC.md belongs in docs/, not docs/working-notes/' % s)

    pkg_path = os.path.join(s, 'package.json')
    if os.path.exists(pkg_path):
        requires = json.load(open(pkg_path, encoding='utf-8')).get('requires', {})
        for doc in (os.path.join(s, 'README.md'), os.path.join(bundle, 'README.md')):
            text = open(doc, encoding='utf-8').read() if os.path.exists(doc) else ''
            for name, version in sorted(requires.items()):
                if '`%s` %s' % (name, version) not in text:
                    problems.append('%s: doesn\'t name `%s` %s from package.json\'s requires' % (doc, name, version))

    docs = bundle_docs(s)
    text = ''.join(open(p, encoding='utf-8').read() for p in docs)
    for path in sorted(glob.glob(os.path.join(bundle, '*.node.json'))):
        with open(path, encoding='utf-8') as f:
            d = json.load(f)
        if not d.get('description'):
            problems.append('%s: no description' % path)
        for prop in d.get('properties', []):
            if prop.get('kind') != 'configRef' and not prop.get('help'):
                problems.append("%s: property '%s' has no help" % (path, prop.get('name')))
        label = d.get('label') or d.get('type')
        if label not in text:
            problems.append("%s: node '%s' isn't named in the bundle's docs" % (path, label))

    top = os.path.abspath(bundle)
    for path in docs:
        for target in LINK.findall(open(path, encoding='utf-8').read()):
            if re.match(r'^(https?:|mailto:|#)', target):
                continue
            dest = os.path.abspath(os.path.join(os.path.dirname(path), target.split('#')[0]))
            if not (dest == top or dest.startswith(top + os.sep)):
                problems.append('%s: link %s leaves the bundle (it breaks once the bundle is installed)' % (path, target))
            elif not os.path.exists(dest):
                problems.append('%s: link %s points at nothing' % (path, target))


def main():
    problems = []
    found = list(sets())
    readme = open('README.md', encoding='utf-8').read() if os.path.exists('README.md') else ''
    for s in found:
        if '](%s/)' % s not in readme:
            problems.append("README.md: set '%s' isn't in the index" % s)
        check_set(s, problems)
    spec = importlib.util.spec_from_file_location('make_llms_txt', os.path.join('docs', 'make-llms-txt.py'))
    llms = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(llms)
    problems += llms.check()
    spec = importlib.util.spec_from_file_location('make_flow_blocks', os.path.join('docs', 'make-flow-blocks.py'))
    blocks = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(blocks)
    problems += blocks.check()

    failed, gaps, used = [], [], set()
    for p in problems:
        hit = next((i for i, (rx, _) in enumerate(KNOWN_GAPS) if re.search(rx, p)), None)
        if hit is None:
            failed.append(p)
        else:
            used.add(hit)
            gaps.append('KNOWN GAP (%s): %s' % (KNOWN_GAPS[hit][1], p))
    for i, (rx, why) in enumerate(KNOWN_GAPS):
        if i not in used:
            failed.append('KNOWN GAP fixed, remove it from KNOWN_GAPS: %s (%s)' % (rx, why))

    for g in gaps:
        print(g)
    for f in failed:
        print('FAIL ' + f)
    print('docs: %d sets (%s), %d failures, %d known gaps' % (len(found), ', '.join(found), len(failed), len(gaps)))
    return 1 if failed else 0


if __name__ == '__main__':
    sys.exit(main())
