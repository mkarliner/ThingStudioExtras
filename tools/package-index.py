#!/usr/bin/env python3
# tools/package-index.py -- the add-on files for ThingStudio's package index. Stdlib only.
#
#   python3 tools/package-index.py package-json <set> --compile <thingstudio-compile.mjs> [--check]
#   python3 tools/package-index.py build --out <dir> --url <template> --compile <set>=<mjs> ... [--previous <index.json>]
#   python3 tools/package-index.py check <dir>
#
# Follows the user guide's *Publishing add-ons* (https://docs.thingstudio.net/publishing-add-ons/), nothing else.
#
# package-json: <set>/package.json is written by hand except for three fields, which this computes and writes:
#   requires  from `thingstudio-compile --spec-versions --json` of the set's own pinned build (<set>/THINGSTUDIO_VERSION)
#             and the guide's kinds table ("requires"): custom-nodes -> node-descriptor, runtime-api, node-compile-context
#             if any node has a .compile.py, library-format if the bundle has a lib/; examples -> flow-file.
#   contains  the kinds the zip carries: custom-nodes, and examples when the bundle has example flows.
#   hasCode   true when any file the zip carries ends in .py or .mpy ("hasCode").
# --check writes nothing and exits 1 when a field differs from what it would write, or a hand-written field is
# missing or malformed. It also checks that --compile is the set's pinned build.
#
# The zip (see zip_entries): <id>/package.json, the bundle under <id>/custom-nodes/<set>/ without its examples/, and
# the bundle's examples/*.flow.json under <id>/examples/, and the repository's LICENSE as <id>/LICENSE. The bundles keep their examples/ so that copying a bundle
# into ~/.thingstudio/custom-nodes/ still works; the zip moves them, as the guide's layout has them at the top.
# Files come from git: tracked, plus untracked files git doesn't ignore; never .DS_Store, __pycache__/ or *.pyc.
#
# build: from a clean checkout (it refuses uncommitted changes; --allow-dirty is for trying it out, and marks the
# result), for every set with a package.json: checks the package.json as --check does against that set's pinned
# build (one --compile <set>=<mjs> per set), writes <dir>/<id>-<version>.zip, and writes <dir>/index.json with
# serial one higher than --previous's (0 without it). --url is where the zip will be served, with {id} and {version},
# such as https://github.com/mkarliner/ThingStudioExtras/releases/download/{id}-{version}/{id}-{version}.zip.
# Versions already in --previous are kept, newest first; a version listed there with another sha256 is refused (raise
# the version). The zips are reproducible: fixed times and modes, entries in order. Then it runs check, and stops.
# It never signs: signing is Mike's step, on his machine ("Signing"). <dir> must be outside the repository.
#
# check: every zip in <dir> named in index.json against its entry (sha256, size, the guide's limits and entry
# rules, folders against contains, hasCode against the files, package.json against the entry). Not the signature:
# that is catalogue_sign.py verify, with the keys file.

import hashlib
import io
import json
import os
import re
import subprocess
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ID_RE = re.compile(r'^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$')
VERSION_RE = re.compile(r'^(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)\.(0|[1-9][0-9]*)$')
COMPUTED = ('requires', 'contains', 'hasCode')
ORDER = ('formatVersion', 'id', 'name', 'summary', 'docs', 'version', 'requires', 'contains', 'hasCode')
JUNK = ('.DS_Store',)
INDEX_ID = 'thingstudio-extras'
INDEX_NAME = 'ThingStudio Extras'
KINDS = ('boards', 'processors', 'custom-nodes', 'libraries', 'presets', 'examples')
ZIP_MAX = 10485760
ENTRIES_MAX = 2000
UNPACKED_MAX = 52428800
RATIO_MAX = 100
INDEX_MAX = 1048576


def fail(msg):
    print('package-index: ' + msg, file=sys.stderr)
    sys.exit(1)


def pin(set_name):
    path = os.path.join(ROOT, set_name, 'THINGSTUDIO_VERSION')
    with open(path) as f:
        for line in f:
            m = re.match(r'^commit: ([0-9a-f]{40})', line)
            if m:
                return m.group(1)
    fail(f'{path}: no full commit')


