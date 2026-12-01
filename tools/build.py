# -*- coding: utf-8 -*-
import json, re, os, html, datetime, zoneinfo, shutil, sys
sys.path.insert(0, os.path.dirname(__file__))
from data import *
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.environ.get("OUT", os.path.dirname(HERE))  # repo root (tools/..)
TZ = zoneinfo.ZoneInfo("Pacific/Auckland")
UPDATED = "Wednesday 2 December 2026, 8:45am (NZDT)"
e = html.escape
MONTHS = "January February March April May June July August September October November December".split()

def fmtdate(d):
    p = d.split("-")
    if len(p) == 3: return f"{int(p[2])} {MONTHS[int(p[1])-1]} {p[0]}"
    if len(p) == 2: return f"{MONTHS[int(p[1])-1]} {p[0]}"
    return d

# ---- quotes
Q = {}
for l in open(os.path.join(HERE, "quotes.jsonl")):
    x = json.loads(l)
    if x["p"] not in P: continue
    m = re.search(r"x\.com/[^/]+/status/(\d+)", x["u"])
    if m:
        ts = ((int(m.group(1)) >> 22) + 1288834974657) / 1000
        x["d"] = datetime.datetime.fromtimestamp(ts, TZ).strftime("%Y-%m-%d")
        x["s"] = "X post"
    x["q"] = x["q"].strip()
    Q.setdefault(x["p"], [])
    if any(y["q"] == x["q"] for y in Q[x["p"]]): continue
    Q[x["p"]].append(x)
for k in Q:
    Q[k].sort(key=lambda x: x["d"], reverse=True)
    if len(Q[k]) > 8:  # keep every quote from the newest date, then a spread of older ones
        newest = Q[k][0]["d"]
        pinned = [x for x in Q[k] if x["d"] == newest][:8]
        rest = [x for x in Q[k] if x["d"] != newest]
        need = 8 - len(pinned)
        if need <= 0:
            Q[k] = pinned
        elif len(rest) <= need:
            Q[k] = pinned + rest
        else:
            idx = sorted(set(round(i * (len(rest) - 1) / max(need - 1, 1)) for i in range(need)))
            chosen = [rest[i] for i in idx]
            for x in rest:
                if len(chosen) >= need:
                    break
                if x not in chosen:
                    chosen.append(x)
            Q[k] = pinned + chosen[:need]

def srcname(u):
    h = re.sub(r"^https?://(www\.)?", "", u).split("/")[0]
    return {"rnz.co.nz":"RNZ","1news.co.nz":"1News","x.com":"X","en.wikipedia.org":"Wikipedia","nzherald.co.nz":"NZ Herald",
            "thespinoff.co.nz":"The Spinoff","newsroom.co.nz":"Newsroom","scoop.co.nz":"Scoop","national.org.nz":"National Party",
            "labour.org.nz":"Labour Party","greens.org.nz":"Green Party","teaonews.co.nz":"Te Ao Māori News","govt.nz":"govt.nz",
            "vote.nz":"Vote.nz","farmersweekly.co.nz":"Farmers Weekly","odt.co.nz":"ODT","pmn.co.nz":"Pacific Media Network",
            "interest.co.nz":"interest.co.nz","asiapacificreport.nz":"Asia Pacific Report","community.scoop.co.nz":"Scoop",
            "newzeal.org.nz":"NewZeal","act.org.nz":"ACT Party","silvereye.co.nz":"Silvereye","democracyproject.org.nz":"Democracy Project","times.co.nz":"Times Media","linkedin.com":"LinkedIn","newswire.nz":"newswire.nz","bbc.com":"BBC","bbc.co.uk":"BBC","youtube.com":"YouTube","youtu.be":"YouTube","electionresults.govt.nz":"Electoral Commission","media.election.net.nz":"Electoral Commission"}.get(h, h)

ALLPARTIES = PARTIES + OUTSIDE
PARTY = {p["id"]: p for p in ALLPARTIES}

