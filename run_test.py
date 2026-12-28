#!/usr/bin/env python3
"""實測 Claude cloud session 同時 30 路：先跑 1 路基準，再平行開 30 路。"""
import concurrent.futures, json, os, re, subprocess, time

REPO = 't1ina2003/261228_Cloud_Session_Test_TW'
ENV = dict(os.environ, PATH=os.path.expanduser('~/.local/bin') + ':' + os.environ['PATH'])
ANSI = re.compile(r'\x1b\[[0-9;?]*[a-zA-Z]|\x1b\][^\x07]*\x07')

def prompt(lane):
    return (f"Run exactly this one command and nothing else, do not explore the repo: "
            f"python3 task.py {lane} && git add results/lane-{lane}.txt && "
            f"git commit -m lane-{lane}-result. Then reply with only the command output.")

def launch(lane):
    t0 = time.time()
    cmd = f'claude --cloud "{prompt(lane)}" --model haiku --effort low'
    try:
        r = subprocess.run(['script', '-qec', cmd, '/dev/null'],
                           capture_output=True, text=True, timeout=180, env=ENV)
        out = ANSI.sub('', r.stdout + r.stderr)
    except subprocess.TimeoutExpired:
        out = 'TIMEOUT'
    m = re.search(r'session_[A-Za-z0-9]+', out)
    return {'lane': lane, 'launch_start': t0, 'launch_end': time.time(),
            'session': m.group(0) if m else None,
            'error': None if m else out.strip()[-400:]}

def gh(path):
    r = subprocess.run(['gh', 'api', path], capture_output=True, text=True, env=ENV)
    return json.loads(r.stdout) if r.returncode == 0 and r.stdout.strip() else None

def monitor(lanes, deadline_s=1200):
    """等每個 lane 的結果檔出現在它的 branch 上，回傳完成時間與運算秒數。"""
    done, branches = {}, {}
    t_end = time.time() + deadline_s
    while len(done) < len(lanes) and time.time() < t_end:
        data = gh(f'repos/{REPO}/branches?per_page=100') or []
        for b in data:
            m = re.match(r'claude/lane-(\d+)-result', b['name'])
            if m and m.group(1) in lanes and m.group(1) not in done:
                branches[m.group(1)] = b['name']
        for lane, br in list(branches.items()):
            if lane in done:
                continue
            c = gh(f'repos/{REPO}/contents/results/lane-{lane}.txt?ref={br}')
            if c and c.get('content'):
                import base64
                txt = base64.b64decode(c['content']).decode()
                cm = re.search(r'compute_seconds ([\d.]+)', txt)
                done[lane] = {'branch': br, 'done_at': time.time(),
                              'compute_seconds': float(cm.group(1)) if cm else None}
                print(f'  lane {lane} done ({len(done)}/{len(lanes)})', flush=True)
        if len(done) < len(lanes):
            time.sleep(5)
    return done

results = {}

print('=== Phase A: 單路基準 (lane 00) ===', flush=True)
a = launch('00')
print('launched', a['session'], f"{a['launch_end']-a['launch_start']:.1f}s", flush=True)
done_a = monitor(['00'])
a.update(done_a.get('00', {}))
a['total_s'] = a['done_at'] - a['launch_start'] if 'done_at' in a else None
results['baseline'] = a
print('baseline total', a['total_s'], 'compute', a.get('compute_seconds'), flush=True)

print('=== Phase B: 平行 30 路 (lane 01-30) ===', flush=True)
lanes = [f'{i:02d}' for i in range(1, 31)]
t0 = time.time()
with concurrent.futures.ThreadPoolExecutor(max_workers=10) as ex:
    launched = list(ex.map(launch, lanes))
t_launched = time.time()
ok = [x for x in launched if x['session']]
print(f'launched {len(ok)}/30 in {t_launched-t0:.1f}s', flush=True)
for x in launched:
    if not x['session']:
        print('FAILED lane', x['lane'], x['error'], flush=True)
done_b = monitor(lanes)
t_done = time.time()
for x in launched:
    x.update(done_b.get(x['lane'], {}))
    x['total_s'] = x['done_at'] - x['launch_start'] if 'done_at' in x else None
results['parallel'] = {
    'launch_wall_s': t_launched - t0,
    'total_wall_s': t_done - t0,
    'launched_ok': len(ok),
    'completed': len(done_b),
    'lanes': launched,
}
json.dump(results, open('test_results.json', 'w'), indent=1)
print(json.dumps({k: v for k, v in results['parallel'].items() if k != 'lanes'}, indent=1))
print('baseline total_s', a['total_s'], 'compute', a.get('compute_seconds'))
