"""Checks shared by offline builds and Actions."""
from collections import defaultdict
from pathlib import Path
import os

GROUPS = ('AI', 'Broker', 'Crypto', 'FinTech', 'Finance-US', 'Finance-HK')


def business(folder, valid):
    rules = {}
    for group in GROUPS:
        domains = set()
        for line in (folder / (group + '.list')).read_text().splitlines():
            if not line or line.startswith('#'):
                continue
            kind, host, *_ = line.lower().split(',')
            if kind in ('ip-cidr', 'ip-cidr6'):
                continue
            if kind not in ('domain', 'domain-suffix') or not valid(host):
                raise ValueError('Unexpected entry in ' + group)
            domains.add((host, kind == 'domain-suffix'))
        if not domains:
            raise ValueError('Empty list: ' + group)
        rules[group] = domains
    return rules


def encode(rule):
    host, suffix = rule
    return ('.' if suffix else '') + host


def provenance(inputs):
    index = defaultdict(set)
    for key, (rules, _) in inputs.items():
        for rule in rules:
            index[encode(rule)].add(key)
    return index


def read_index(path, metadata):
    old = {key: set() for key in metadata}
    for row in path.read_text().splitlines():
        domain, keys = row.split()
        for key in keys.split(','):
            old[key].add(domain)
    if any(len(old[k]) != metadata[k]['accepted'] for k in old):
        raise ValueError('Source baseline inconsistent with sources.json')
    return old


def changes(label, before, after, report, errors, limit=3000):
    added, removed = after - before, before - after
    report.append(f'| {label} | {len(after)} | +{len(added)} | -{len(removed)} |')
    if len(added) + len(removed) > limit:
        errors.append(label + ' change exceeds ' + str(limit))
    return added, removed


def section(report, title, rows):
    rows = sorted(rows)
    report.extend(['', f'### {title} ({len(rows)})', ''])
    report.extend('    ' + row for row in rows[:150])
    if len(rows) > 150:
        report.append('First 150 shown.')


def summary(report, errors):
    status = 'Blocked: ' + ', '.join(errors) if errors else 'Validation passed.'
    text = '\n'.join(report + ['', status]) + '\n'
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with Path(os.environ['GITHUB_STEP_SUMMARY']).open('a') as stream:
            stream.write(text)
    print(text)
    if errors:
        raise ValueError('; '.join(errors))


def serialize(index):
    return ''.join(key + ' ' + ','.join(sorted(index[key])) + '\n' for key in sorted(index))