def page(title, body, depth=0, desc="", body_class=""):
    r = "../" * depth
    nav = "".join(f'<li><a href="{r}parties/{p["id"]}.html">{e(p["short"])}</a></li>' for p in ALLPARTIES)
    bc = f' class="{body_class}"' if body_class else ""
    return f"""<!doctype html>
<html lang="en-NZ"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)} · NZ Politics 2026: What They Actually Said</title>
<meta name="description" content="{e(desc or 'Non-partisan profiles of New Zealand political parties and politicians ahead of the 7 November 2026 election, built on sourced direct quotes.')}">
<link rel="stylesheet" href="{r}assets/style.css"></head>
<body{bc}><a class="skip" href="#main">Skip to content</a>
<header class="site"><div class="wrap"><a class="brand" href="{r}index.html">NZ Politics 2026 <span>What they actually said</span></a>
<nav aria-label="Main"><ul><li><a href="{r}index.html">Home</a></li>{nav}<li><a href="{r}sources.html">Sources &amp; method</a></li></ul></nav></div></header>
<main id="main" class="wrap">{body}</main>
<footer class="site"><div class="wrap"><p>Last updated {UPDATED}. Independent and non-partisan research compilation. Not affiliated with any party or media outlet.
Quotes are reproduced from the linked sources. Always check the original. <a href="{r}sources.html">Methodology &amp; sources</a> · <a href="{r}data/profiles.json">Data (JSON)</a> · <a href="https://github.com/hexcodex-cyber/nz-politics">Source on GitHub</a></p></div></footer>
</body></html>"""

def link(u, label=None):
    return f'<a href="{e(u)}" rel="noopener" target="_blank">{e(label or srcname(u))}</a>'

def items(lst):
    return "<ul class='facts'>" + "".join(f"<li>{t} <span class='src'>[{link(u)}]</span></li>" for t, u in lst) + "</ul>"

def initials(n):
    return "".join(w[0] for w in n.split()[:2] if w[0].isalpha()).upper()

def pnote(u):
    n = POLL_NOTES.get(u)
    return f' <abbr title="{e(n)}">‡</abbr>' if n else ''

def poll_rows(pid):
    rows = ""
    for name, fw, pub, u, ver, d in POLLS:
        v = d.get(pid)
        if v is None: continue
        rows += f"<tr><td>{link(u, name)}{pnote(u)}{'' if ver else ' <abbr title=\"Figures taken from the Wikipedia polling table, not checked against the pollster release\">†</abbr>'}</td><td>{e(fw)}</td><td class='num'>{v:g}%</td></tr>"
    return rows

def person_card(pid, depth):
    p = P[pid]; r = "../" * depth
    n = len(Q.get(pid, []))
    return f"""<li class="pcard"><a href="{r}people/{pid}.html"><span class="avatar" aria-hidden="true">{initials(p['name'])}</span>
<span><strong>{e(p['name'])}</strong><br><span class="muted">{e(p['role'])}</span><br><span class="tag">{n} sourced quote{'s' if n!=1 else ''}</span></span></a></li>"""

def write(path, s):
    full = os.path.join(OUT, path); os.makedirs(os.path.dirname(full), exist_ok=True)
    open(full, "w").write(s)

for d in ("parties", "people", "assets", "data"):
    shutil.rmtree(os.path.join(OUT, d), ignore_errors=True)
os.makedirs(OUT + "/assets"); os.makedirs(OUT + "/data")
shutil.copy(os.path.join(HERE, "style.css"), OUT + "/assets/style.css")

# ---- index
RESULTS = json.load(open(os.path.join(HERE, "results.json")))

def _fmt_int(n):
    return f"{int(n):,}"

