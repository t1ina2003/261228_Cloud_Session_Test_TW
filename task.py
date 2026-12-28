import hashlib, sys, time, pathlib
lane = sys.argv[1]
t0 = time.time()
h = hashlib.pbkdf2_hmac('sha256', f'lane-{lane}'.encode(), b'cloud-session-test', 130_000_000)
dt = time.time() - t0
pathlib.Path('results').mkdir(exist_ok=True)
pathlib.Path(f'results/lane-{lane}.txt').write_text(
    f'lane {lane}\nhash {h.hex()[:16]}\ncompute_seconds {dt:.1f}\n')
print(f'lane {lane} done in {dt:.1f}s')
