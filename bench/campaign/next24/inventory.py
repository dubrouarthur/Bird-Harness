"""Public metadata only, Python >=3.11. No environment, verifier, solution, trace, image layer or task execution."""
import argparse
import concurrent.futures
import csv
import hashlib
import io
import json
from pathlib import Path
import re
import sys
import time
import tomllib
import urllib.error
import urllib.request as web

HERE = Path(__file__).resolve().parent
HLB = 'b440a1d965b6a02f991521321de96a6c56d5c76d'
HLB_URL = f'https://huggingface.co/spaces/harness-hub/harness-leaderboard/raw/{HLB}/hlb/data/benchmarks.json'
HLB_SHA256 = 'e831d42e76e37a506683b833cb35b9a34341e9306c9d0caa955eb0bbbffde612'
PANEL_SHA256 = '3f6d47018c9b62fa9542441d32091e75e2fa5ed74805022688b0f614c5ef836e'
ROWS_SHA256 = 'f9e192766c4975ab8adfe3e33d9251528fff8d0050f02306ad4dc27c0902e11e'
REV = '0b9fabbb63b9104d678fe965e1632f2dd9eaa2ea'
REPO = 'datacurve-ai/deep-swe'
REGISTRY = 'https://public.ecr.aws'
IMAGE_PATH = 'd3j8x8q7/swe-bench-202605'
MEDIA = ('application/vnd.oci.image.manifest.v1+json', 'application/vnd.docker.distribution.manifest.v2+json')
DEVELOPMENT = {'tomlkit-toml-table-converters', 'mobly-grouped-test-barriers'}