def dash_home():
    R = RESULTS
    by_id = {p["id"]: p for p in ALLPARTIES}
    max_pct = max(x["vote_pct"] for x in R["parties"]) or 1
    parl, maj, overhang = R["parliament"], R["majority"], R["overhang"]
    totals = {rp["id"]: rp for rp in R["parties"]}
    nat, act, nzf = totals["national"], totals["act"], totals["nzfirst"]
    right = nat["seats"] + act["seats"] + nzf["seats"]
    left = totals["labour"]["seats"] + totals["greens"]["seats"] + totals["tpm"]["seats"]
    opp = totals["opportunity"]["seats"]
    leftopp = left + opp
    def shy(n):
        if n > maj: return f"{n - maj} over"
        if n == maj: return "bare majority"
        return f"{maj - n} short"
    buffer = shy(right)
    if right > maj:
        buffer_long = f"{right - maj} above majority"
    elif right == maj:
        buffer_long = "bare majority"
    else:
        buffer_long = f"{maj - right} short of majority"
    dark_text = {"act", "opportunity"}
    rows = ""
    mosaic = ""
    track = ""
    grid = ""
    for rp in R["parties"]:
        p = by_id[rp["id"]]
        w = 100 * rp["vote_pct"] / max_pct
        ink = "#14200a" if rp["id"] in dark_text else "#fff"
        rows += (
            f'<li class="dash-row" style="--pc:{p["colour"]};--ink:{ink}">'
            f'<a href="parties/{p["id"]}.html">'
            f'<span class="dash-name">{e(p["short"])}</span>'
            f'<span class="dash-barwrap"><span class="dash-bar" style="--w:{w:.2f}%"></span></span>'
            f'<span class="dash-pct">{rp["vote_pct"]:g}%</span>'
            f'<span class="dash-seats"><strong>{rp["seats"]}</strong>'
            f'<span class="dash-split">{_fmt_int(rp["votes"])} votes · {rp["electorate"]} electorate · {rp["list"]} list</span></span>'
            f'</a></li>'
        )
        mosaic += "".join(
            f'<span class="seat" style="background:{p["colour"]}" title="{e(p["short"])}"></span>'
            for _ in range(rp["seats"])
        )
        track += (
            f'<span class="seg" style="width:{100 * rp["seats"] / parl:.3f}%;background:{p["colour"]};color:{ink}" '
            f'title="{e(p["short"])} {rp["seats"]} seats">{rp["seats"]}</span>'
        )
        grid += (
            f'<li class="party" style="--pc:{p["colour"]}"><a href="parties/{p["id"]}.html">'
            f'<h3>{e(p["short"])}</h3>'
            f'<p class="status">{rp["vote_pct"]:g}% · {rp["seats"]} seats</p>'
            f'<p class="muted">{_fmt_int(rp["votes"])} votes · {rp["electorate"]} electorate · {rp["list"]} list</p></a></li>'
        )
    maj_pos = 100 * maj / parl
    src = link(R["source_url"], R["source_name"])
    races = R.get("tight_races") or []

    def race_card(race):
        lp = by_id.get(race["leader_party"], {})
        tp = by_id.get(race.get("trailer_party") or "", {})
        colour = lp.get("colour", "#888")
        trail = ""
        if race.get("trailer"):
            tshort = tp.get("short") or ""
            trail = f'<span class="dash-trail">ahead of {e(race["trailer"])} ({e(tshort)})</span>'
        note = ""
        if race.get("note"):
            note = f'<span class="dash-race-note">{e(race["note"])}</span>'
        official = R.get("count") == "official"
        meta = "official count" if official else f'{race["places_pct"]:g}% of places in'
        return (
            f'<li class="dash-race" style="--pc:{colour}">'
            f'<span class="dash-race-elect">{e(race["electorate"])}</span>'
            f'<span class="dash-race-margin">{_fmt_int(race["margin"])} <small>votes</small></span>'
            f'<span class="dash-race-lead">{e(race["leader"])} · {e(lp.get("short", ""))}</span>'
            f'{trail}'
            f'{note}'
            f'<span class="dash-race-meta">{meta}</span>'
            f'</li>'
        )

    def race_section(sid, title, note, items):
        if not items:
            return ""
        el_src = link(R.get("electorates_source_url") or R["source_url"], R.get("source_name") or "Electoral Commission")
        cards = "".join(race_card(r) for r in items)
        return (
            f'<section aria-labelledby="{sid}"><h2 id="{sid}">{e(title)}</h2>'
            f'<p class="dash-note">{note} Source: {el_src}.</p>'
            f'<ul class="dash-races">{cards}</ul></section>'
        )

    nat_races = [r for r in races if r.get("leader_party") == "national" or r.get("trailer_party") == "national"]
    other_races = [r for r in races if r not in nat_races]
    official = R.get("count") == "official"
    if official:
        nat_note = "Official margins in electorates National won or contested, including seats that flipped on the official count. These results can still change if a judicial recount is granted. Because National has no list seats, a lost electorate shrinks both National and parliament."
        other_note = "Official margins in other watched or close electorates, including seats that flipped on the official count. These results can still change if a judicial recount is granted."
        nat_title = "National seats and close official races"
        other_title = "Other official electorate results to watch"
    else:
        nat_note = "Leads of under 1,000 votes in seats National is contesting. These are current leads, not confirmed wins, and special votes are not included. Because National has no list seats, a lost electorate shrinks both National and parliament."
        other_note = "Leads of under 1,000 votes that do not change National's electorate total. These are current leads, not confirmed wins, and special votes are not included."
        nat_title = "National electorates still close"
        other_title = "Other tight electorate races"
    nat_html = race_section("nat-races", nat_title, nat_note, nat_races)
    other_html = race_section("tight", other_title, other_note, other_races)
    devs = R.get("developments") or []
    dev_html = ""
    if devs:
        dev_items = ""
        for d in devs:
            dsrc = link(d["url"], d.get("source") or srcname(d["url"]))
            dev_items += (
                f'<li><time datetime="{e(d["date"])}">{fmtdate(d["date"])}</time>'
                f'<p>{e(d["text"])} <span class="src">[{dsrc}]</span></p></li>'
            )
        intro = R.get("developments_intro") or ""
        title = R.get("developments_title") or "Since election night"
        intro_p = f'<p class="dash-note">{e(intro)}</p>' if intro else ""
        dev_html = (
            f'<section aria-labelledby="since"><h2 id="since">{e(title)}</h2>'
            f'{intro_p}<ul class="dash-dev">{dev_items}</ul></section>'
        )

    kicker = R.get("kicker") or ("Official results · Friday 27 November 2026" if official else "Final preliminary count · special votes still to come")
    if official:
        dash_sub = f'{_fmt_int(R["party_votes"])} party votes · {e(R["as_at_label"])}'
    else:
        dash_sub = f'{R["places_pct"]:g}% of voting places in · {_fmt_int(R["party_votes"])} party votes · {e(R["as_at_label"])}'
    focus_note = R.get("focus_note") or "The right's path is National's electorate seats plus ACT plus NZ First. National has no list MPs, so each electorate it loses shrinks both National and the House."
    opp_tag = R.get("opportunity_tag") or ("needed by the right to govern" if right < maj else "not needed by the right")
    return f"""<section class="dash-hero">
<p class="kicker">{e(kicker)}</p>
<h1>What decides the government</h1>
<p class="dash-sub">{dash_sub}</p>
<p class="dash-note">{e(R["source_note"])} Source: {src}.</p>
</section>
{dev_html}
<section class="dash-focus" aria-labelledby="focus">
<h2 id="focus">What matters now</h2>
<p class="dash-note">{e(focus_note)}</p>
<ul class="dash-focus-cards">
<li class="dash-focus-card nat" style="--pc:{e(by_id['national']['colour'])}">
<span class="lbl">National electorates</span>
<b>{nat["electorate"]}</b>
<span class="sub">{nat["list"]} list · {nat["seats"]} seats total</span>
</li>
<li class="dash-focus-card act" style="--pc:{e(by_id['act']['colour'])}">
<span class="lbl">ACT seats</span>
<b>{act["seats"]}</b>
<span class="sub">{act["electorate"]} electorate · {act["list"]} list</span>
</li>
<li class="dash-focus-card nzf" style="--pc:{e(by_id['nzfirst']['colour'])}">
<span class="lbl">NZ First seats</span>
<b>{nzf["seats"]}</b>
<span class="sub">{nzf["electorate"]} electorate · {nzf["list"]} list</span>
</li>
</ul>
<p class="dash-sumline"><strong>{nat["electorate"]} + {act["seats"]} + {nzf["seats"]} = {right}</strong><span>{maj} needed to govern · {e(buffer_long)}</span></p>
</section>
<section class="dash-stats" aria-label="Parliament size">
<div class="dash-stat"><b>{parl}</b><span>seats</span></div>
<div class="dash-stat"><b>{overhang}</b><span>overhang</span></div>
<div class="dash-stat"><b>{maj}</b><span>needed to govern</span></div>
</section>
{nat_html}
<section aria-labelledby="blocs"><h2 id="blocs">Who can govern</h2>
<ul class="dash-blocs">
<li class="dash-bloc right"><span class="lbl">Right</span><span class="n">{right}</span><span class="who">National + ACT + NZ First</span><span class="tag">{shy(right)}</span></li>
<li class="dash-bloc left"><span class="lbl">Left</span><span class="n">{left}</span><span class="who">Labour + Greens + Te Pāti Māori</span><span class="tag">{shy(left)}</span></li>
<li class="dash-bloc opp"><span class="lbl">Opportunity</span><span class="n">{opp}</span><span class="who">unaligned</span><span class="tag">{e(opp_tag)}</span></li>
<li class="dash-bloc leftopp"><span class="lbl">Left + Opportunity</span><span class="n">{leftopp}</span><span class="who">if they dealt together</span><span class="tag">{shy(leftopp)}</span></li>
</ul>
</section>
<section aria-labelledby="mosaic"><h2 id="mosaic">The {parl} seats</h2>
<div class="dash-track" role="img" aria-label="Seat share by party">
{track}
<span class="marker" style="left:{maj_pos:.2f}%"><span>majority {maj}</span></span>
</div>
<div class="dash-mosaic" role="img" aria-label="One square per projected seat">{mosaic}</div>
</section>
<section aria-labelledby="pv"><h2 id="pv">Party vote and seats</h2>
<ul class="dash-rows">{rows}</ul>
</section>
{other_html}
<section aria-labelledby="profiles"><h2 id="profiles">Party profiles</h2>
<p class="muted">Quotes, policies and campaign notes are on each party page.</p>
<ul class="grid">{grid}</ul></section>"""