def git_files(rel_dir):
    out = subprocess.run(['git', '--no-optional-locks', '-C', ROOT, 'ls-files', '-z', '--cached', '--others',
                          '--exclude-standard', '--', rel_dir], check=True, capture_output=True).stdout
    files = []
    for p in out.decode().split('\0'):
        if not p or not os.path.isfile(os.path.join(ROOT, p)):
            continue
        parts = p.split('/')
        if any(x in JUNK or x == '__pycache__' for x in parts) or p.endswith('.pyc'):
            continue
        files.append(p)
    return sorted(files)


def zip_entries(set_name):
    """[(name in the zip, path from the repository root)], package.json first."""
    bundle = f'{set_name}/{set_name}/'
    if not os.path.isfile(os.path.join(ROOT, 'LICENSE')):
        fail('no LICENSE at the repository root')
    entries = [(f'{set_name}/package.json', f'{set_name}/package.json'), (f'{set_name}/LICENSE', 'LICENSE')]
    for p in git_files(bundle):
        rel = p[len(bundle):]
        if rel.startswith('examples/'):
            name = rel[len('examples/'):]
            if '/' in name or not name.endswith('.flow.json'):
                fail(f'{p}: examples/ holds only <name>.flow.json')
            entries.append((f'{set_name}/examples/{name}', p))
        else:
            entries.append((f'{set_name}/custom-nodes/{set_name}/{rel}', p))
    return entries


def spec_versions(cli):
    out = subprocess.run(['node', cli, '--spec-versions', '--json'], check=True, capture_output=True).stdout
    return json.loads(out)['specs']


def computed(set_name, specs):
    names = [n for n, _ in zip_entries(set_name)]
    nodes = [n for n in names if n.startswith(f'{set_name}/custom-nodes/')]
    examples = [n for n in names if n.startswith(f'{set_name}/examples/')]
    if not nodes:
        fail(f'{set_name}: the bundle {set_name}/{set_name}/ has no files')
    want = ['node-descriptor', 'runtime-api']
    if any(n.endswith('.compile.py') for n in nodes):
        want.append('node-compile-context')
    if any(f'/custom-nodes/{set_name}/lib/' in n for n in nodes):
        want.append('library-format')
    contains = ['custom-nodes']
    if examples:
        contains.append('examples')
        want.append('flow-file')
    missing = [w for w in want if w not in specs]
    if missing:
        fail(f'the build has no spec {", ".join(missing)} (--spec-versions printed {", ".join(specs)})')
    return {
        'requires': {w: specs[w] for w in sorted(want)},
        'contains': contains,
        'hasCode': any(n.endswith(('.py', '.mpy')) for n in names),
    }


def check_hand_fields(set_name, pkg):
    problems = []
    if pkg.get('formatVersion') != '1.0':
        problems.append('formatVersion is not "1.0"')
    if pkg.get('id') != set_name or not ID_RE.match(set_name):
        problems.append(f'id is not "{set_name}"')
    if not isinstance(pkg.get('name'), str) or not pkg['name']:
        problems.append('name is missing')
    if not VERSION_RE.match(str(pkg.get('version', ''))):
        problems.append('version is not X.Y.Z')
    if 'docs' in pkg and not str(pkg['docs']).startswith('https://'):
        problems.append('docs is not an https link')
    unknown = [k for k in pkg if k not in ORDER]
    if unknown:
        problems.append('unknown fields: ' + ', '.join(unknown))
    return problems


def package_json(set_name, cli, check):
    if not os.path.isdir(os.path.join(ROOT, set_name, set_name)):
        fail(f'no set {set_name} (no bundle folder {set_name}/{set_name}/)')
    built = subprocess.run(['git', '--no-optional-locks', '-C', os.path.dirname(os.path.abspath(cli)), 'rev-parse',
                            'HEAD'], capture_output=True, text=True).stdout.strip()
    if built != pin(set_name):
        fail(f'{cli} is from ThingStudio {built or "(not a git checkout)"}; {set_name} pins {pin(set_name)}')
    path = os.path.join(ROOT, set_name, 'package.json')
    with open(path) as f:
        pkg = json.load(f)
    problems = check_hand_fields(set_name, pkg)
    new = computed(set_name, spec_versions(cli))
    stale = [k for k in COMPUTED if pkg.get(k) != new[k]]
    if check:
        for k in stale:
            problems.append(f'{k} is {json.dumps(pkg.get(k))}, should be {json.dumps(new[k])}')
        for p in problems:
            print(f'package-index: {set_name}/package.json: {p}', file=sys.stderr)
        if problems:
            sys.exit(1)
        print(f'package-index: {set_name}/package.json up to date')
        return
    if problems:
        for p in problems:
            print(f'package-index: {set_name}/package.json: {p}', file=sys.stderr)
        sys.exit(1)
    pkg.update(new)
    out = {k: pkg[k] for k in ORDER if k in pkg}
    with open(path, 'w') as f:
        f.write(json.dumps(out, indent=2) + '\n')
    print(f'package-index: wrote {set_name}/package.json' + (f' ({", ".join(stale)})' if stale else ' (no change)'))