class NoRedirect(web.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def get(url, headers=None):
    opener = web.build_opener(NoRedirect()) if headers else web.build_opener()
    for attempt in range(4):
        try:
            with opener.open(web.Request(url, headers=headers or {}), timeout=20) as r:
                raw = r.read(500001)
            break
        except urllib.error.HTTPError as error:
            if error.code not in {429, 502, 503, 504} or attempt == 3:
                raise
            delay = error.headers.get('Retry-After', '')
            delay = int(delay) if delay.isdigit() else 5 * 2**attempt
            if delay > 90:
                raise
            print(f'HTTP {error.code}, {url.split("/")[2]}, waiting {delay}s', file=sys.stderr)
            time.sleep(delay)
    if len(raw) > 500000:
        raise ValueError('unexpected metadata size')
    return raw


def require(condition, label):
    if not condition:
        raise ValueError(label)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def tree(rev):
    require(re.fullmatch('[a-f0-9]{40}', rev), 'invalid tree reference')
    data = json.loads(get(f'https://api.github.com/repos/{REPO}/git/trees/{rev}'))
    require(not data['truncated'] and (rev == REV or data['sha'] == rev), 'incomplete tree index')
    return {entry['path']: entry for entry in data['tree']}


def manifest(image, anonymous):
    base = f'public.ecr.aws/{IMAGE_PATH}:'
    require(image.startswith(base) and re.fullmatch('[a-zA-Z0-9._-]+', image[len(base):]), 'unexpected registry')
    headers = {'Authorization': 'Bearer ' + anonymous, 'Accept': ', '.join(MEDIA)}
    url = f'{REGISTRY}/v2/{IMAGE_PATH}/manifests/'
    time.sleep(1.0)
    raw = get(url + image[len(base):], headers)
    digest = 'sha256:' + sha(raw)
    time.sleep(1.0)
    require(get(url + digest, headers) == raw, 'tag and digest do not resolve to the same bytes')
    doc = json.loads(raw)
    require(doc['schemaVersion'] == 2 and doc['mediaType'] in MEDIA and doc['layers'], 'unsupported image manifest')
    layers = {}
    for layer in doc['layers']:
        require(re.fullmatch('sha256:[a-f0-9]{64}', layer['digest']) and layer['size'] > 0, 'invalid layer')
        layers[layer['digest']] = layer['size']
    return digest, layers


def collect():
    raw = get(HLB_URL)
    require(sha(raw) == HLB_SHA256, 'benchmark metadata changed')
    benchmark = json.loads(raw)['benchmarks']['deep-swe']
    require(benchmark['commit'] == REV and benchmark['repo'] == f'https://github.com/{REPO}.git'
            and benchmark['version'] == 'v1.1' and benchmark['network'] == 'enforced', 'unexpected protocol')
    full = benchmark['subsets']['full']
    selection = (HERE / 'selection.csv').read_bytes()
    require(sha(selection) == ROWS_SHA256, 'selection changed')
    rows = list(csv.DictReader(io.StringIO(selection.decode())))
    require(len(full) == 108 and len(rows) == len({r['task'] for r in rows}) == 12, 'unexpected population')
    task_tree = tree(REV)['tasks']['sha']
    root = tree(task_tree)
    # Anonymous public registry discovery only. No account credential is used or written.
    public = json.loads(get(f'{REGISTRY}/token/?service=public.ecr.aws&scope=repository:{IMAGE_PATH}:pull'))['token']

    def inspect(row):
        t = row['task']
        require(t in full and t not in benchmark['excluded'] and t not in benchmark['removed']
                and row['stratum'] == benchmark['task_strata'][t], 'ineligible task')
        # Nonrecursive: only the opaque tests directory ID is recorded.
        task_id = root[t]['sha']
        refs = tree(task_id)
        require(refs['tests']['type'] == refs['environment']['type'] == 'tree', 'expected separate trees')
        environment = tree(refs['environment']['sha'])
        require(environment['Dockerfile']['type'] == 'blob', 'missing Dockerfile')
        raw = get(f'https://raw.githubusercontent.com/{REPO}/{REV}/tasks/{t}/task.toml')
        blob = hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw, usedforsecurity=False).hexdigest()
        require(blob == refs['task.toml']['sha'], 'task metadata hash mismatch')
        data = tomllib.loads(raw.decode())
        meta, agent, ver, env = (data[key] for key in ('metadata','agent','verifier','environment'))
        require(meta['task_id'] == t and meta['language'] == row['stratum'], 'wrong task')
        require(agent['network_mode'] == ver['network_mode'] == 'no-network'
                and ver['environment_mode'] == 'separate', 'unexpected network or verifier mode')
        collect = ver['collect']
        commit = meta['base_commit_hash']
        require(re.fullmatch('[0-9a-f]{40}', commit) and len(collect) == 1
                and f'git diff --binary {commit} HEAD > /logs/artifacts/model.patch' in collect[0]['command'],
                'unexpected patch transfer')
        image = env['docker_image']
        digest, layers = manifest(image, public)
        resources = ('cpus', 'memory_mb', 'storage_mb', 'build_timeout_sec')
        result = dict(task=t, language=meta['language'], prior_development=t in DEVELOPMENT, repository=meta['repository_url'],
                      base=commit, task_tree=task_id, task_sha256=sha(raw), instruction_blob=refs['instruction.md']['sha'],
                      environment_tree=refs['environment']['sha'], dockerfile_blob=environment['Dockerfile']['sha'],
                      verifier_tree=refs['tests']['sha'], agent_s=agent['timeout_sec'], collect_s=collect[0]['timeout_sec'],
                      verifier_s=ver['timeout_sec'], agent_environment={k: env[k] for k in resources},
                      verifier_environment={k: ver['environment'][k] for k in resources},
                      image=image, digest=digest, compressed_bytes=sum(layers.values()))
        print(t, digest[:19], result['compressed_bytes'], file=sys.stderr, flush=True)
        return result, layers

    unique = {}
    tasks = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as pool:
        for record,layers in pool.map(inspect, rows):
            tasks.append(record)
            for key, size in layers.items():
                require(key not in unique or unique[key] == size, 'inconsistent size')
                unique[key] = size
    return dict(harness_hub=HLB_URL, harness_hub_sha256=HLB_SHA256, source_panel_sha256=PANEL_SHA256,
                selection_sha256=ROWS_SHA256, benchmark_commit=REV, tasks_tree=task_tree,
                network='no-network', verifier='separate', unique_compressed_layer_bytes=sum(unique.values()),
                summed_compressed_layer_bytes=sum(t['compressed_bytes'] for t in tasks), tasks=tasks)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='Compare live metadata to inventory.json')
    args = parser.parse_args()
    inventory = collect()
    if args.check:
        require(json.loads((HERE/'inventory.json').read_text()) == inventory, 'metadata drift')
        print('12 matching records')
    else:
        print(json.dumps(inventory, indent=2))