body = dash_home()
page_title = "Official results" if RESULTS.get("count") == "official" else "Final preliminary count"
page_desc = (
    "Official Electoral Commission results for New Zealand's 7 November 2026 general election, published 27 November 2026, with party votes, seats, electorate flips versus the preliminary count, and sourced notes on government formation."
    if RESULTS.get("count") == "official"
    else "Final preliminary parliament and party-vote dashboard for New Zealand's 7 November 2026 election, from Electoral Commission figures via RNZ, plus sourced notes on talks since election night. Special votes are still to come."
)
write("index.html", page(
    page_title,
    body,
    desc=page_desc,
    body_class="night",
))

# ---- party pages
for p in ALLPARTIES:
    outside = p in OUTSIDE
    ppl = p["leaders"] + p["top"]
    rows = poll_rows(p["id"])
    body = f"""<p class="crumbs"><a href="../index.html">Home</a> › {e(p['short'])}</p>
<header class="phead" style="--pc:{p['colour']}"><h1>{e(p['name'])}</h1><p class="status">{e(p['status'])}</p>
{'<p class="flag">Outside Parliament: shorter profile</p>' if outside else ''}</header>
<div class="cols"><div>
<section><h2>In brief</h2><dl class="kv"><dt>History</dt><dd>{p['history']}</dd><dt>Ideology / positioning</dt><dd>{p['ideology']}</dd><dt>Current role</dt><dd>{p['role']}</dd></dl></section>
<section><h2>Key 2026 election policies</h2>{items(p['policies'])}</section>
<section><h2>Notable 2025–26 events and controversies</h2>{items(p['events'])}</section>
</div><aside>
<section class="box"><h2>Recent polling</h2><table><thead><tr><th scope="col">Poll</th><th scope="col">Fieldwork</th><th scope="col" class="num">Vote</th></tr></thead><tbody>{rows}</tbody></table>
<p class="small muted">Figures checked against the publisher or pollster. † would mark figures taken only from Wikipedia. ‡ marks a figure that sources report differently (hover, or see the home page).</p></section>
<section class="box"><h2>Who's profiled and why</h2><p>{p['selection']}</p></section>
<section class="box"><h2>Background sources</h2><ul>{''.join(f'<li>{link(u, u.split("/wiki/")[-1].replace("_"," ") + " (Wikipedia)")}</li>' for u in p['sources'])}</ul></section>
</aside></div>
<section style="--pc:{p['colour']}"><h2>People</h2><ul class="people">{''.join(person_card(x, 1) for x in ppl)}</ul></section>"""
    write(f"parties/{p['id']}.html", page(p["name"], body, 1))

