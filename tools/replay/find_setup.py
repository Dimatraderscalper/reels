import json, glob, sys, os, datetime as dt
def load15(iv='15m'):
    rows = []
    for f in glob.glob(os.path.join(os.environ.get('REPLAY_DATA', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'data')), f'k{iv}_*.json')):
        rows += json.load(open(f))
    rows = sorted({r[0]: r for r in rows}.values(), key=lambda r: r[0])
    return [dict(t=r[0], o=float(r[1]), h=float(r[2]), l=float(r[3]), c=float(r[4]), v=float(r[5])) for r in rows]
def find(B):
    n = len(B); out = []
    sw = [i for i in range(3, n-3) if B[i]['l'] == min(b['l'] for b in B[i-3:i+4])]
    for ai, a in enumerate(sw):
        for b in sw[ai+1:]:
            if b - a < 6: continue
            if b - a > 60: break
            la, lb = B[a]['l'], B[b]['l']; eq = min(la, lb)
            if abs(la-lb)/la > 0.0025: continue
            if min(x['l'] for x in B[a+1:b]) < eq: continue
            s = None
            for j in range(b+1, min(n, b+40)):
                if B[j]['l'] < eq: s = j; break
            if s is None or B[s]['c'] <= eq: continue
            depth = (eq - B[s]['l'])/eq
            if not (0.0003 < depth < 0.012): continue
            H = max(x['h'] for x in B[b:s+1])
            k = next((j for j in range(s+1, min(n, s+30)) if B[j]['c'] > H), None)
            if k is None or min(x['l'] for x in B[s+1:k+1]) < B[s]['l']: continue
            lo = B[s]['l']; hi = max(x['h'] for x in B[s:k+1]); t = None
            for j in range(k+1, min(n, k+40)):
                entry = lo + 0.5*(hi-lo)
                if B[j]['l'] <= entry: t = j; break
                hi = max(hi, B[j]['h'])
            if t is None: continue
            entry = lo + 0.5*(hi-lo); sl = lo
            if B[t]['l'] <= sl: continue
            highs = sorted(B[j]['h'] for j in range(max(3, a-60), s) if B[j]['h'] == max(x['h'] for x in B[j-3:j+4]) and B[j]['h'] > hi)
            tp = next((h for h in highs if (h-entry)/(entry-sl) >= 1.5), None)
            if tp is None: continue
            R = (tp-entry)/(entry-sl)
            if not (1.5 <= R <= 8): continue
            res = None
            for j in range(t+1, min(n, t+90)):
                if B[j]['l'] <= sl: res = ('SL', j); break
                if B[j]['h'] >= tp: res = ('TP', j); break
            if not res or res[0] != 'TP': continue
            out.append(dict(a=a, b=b, s=s, k=k, t=t, e=res[1], eq=eq, lo=lo, hi=hi, entry=entry, sl=sl, tp=tp, R=R, H=H))
    return out
if __name__ == '__main__':
    B = load15(sys.argv[1] if len(sys.argv)>1 else '15m'); print(len(B), 'bars', dt.datetime.utcfromtimestamp(B[0]['t']/1000), '→', dt.datetime.utcfromtimestamp(B[-1]['t']/1000))
    seen = set()
    for c in find(B):
        if c['s'] in seen: continue
        seen.add(c['s']); f = lambda i: (dt.datetime.utcfromtimestamp(B[i]['t']/1000)+dt.timedelta(hours=7)).strftime('%d.%m %H:%M')
        print(f"eq {f(c['a'])}/{f(c['b'])} {c['eq']:.0f} sweep {f(c['s'])} {c['lo']:.0f} bos {f(c['k'])} entry {f(c['t'])} {c['entry']:.0f} tp {f(c['e'])} {c['tp']:.0f} R={c['R']:.2f} span={c['e']-c['a']}")