def read_package_json(set_name):
    with open(os.path.join(ROOT, set_name, 'package.json')) as f:
        return json.load(f)


def check_package_json(set_name, cli):
    """The --check of package-json, returning problems instead of exiting."""
    problems = []
    built = subprocess.run(['git', '--no-optional-locks', '-C', os.path.dirname(os.path.abspath(cli)), 'rev-parse',
                            'HEAD'], capture_output=True, text=True).stdout.strip()
    if built != pin(set_name):
        return [f'--compile for {set_name} is ThingStudio {built or "(not a git checkout)"}, the set pins '
                f'{pin(set_name)}']
    pkg = read_package_json(set_name)
    problems += check_hand_fields(set_name, pkg)
    new = computed(set_name, spec_versions(cli))
    for k in COMPUTED:
        if pkg.get(k) != new[k]:
            problems.append(f'{k} is {json.dumps(pkg.get(k))}, should be {json.dumps(new[k])} '
                            f'(python3 tools/package-index.py package-json {set_name} --compile <mjs>)')
    return [f'{set_name}/package.json: {p}' for p in problems]


def build_zip(set_name):
    """The zip's bytes: fixed times and modes, entries in zip_entries order."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, 'w', zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name, src in zip_entries(set_name):
            info = zipfile.ZipInfo(name, date_time=(1980, 1, 1, 0, 0, 0))
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o100644 << 16
            info.create_system = 3
            with open(os.path.join(ROOT, src), 'rb') as f:
                z.writestr(info, f.read())
    return buf.getvalue()


def zip_problems(data, entry):
    """The guide's rules for a zip ("The zip", "What a zip must not contain", "Limits", "package.json")."""
    pid = entry['id']
    problems = []
    if len(data) > ZIP_MAX:
        problems.append(f'{len(data)} bytes, over the {ZIP_MAX} limit')
    try:
        z = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as e:
        return [f'not a zip: {e}']
    infos = z.infolist()
    if len(infos) > ENTRIES_MAX:
        problems.append(f'{len(infos)} entries, over the {ENTRIES_MAX} limit')
    total = sum(i.file_size for i in infos)
    if total > UNPACKED_MAX:
        problems.append(f'{total} bytes unpacked, over the {UNPACKED_MAX} limit')
    seen = {}
    folders = set()
    has_code = False
    for i in infos:
        n = i.filename
        parts = n.rstrip('/').split('/')
        if n.startswith('/') or '\\' in n or re.match(r'^[A-Za-z]:', n) or '..' in parts:
            problems.append(f'{n}: not a plain relative path')
        if parts[0] != pid:
            problems.append(f'{n}: outside the top-level folder {pid}/')
        if any(p in ('__MACOSX', '.DS_Store', '__pycache__') for p in parts):
            problems.append(f'{n}: __MACOSX/, .DS_Store or __pycache__/')
        if i.flag_bits & 0x1:
            problems.append(f'{n}: encrypted')
        mode = (i.external_attr >> 16) & 0o170000
        if mode not in (0, 0o100000, 0o040000):
            problems.append(f'{n}: not a regular file or folder')
        key = n.rstrip('/').lower()
        if key in seen:
            problems.append(f'{n}: repeats {seen[key]}')
        seen[key] = n
        if i.compress_size and i.file_size > RATIO_MAX * i.compress_size:
            problems.append(f'{n}: expands {i.file_size // i.compress_size} times, over {RATIO_MAX}')
        if n.endswith(('.py', '.mpy')):
            has_code = True
        if len(parts) >= 2 and not n.endswith('/'):
            if len(parts) == 2:
                top = parts[1]
                if not (top in ('package.json', 'README.md', 'THIRD-PARTY.md') or top.startswith(('LICENSE', 'NOTICE'))):
                    problems.append(f'{n}: not allowed at the top level')
            else:
                folders.add(parts[1])
    if sorted(folders) != sorted(entry['contains']):
        problems.append(f'folders {sorted(folders)}, contains {sorted(entry["contains"])}')
    unknown = [k for k in entry['contains'] if k not in KINDS]
    if unknown or len(set(entry['contains'])) != len(entry['contains']) or not entry['contains']:
        problems.append(f'contains {entry["contains"]}: unknown, repeated or empty')
    if has_code and not entry['hasCode']:
        problems.append('hasCode is false, with Python inside')
    try:
        pkg = json.loads(z.read(f'{pid}/package.json'))
    except KeyError:
        return problems + [f'no {pid}/package.json']
    for k in ('id', 'version', 'requires'):
        if pkg.get(k) != entry.get(k):
            problems.append(f'package.json {k} {json.dumps(pkg.get(k))}, index {json.dumps(entry.get(k))}')
    if sorted(pkg.get('contains', [])) != sorted(entry['contains']):
        problems.append(f'package.json contains {pkg.get("contains")}, index {entry["contains"]}')
    if pkg.get('formatVersion') != '1.0':
        problems.append('package.json formatVersion is not "1.0"')
    if pkg.get('hasCode') is not entry.get('hasCode'):
        problems.append(f'package.json hasCode {pkg.get("hasCode")}, index {entry.get("hasCode")}')
    return problems


