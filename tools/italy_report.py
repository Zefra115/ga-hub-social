#!/usr/bin/env python3
"""Meta Report Italia: carosello (1080x1350) sui tornei italiani di Grand Archive.

  python3 -I tools/italy_report.py --spec italy/<data>.json --out DIR

Lo spec contiene gli eventi (da fractalofin.site, filtro bandiera "Italy", e da grandarchivestats.com:
piazzamenti, archetipi, record) e i campioni delle liste vincitrici. Testi nelle immagini in inglese.
Slide: copertina, archetipi più giocati, una slide per torneo (top 8 + champion del vincitore),
"the regulars" (giocatori a podio in più tornei).
"""
import argparse, collections, importlib.util, json, os

HERE = os.path.dirname(os.path.abspath(__file__))


def _mod(name, file):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, file))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


P = _mod("gapipe", "pipeline.py")
R = _mod("garulings", "rulings.py")
FOOT = "Data: fractalofin.site · grandarchivestats.com · Card images © Weebs of the Shore"


def rec(res):
    w = sum(r[0] == "W" for r in res)
    l = sum(r[0] == "L" for r in res)
    d = sum(r[0] in "DI" for r in res)
    return w, l, d


def elcol(a):
    return P.ELC.get(a.split()[0], P.MUTED)


def card(im, name, x, y, h, cache, edition=None, label=None):
    from PIL import ImageDraw
    c = R.card_image(name, edition, cache)
    w = R._paste_card(P, im, c, x, y, h, label)
    return w