# ---- people pages
for pid, x in P.items():
    party = PARTY[x["party"]]
    qs = Q.get(pid, [])
    qhtml = "".join(f"""<li class="quote"><blockquote><p>“{e(q['q'])}”</p></blockquote>
<p class="meta"><time datetime="{q['d']}">{fmtdate(q['d'])}</time> · {e(q['c'])} · {link(q['u'], q.get('s') or srcname(q['u']))}</p></li>""" for q in qs)
    gap = "" if len(qs) >= 4 else f"<p class='note'>Gap: only {len(qs)} verified 2025–26 quote{'s' if len(qs)!=1 else ''} could be sourced for this person.</p>"
    rev = items(x["reversals"]) if x["reversals"] else "<p class='muted'>None noted in our sources.</p>"
    body = f"""<p class="crumbs"><a href="../index.html">Home</a> › <a href="../parties/{party['id']}.html">{e(party['short'])}</a> › {e(x['name'])}</p>
<header class="phead" style="--pc:{party['colour']}"><h1>{e(x['name'])}</h1><p class="status">{e(party['short'])}: {e(x['role'])}</p></header>
<div class="cols" style="--pc:{party['colour']}"><div>
<section><h2>What they've actually said</h2><p class="muted small">Direct quotes from 2025–26, newest first. Context lines are ours. Wording is as published in the linked source.</p>
<ol class="quotes">{qhtml}</ol>{gap}</section>
<section><h2>Reversals or contradictions</h2>{rev}</section>
{f"<p class='note'>{e(x['note'])}</p>" if x.get('note') else ''}
</div><aside>
<section class="box"><h2>Profile</h2><dl class="kv"><dt>Role</dt><dd>{e(x['role'])}</dd><dt>Electorate / list</dt><dd>{e(x['seat'])}</dd><dt>Background</dt><dd>{e(x['background'])}</dd></dl>
<p class="small">Background source: {link(x['wiki'], 'Wikipedia')}</p></section>
<section class="box"><h2>Key positions</h2><ul>{''.join(f'<li>{e(k)}</li>' for k in x['positions'])}</ul></section>
</aside></div>"""
    write(f"people/{pid}.html", page(x["name"], body, 1, f"{x['name']} ({party['short']}): role, background, positions and sourced quotes from 2025–26."))