def vkey(v):
    return tuple(int(x) for x in v.split('.'))


def check(out_dir):
    path = os.path.join(out_dir, 'index.json')
    if os.path.getsize(path) > INDEX_MAX:
        fail(f'{path}: over the {INDEX_MAX}-byte limit')
    with open(path, 'rb') as f:
        index = json.loads(f.read().decode('utf-8'))
    problems = []
    if index.get('formatVersion') != '1.0' or index.get('id') != INDEX_ID or not isinstance(index.get('serial'), int) \
            or index['serial'] < 0 or not index.get('name') or not isinstance(index.get('packages'), list):
        problems.append('index.json: formatVersion, id, name, serial or packages is wrong')
    ids = [p['id'] for p in index.get('packages', [])]
    if len(ids) != len(set(ids)):
        problems.append('index.json: a package id repeats')
    checked = 0
    for p in index.get('packages', []):
        vs = [v['version'] for v in p['versions']]
        if not vs or vs != sorted(vs, key=vkey, reverse=True) or len(vs) != len(set(vs)):
            problems.append(f'{p["id"]}: versions empty, repeated or not newest first')
        for v in p['versions']:
            entry = dict(v, id=p['id'])
            zpath = os.path.join(out_dir, f'{p["id"]}-{v["version"]}.zip')
            if not os.path.exists(zpath):
                print(f'package-index: check: {p["id"]} {v["version"]}: no zip here (an earlier publish), not checked')
                continue
            data = open(zpath, 'rb').read()
            if hashlib.sha256(data).hexdigest() != v['sha256'] or len(data) != v['size']:
                problems.append(f'{os.path.basename(zpath)}: sha256 or size differs from the index')
            if not v['url'].startswith('https://'):
                problems.append(f'{os.path.basename(zpath)}: url is not https')
            problems += [f'{os.path.basename(zpath)}: {x}' for x in zip_problems(data, entry)]
            checked += 1
    for x in problems:
        print('package-index: check: ' + x, file=sys.stderr)
    if problems:
        sys.exit(1)
    print(f'package-index: check: index.json serial {index["serial"]}, {len(ids)} packages, {checked} zips, all pass')