def render(spec, out):
    from PIL import ImageDraw
    os.makedirs(out, exist_ok=True)
    cache = os.path.join(out, "_cache")
    os.makedirs(cache, exist_ok=True)
    P.load_season_logo(cache, {"season": spec["season"]})
    evs = spec["events"]
    TOT = 3 + len(evs)
    arch = collections.Counter()
    arec = collections.defaultdict(lambda: [0, 0, 0])
    players = set()
    for e in evs:
        for pl in e["players"]:
            arch[pl[2]] += 1
            players.add(pl[1])
            w, l, d = rec(pl[4])
            a = arec[pl[2]]
            a[0] += w; a[1] += l; a[2] += d
    ndecks = sum(arch.values())
    files = []

    # 1 copertina
    im, d, y = P._base(1, TOT, "Grand Archive TCG · Italy", spec["title"], tsize=74)
    d.text((64, y), f"Season: {spec['season']}", font=P._font("semi", 34), fill=P.GOLD)
    y += 70
    stats = [("events", len(evs)), ("decks", ndecks), ("players", len(players))]
    for i, (lab, val) in enumerate(stats):
        x = 64 + i * 330
        d.rounded_rectangle([x, y, x + 300, y + 150], 22, fill=P.SURF, outline=P.LINE, width=2)
        d.text((x + 28, y + 26), str(val), font=P._font("black", 58), fill=P.FG)
        d.text((x + 28, y + 100), lab.upper(), font=P._font("semi", 22), fill=P.MUTED)
    y += 190
    d.text((64, y), "ELEMENTS", font=P._font("semi", 24), fill=P.ACC)
    y += 44
    el = collections.Counter(a.split()[0] for a in arch.elements())
    x = 64
    bw = P.SW - 128
    for k, v in el.most_common():
        w = int(bw * v / ndecks)
        d.rectangle([x, y, x + w, y + 34], fill=P.ELC.get(k, P.MUTED))
        if w > 150:
            d.text((x + 14, y + 17), f"{k} {round(100 * v / ndecks)}%", font=P._font("bold", 22), fill=P.BG, anchor="lm")
        x += w
    y += 80
    d.text((64, y), "WINNERS", font=P._font("semi", 24), fill=P.ACC)
    y += 50
    h = P.SH - 150 - y - 150
    for i, e in enumerate(evs):
        cw = int(h * 0.716)
        x0 = 64 + i * 486 + (446 - cw) // 2
        card(im, e["winner_champ"], x0, y, h, cache, e.get("winner_edition"))
        cx = 64 + i * 486 + 223
        yy = y + h + 22
        d.text((cx, yy), f"{e['date_label']} · {e['cover']}", font=P._font("semi", 24), fill=P.MUTED, anchor="ma")
        d.text((cx, yy + 34), e["players"][0][1], font=P._font("black", 36), fill=P.GOLD, anchor="ma")
        d.text((cx, yy + 80), e["players"][0][2], font=P._font("semi", 24), fill=elcol(e["players"][0][2]), anchor="ma")
    P._footer(d, FOOT)
    files.append("slide-1.jpg"); im.save(os.path.join(out, "slide-1.jpg"), quality=95, subsampling=0)

    # 2 archetipi
    im, d, y = P._base(2, TOT, f"{len(evs)} events · {ndecks} decks", "Most played archetypes")
    y += 10
    d.text((P.SW - 64, y), "DECKS      MATCHES", font=P._font("semi", 20), fill=P.MUTED, anchor="ra")
    y += 40
    mx = max(arch.values())
    for a, n in arch.most_common(9):
        P._dot(d, 76, y + 22, a, 9)
        f = P._font("bold", 30)
        nm = a if d.textlength(a, font=f) < 640 else a[:36] + "…"
        d.text((98, y + 4), nm, font=f, fill=P.FG)
        d.rounded_rectangle([98, y + 50, 98 + 560, y + 60], 5, fill=P.SURF)
        d.rounded_rectangle([98, y + 50, 98 + int(560 * n / mx), y + 60], 5, fill=elcol(a))
        d.text((P.SW - 250, y + 30), str(n), font=P._font("black", 34), fill=P.FG, anchor="mm")
        w_, l_, d_ = arec[a]
        d.text((P.SW - 64, y + 30), f"{w_}-{l_}" + (f"-{d_}" if d_ else ""), font=P._font("semi", 28), fill=P.MUTED, anchor="rm")
        y += 92
    d.text((64, y + 10), "Matches = wins-losses(-draws) across both events · small sample", font=P._font("reg", 20), fill=P.MUTED)
    P._footer(d, FOOT)
    files.append("slide-2.jpg"); im.save(os.path.join(out, "slide-2.jpg"), quality=95, subsampling=0)

    # 3.. un torneo per slide
    for i, e in enumerate(evs):
        n = 3 + i
        im, d, y = P._base(n, TOT, f"{e['date_label']} · {len(e['players'])} players · {e['venue']}", e["short"], tsize=58)
        y += 10
        h = 520
        w = card(im, e["winner_champ"], P.SW - 64 - int(h * 0.716), y, h, cache, e.get("winner_edition"), "Winner's champion")
        yy = y
        for pl in e["players"][:8]:
            rk, name, a = pl[0], pl[1], pl[2]
            top = rk <= 4
            d.text((64, yy + 4), f"{rk}", font=P._font("black", 34 if top else 28), fill=P.GOLD if rk == 1 else (P.FG if top else P.MUTED))
            d.text((120, yy), name, font=P._font("bold", 32 if top else 28), fill=P.FG if top else P.MUTED)
            nm = a if len(a) < 40 else a[:38] + "…"
            d.text((120, yy + 42), nm, font=P._font("semi", 22), fill=elcol(a))
            w_, l_, d_ = rec(pl[4])
            d.text((P.SW - 64 - w - 30, yy + 14), f"{w_}-{l_}-{d_}", font=P._font("semi", 26), fill=P.MUTED, anchor="ra")
            yy += 112 if top else 96
        P._footer(d, FOOT)
        fn = f"slide-{n}.jpg"
        files.append(fn); im.save(os.path.join(out, fn), quality=95, subsampling=0)

    # ultima: the regulars
    n = TOT
    im, d, y = P._base(n, TOT, "Both events", "The regulars")
    y += 10
    reg = collections.defaultdict(list)
    for e in evs:
        for pl in e["players"]:
            if pl[0] <= 3:
                reg[pl[1]].append((e, pl))
    regs = [(k, v) for k, v in reg.items() if len(v) == len(evs)]
    for name, lst in regs:
        a = lst[0][1][2]
        W = L = D = 0
        for _, pl in lst:
            w_, l_, d_ = rec(pl[4]); W += w_; L += l_; D += d_
        d.rounded_rectangle([64, y, P.SW - 64, y + 200], 26, fill=P.SURF, outline=P.LINE, width=2)
        d.text((100, y + 28), name, font=P._font("black", 48), fill=P.FG)
        d.text((100, y + 94), a, font=P._font("semi", 26), fill=elcol(a))
        places = " · ".join(f"{pl[0]}{['st', 'nd', 'rd'][pl[0] - 1]} {e['date_label']}" for e, pl in lst)
        d.text((100, y + 140), places, font=P._font("reg", 24), fill=P.MUTED)
        d.text((P.SW - 100, y + 70), f"{W}-{L}-{D}", font=P._font("black", 52), fill=P.GOLD, anchor="ra")
        d.text((P.SW - 100, y + 134), "combined record", font=P._font("reg", 20), fill=P.MUTED, anchor="ra")
        y += 230
    y += 20
    for ln in P._wrap(d, spec["regulars_note"], P._font("semi", 30), P.SW - 128):
        d.text((64, y), ln, font=P._font("semi", 30), fill=P.FG)
        y += 42
    y += 30
    d.rounded_rectangle([64, y, P.SW - 64, y + 100], 50, outline=P.GOLD, width=3)
    d.text((P.SW // 2, y + 50), spec["cta"], font=P._font("bold", 30), fill=P.GOLD, anchor="mm")
    P._footer(d, FOOT)
    fn = f"slide-{n}.jpg"
    files.append(fn); im.save(os.path.join(out, fn), quality=95, subsampling=0)
    print(json.dumps(files))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    render(json.load(open(a.spec, encoding="utf-8")), a.out)


if __name__ == "__main__":
    main()
