"""Builds assets/commits.svg (maroon/cream contribution card) from GitHub's GraphQL API.
Run by .github/workflows/commits.yml. Needs env GH_TOKEN. Usage: python scripts/make_commits_svg.py [--demo-empty]"""
import os, sys, json, datetime, urllib.request

USER = "monishms2128"
OUT = os.path.join(os.path.dirname(__file__), "..", "assets", "commits.svg")
LEVEL = ["#EFE9E4", "#EDC3C6", "#D77077", "#B3202A", "#7D141C"]

def fetch():
    q = """query($u:String!){user(login:$u){contributionsCollection{totalCommitContributions
      contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"""
    req = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": q, "variables": {"u": USER}}).encode(),
        headers={"Authorization": "bearer " + os.environ["GH_TOKEN"], "Content-Type": "application/json"})
    d = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]
    cal = d["contributionCalendar"]
    return cal["weeks"], cal["totalContributions"], d["totalCommitContributions"]

def level(c, mx):
    if c <= 0: return 0
    r = c / max(mx, 1)
    return 1 if r <= .25 else 2 if r <= .5 else 3 if r <= .75 else 4

def streaks(days):
    cur = best = run = 0
    for _, c in days:
        run = run + 1 if c > 0 else 0
        best = max(best, run)
    # current streak: walk back from the last day (allow today to be empty)
    i = len(days) - 1
    if i >= 0 and days[i][1] == 0: i -= 1
    while i >= 0 and days[i][1] > 0: cur += 1; i -= 1
    return cur, best

def build(weeks, total, commits, placeholder=False):
    days = [(d["date"], d["contributionCount"]) for w in weeks for d in w["contributionDays"]]
    mx = max([c for _, c in days] + [1])
    cur, best = streaks(days)
    active = sum(1 for _, c in days if c > 0)
    W, H, cell, gap, x0, y0 = 1000, 262, 13, 3, 76, 112
    cells = []
    for wi, w in enumerate(weeks):
        for di, d in enumerate(w["contributionDays"]):
            x, y = x0 + wi * (cell + gap), y0 + di * (cell + gap)
            c = d["contributionCount"]
            cells.append(f'<rect class="c" style="animation-delay:{wi*0.035:.2f}s" x="{x}" y="{y}" width="{cell}" height="{cell}" rx="3" fill="{LEVEL[level(c, mx)]}"><title>{d["date"]}: {c}</title></rect>')
    last = weeks[-1]["contributionDays"][-1] if weeks else None
    pulse = ""
    if last and weeks:
        x = x0 + (len(weeks) - 1) * (cell + gap) + cell / 2
        y = y0 + (len(last and weeks[-1]["contributionDays"]) - 1) * (cell + gap) + cell / 2
        pulse = f'<circle class="pu" cx="{x}" cy="{y}" r="7" fill="none" stroke="#B3202A" stroke-width="2"/>'
    months = ""
    prev = None
    for wi, w in enumerate(weeks):
        m = datetime.date.fromisoformat(w["contributionDays"][0]["date"]).strftime("%b")
        if m != prev and wi < len(weeks) - 2:
            months += f'<text x="{x0 + wi*(cell+gap)}" y="{y0-10}" class="m">{m}</text>'
        prev = m
    dl = "".join(f'<text x="{x0-14}" y="{y0 + i*(cell+gap) + 10}" class="m" text-anchor="end">{n}</text>' for i, n in [(1, "Mon"), (3, "Wed"), (5, "Fri")])
    legend = "".join(f'<rect x="{800 + i*18}" y="{y0 + 7*(cell+gap) + 14}" width="13" height="13" rx="3" fill="{c}"/>' for i, c in enumerate(LEVEL))
    stats = [(str(total), "CONTRIBUTIONS"), (str(commits), "COMMITS"), (f"{cur} d", "CURRENT STREAK"), (f"{best} d", "LONGEST STREAK"), (str(active), "ACTIVE DAYS")]
    if placeholder: stats = [(stats[0][0], stats[0][1])] + [("—", l) for _, l in stats[1:]]
    st = "".join(f'<g class="s" style="animation-delay:{.15*i+.2:.2f}s"><text x="{70+i*186}" y="68" class="n">{v}</text><text x="{70+i*186}" y="88" class="l">{l}</text></g>' for i, (v, l) in enumerate(stats))
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub commit activity: {total} contributions in the last year">
<style>
text{{font-family:Poppins,'Segoe UI',Helvetica,Arial,sans-serif}}
.n{{font-size:30px;font-weight:700;fill:#B3202A}} .l{{font-size:11px;font-weight:600;letter-spacing:1.6px;fill:#656B78}} .m{{font-size:11px;fill:#656B78}}
.c{{opacity:0;transform-box:fill-box;transform-origin:center;animation:pop .5s ease forwards}}
@keyframes pop{{0%{{opacity:0;transform:scale(.2)}}70%{{opacity:1;transform:scale(1.25)}}100%{{opacity:1;transform:scale(1)}}}}
.s{{opacity:0;animation:up .7s ease forwards}} @keyframes up{{from{{opacity:0;transform:translateY(10px)}}to{{opacity:1;transform:none}}}}
.pu{{transform-box:fill-box;transform-origin:center;animation:ring 2s ease-out 2.6s infinite;opacity:0}}
@keyframes ring{{0%{{opacity:.9;transform:scale(.6)}}100%{{opacity:0;transform:scale(2.2)}}}}
</style>
<rect x=".75" y=".75" width="{W-1.5}" height="{H-1.5}" rx="24" fill="#FFFFFF" stroke="#E3DDD6" stroke-width="1.5"/>
{st}
{months}{dl}
{''.join(cells)}
{pulse}
<text x="{x0}" y="{y0 + 7*(cell+gap) + 25}" class="m">Updated automatically every day</text>
<text x="780" y="{y0 + 7*(cell+gap) + 25}" class="m" text-anchor="end">Less</text>{legend}<text x="{800+5*18+4}" y="{y0 + 7*(cell+gap) + 25}" class="m">More</text>
</svg>'''

if __name__ == "__main__":
    if "--demo-empty" in sys.argv:
        start = datetime.date.today() - datetime.timedelta(days=370)
        start -= datetime.timedelta(days=(start.weekday() + 1) % 7)
        weeks = [{"contributionDays": [{"date": (start + datetime.timedelta(days=7*w+d)).isoformat(), "contributionCount": 0} for d in range(7)]} for w in range(53)]
        svg = build(weeks, 168, 0, placeholder=True)
    else:
        w, t, c = fetch(); svg = build(w, t, c)
    open(OUT, "w", encoding="utf-8").write(svg); print("wrote", OUT)