def build(argv):
    def opt(name, many=False):
        vals = [argv[i + 1] for i, a in enumerate(argv[:-1]) if a == name]
        return vals if many else (vals[-1] if vals else None)
    out_dir, url, previous = opt('--out'), opt('--url'), opt('--previous')
    clis = dict(c.split('=', 1) for c in opt('--compile', True))
    if not out_dir or not url:
        fail('build needs --out <dir> and --url <template> (where the zips are served: Mike\'s call)')
    if '{id}' not in url or '{version}' not in url or not url.startswith('https://'):
        fail('--url must be https and name {id} and {version}')
    out_dir = os.path.abspath(out_dir)
    if out_dir == ROOT or out_dir.startswith(ROOT + os.sep):
        fail(f'{out_dir} is inside the repository: build outside it')
    dirty = subprocess.run(['git', '--no-optional-locks', '-C', ROOT, 'status', '--porcelain'], check=True,
                           capture_output=True, text=True).stdout
    if dirty and '--allow-dirty' not in argv:
        fail('uncommitted changes: build from a clean checkout (--allow-dirty only to try it out)\n' + dirty)
    sets = sorted(d for d in os.listdir(ROOT) if os.path.isfile(os.path.join(ROOT, d, 'package.json')))
    missing = [s for s in sets if s not in clis]
    if missing:
        fail('no --compile <set>=<mjs> for ' + ', '.join(missing))
    problems = []
    for s in sets:
        problems += check_package_json(s, clis[s])
    if problems:
        fail('\n'.join(problems))
    prev = {'serial': -1, 'packages': []}
    if previous:
        with open(previous) as f:
            prev = json.load(f)
    prev_pkgs = {p['id']: p for p in prev['packages']}
    os.makedirs(out_dir, exist_ok=True)
    packages = []
    for s in sets:
        pkg = read_package_json(s)
        data = build_zip(s)
        zname = f'{s}-{pkg["version"]}.zip'
        with open(os.path.join(out_dir, zname), 'wb') as f:
            f.write(data)
        version = {'version': pkg['version'], 'requires': pkg['requires'], 'contains': pkg['contains'],
                   'hasCode': pkg['hasCode'], 'url': url.format(id=s, version=pkg['version']),
                   'sha256': hashlib.sha256(data).hexdigest(), 'size': len(data)}
        older = [v for v in prev_pkgs.get(s, {}).get('versions', []) if v['version'] != pkg['version']]
        same = [v for v in prev_pkgs.get(s, {}).get('versions', []) if v['version'] == pkg['version']]
        if same and same[0]['sha256'] != version['sha256']:
            fail(f'{s} {pkg["version"]} is already published with another sha256: raise its version')
        entry = {k: pkg[k] for k in ('id', 'name', 'summary', 'docs') if k in pkg}
        entry['versions'] = sorted([version] + older, key=lambda v: vkey(v['version']), reverse=True)
        packages.append(entry)
        print(f'package-index: {zname}: {len(data)} bytes, sha256 {version["sha256"]}')
    for pid, p in prev_pkgs.items():
        if pid not in sets:
            packages.append(p)
            print(f'package-index: {pid}: kept from --previous (no set here)')
    index = {'formatVersion': '1.0', 'id': INDEX_ID, 'name': INDEX_NAME, 'serial': prev['serial'] + 1,
             'packages': packages}
    with open(os.path.join(out_dir, 'index.json'), 'w', encoding='utf-8') as f:
        f.write(json.dumps(index, indent=2, ensure_ascii=False) + '\n')
    print(f'package-index: wrote {out_dir}/index.json, serial {index["serial"]}' +
          (' (FROM UNCOMMITTED CHANGES: not for publishing)' if dirty else ''))
    check(out_dir)
    print('package-index: not signed. Next, Mike: test, then catalogue_sign.py sign and verify (user guide, Signing).')


def main(argv):
    if len(argv) >= 2 and argv[0] == 'package-json' and '--compile' in argv:
        i = argv.index('--compile')
        if i + 1 >= len(argv):
            fail('--compile needs a path')
        package_json(argv[1], argv[i + 1], '--check' in argv)
        return
    if argv[:1] == ['build']:
        build(argv[1:])
        return
    if len(argv) == 2 and argv[0] == 'check':
        check(argv[1])
        return
    print('usage: python3 tools/package-index.py package-json <set> --compile <thingstudio-compile.mjs> [--check]\n'
          '       build --out <dir> --url <template> --compile <set>=<mjs> ... [--previous <index.json>] [--allow-dirty]\n'
          '       check <dir>',
          file=sys.stderr)
    sys.exit(2)


if __name__ == '__main__':
    main(sys.argv[1:])