# ---- sources page
allsrc = {}
for p in ALLPARTIES:
    for _, u in p["policies"] + p["events"]: allsrc.setdefault(u, set()).add(p["short"])
    for u in p["sources"]: allsrc.setdefault(u, set()).add(p["short"])
for pid, qs in Q.items():
    for q in qs: allsrc.setdefault(q["u"], set()).add(P[pid]["name"])
for pid, x in P.items():
    for _, u in x["reversals"]: allsrc.setdefault(u, set()).add(x["name"])
    allsrc.setdefault(x["wiki"], set()).add(x["name"])
for k, v, u in ELECTION["facts"]: allsrc.setdefault(u, set()).add("Election facts")
for t in POLLS: allsrc.setdefault(t[3], set()).add("Polling")
srcl = "".join(f"<li>{link(u, u)} <span class='muted small'>({e(', '.join(sorted(v)))})</span></li>" for u, v in sorted(allsrc.items(), key=lambda a: (srcname(a[0]), a[0])))
nq = sum(len(v) for v in Q.values())
body = f"""<h1>Sources &amp; methodology</h1>
<section><h2>Scope</h2><p>Covered: the six parties with MPs when the 54th Parliament dissolved on 1 October 2026 (National, Labour, Greens, ACT, NZ First, Te Pāti Māori), plus the Opportunity Party. Opportunity is outside Parliament but polling around or above the 5% threshold, so it gets a shorter profile that is clearly marked. Te Tai Tokerau Party is noted but not profiled.</p></section>
<section><h2>How the 'top 4' were chosen</h2><p>Leader(s) plus the next four people, in this order of preference:</p>
<ol><li>The next places on the party's published 2026 list (National, Labour, ACT, NZ First, Greens' final list).</li>
<li>Where a list doesn't tell you who matters (Te Pāti Māori's list has only one name), we used the other sitting MPs plus key party officers.</li></ol>
<p>This means some people profiled are <strong>not current MPs</strong>: Paul Henry (ACT, rank 4), Alfred Ngaro (NZ First, rank 5), John Tamihere and Lance Norman (Te Pāti Māori officers), and Opportunity's leaders. The reasoning for each party is on its page.</p></section>
<section><h2>Quote rules</h2><ul>
<li>Every quote comes from a page we actually retrieved during research (8–31 October 2026). Wording is as published by that source, including the source's own transcription.</li>
<li>Where a quote is relayed by a news outlet, we link that outlet. Where a release was republished (for example via Scoop), we say so.</li>
<li>X posts link to the post itself. Dates are converted to NZ time. Some long posts were only partly returned by the X API, so we quote the opening text.</li>
<li>Up to 8 quotes per person, newest first, from 2025–26. If fewer than 4 could be verified, the page says so. We did not pad with weak or uncertain material.</li>
<li>Context lines are our neutral description. We give no commentary on whether claims are true. 'Reversals' lists only cases where a source documents a statement and a later, different statement or action.</li>
<li>Dates are publication or post dates (NZ time). Where an event date was approximate, the context says so.</li></ul></section>
<section><h2>Polling</h2><p>The Post/Freshwater Strategy poll (9–19 October, published 20 October) was first checked against RNZ's live report and the Democracy Project's summary because The Post's article was paywalled; they differed on Labour (29.7% v 28.7%). The Post's own articles of 22 and 23 October, retrieved on 24 October, give Labour 28.7% and National 27.6%, so the ‡ note has been removed. The RNZ–Reid Research poll of 20–26 Oct (published 29 Oct) was checked against RNZ's own report on 29 Oct 2026; every party's change matches the previous Reid poll in our table. The newest 1News–Verian poll (21–25 Oct, published 27 Oct) was checked against 1News' own report (one-decimal figures) and RNZ's on 28 Oct 2026. The 1News–Verian poll of 15–19 Oct (published 20 Oct) was checked against 1News' own report and RNZ's, and matches Wikipedia's polling table (checked 21 Oct 2026). Other polls in the table were checked against the publishers: 1News–Verian (8–12 Oct, published 13 Oct; and 1–5 Oct) and RNZ–Reid Research (24 Sep–1 Oct) against their own articles, Taxpayers' Union–Curia (1–5 Oct) against RNZ's 8 October report, and Roy Morgan (31 Aug–27 Sep) against Roy Morgan's 6 October release (Curia and Roy Morgan checked 13 Oct 2026; latest Verian checked 14 Oct 2026).</p></section>
<section><h2>Known gaps and uncertainties</h2><ul>
<li>People with fewer than 4 verified quotes: {', '.join(P[k]['name']+' ('+str(len(Q.get(k,[])))+')' for k in P if len(Q.get(k,[]))<4)}.</li>
<li>Background facts (careers, years elected) are summarised from Wikipedia and general knowledge of the public record, and each links to its Wikipedia page. Some party-level facts are marked 'secondary source' where only Wikipedia was used.</li>
<li>Portfolios are as listed for the caretaker ministry after Parliament's dissolution (main portfolios only, not every associate role).</li>
<li>Enrolment closing date (midnight Sunday 25 October 2026) was confirmed on 13 Oct 2026 against govt.nz (Electoral Commission key dates). Vote.nz key-dates still blocks automated fetches.</li>
<li>Paywalled NZ Herald and The Post articles were generally not used for quotes because we could not read them in full.</li></ul></section>
<section><h2>All sources ({len(allsrc)} links, {nq} quotes)</h2><ul class="srclist">{srcl}</ul></section>"""
write("sources.html", page("Sources & methodology", body))

# ---- JSON
data = dict(meta=dict(title="NZ Politics 2026: What they actually said", last_updated="2026-11-27", timezone="Pacific/Auckland",
                     election=ELECTION, context=CONTEXT, polls=[dict(poll=a, fieldwork=b, published=c, url=d, verified_against_publisher=v, party_vote=f) for a,b,c,d,v,f in POLLS],
                     other_parties_note=OTHER_NOTE),
            parties=[dict(p, in_parliament=p not in OUTSIDE) for p in ALLPARTIES],
            people=[dict(x, quotes=[dict(text=q["q"], date=q["d"], context=q["c"], source=q.get("s") or srcname(q["u"]), url=q["u"]) for q in Q.get(k, [])]) for k, x in P.items()])
json.dump(data, open(OUT + "/data/profiles.json", "w"), ensure_ascii=False, indent=1)
open(OUT + "/.nojekyll", "w").write("")
print("people", len(P), "quotes", nq, "sources", len(allsrc))
