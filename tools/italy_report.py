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


IT = [(0, 146, 70), (244, 245, 240), (206, 43, 55)]  # verde, bianco, rosso


def flag(d, x, y, w=54, h=36, r=6):
    """Bandiera italiana disegnata (tre bande verticali) con bordo sottile."""
    bw = w / 3
    for i, c in enumerate(IT):
        d.rectangle([x + int(i * bw), y, x + int((i + 1) * bw) - 1, y + h], fill=c)
    d.rounded_rectangle([x - 1, y - 1, x + w, y + h + 1], r, outline=(20, 22, 30), width=2)


def base(n, tot, kicker, title, **kw):
    """Come P._base, con una slide in più (la copertina d'impatto) e la bandiera accanto al kicker."""
    im, d, y = P._base(n + 1, tot + 1, kicker, title, **kw)
    ky = 160  # posizione del kicker in P._base
    tw = d.textlength(kicker.upper(), font=P._font("semi", 24))
    flag(d, 64 + int(tw) + 16, ky + 2, 42, 28, 5)
    return im, d, y


def hook(spec, evs, out, cache, tot):
    """Copertina d'impatto: carte dei vincitori in primo piano, fascia tricolore, titolo grande."""
    from PIL import Image, ImageDraw, ImageFilter, ImageEnhance
    W, H = P.SW, P.SH
    cards = [R.card_image(e["winner_champ"], e.get("winner_edition"), cache) for e in evs]
    # sfondo: artwork del primo vincitore sfocato e scurito
    bg = cards[0].resize((W, int(cards[0].height * W / cards[0].width)), Image.LANCZOS).crop((0, 0, W, H))
    bg = ImageEnhance.Brightness(bg.filter(ImageFilter.GaussianBlur(28))).enhance(0.35)
    im = Image.blend(bg, Image.new("RGB", (W, H), P.BG), 0.35)
    d = ImageDraw.Draw(im)
    # fascia tricolore diagonale
    band = Image.new("RGBA", (W * 2, 120), (0, 0, 0, 0))
    bd = ImageDraw.Draw(band)
    for i, c in enumerate(IT):
        bd.rectangle([0, i * 40, W * 2, i * 40 + 39], fill=c + (235,))
    band = band.rotate(-14, expand=True, resample=Image.BICUBIC)
    im.paste(band, (-W // 2, 640), band)
    # intestazione GA.HUB + logo stagione
    d.rounded_rectangle([64, 62, 114, 112], 13, fill=P.ACC)
    d.text((89, 87), "GA", font=P._font("black", 21), fill=P.BG, anchor="mm")
    d.text((130, 64), P.BRAND, font=P._font("black", 24), fill=P.FG)
    d.text((130, 92), f"{P.HANDLE} · Grand Archive TCG", font=P._font("reg", 18), fill=P.MUTED)
    if P.LOGO is not None:
        im.paste(P.LOGO, (W - 64 - P.LOGO.width, 42), P.LOGO)
    # titolo
    flag(d, 64, 168, 84, 56, 8)
    d.text((168, 196), "ITALY", font=P._font("black", 64), fill=P.FG, anchor="lm")
    d.text((64, 250), "META REPORT", font=P._font("black", 112), fill=P.FG)
    d.text((64, 384), spec["hook_line"], font=P._font("bold", 44), fill=P.GOLD)
    # carte dei vincitori a ventaglio
    h = 560
    for i, (c, ang) in enumerate(zip(cards, (7, -7))):
        w = int(c.width * h / c.height)
        cc = c.resize((w, h), Image.LANCZOS).convert("RGBA")
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], int(w * 0.045), fill=255)
        cc.putalpha(m)
        pad = 50
        can = Image.new("RGBA", (w + 2 * pad, h + 2 * pad), (0, 0, 0, 0))
        sh = Image.new("L", can.size, 0)
        ImageDraw.Draw(sh).rounded_rectangle([pad + 8, pad + 20, pad + w + 8, pad + h + 20], 26, fill=190)
        can.paste(Image.new("RGBA", can.size, (0, 0, 0, 255)), (0, 0), sh.filter(ImageFilter.GaussianBlur(18)))
        can.paste(cc, (pad, pad), cc)
        can = can.rotate(ang, expand=True, resample=Image.BICUBIC)
        cx = W // 2 + (-190 if i == 0 else 190)
        im.paste(can, (cx - can.width // 2, 470), can)
    d = ImageDraw.Draw(im)
    # nomi dei vincitori sotto le carte
    for i, e in enumerate(evs):
        cx = W // 2 + (-190 if i == 0 else 190)
        d.text((cx, 1150), e["players"][0][1], font=P._font("black", 40), fill=P.FG, anchor="ma")
        d.text((cx, 1200), f"{e['date_label']} · {e['cover']}", font=P._font("semi", 24), fill=P.MUTED, anchor="ma")
    d.rounded_rectangle([W - 64 - 220, H - 110, W - 64, H - 50], 30, fill=P.ACC)
    d.text((W - 64 - 110, H - 80), "swipe →", font=P._font("black", 30), fill=P.BG, anchor="mm")
    d.text((64, H - 80), f"{len(evs)} events · .asphodel/paradise", font=P._font("semi", 26), fill=P.MUTED, anchor="lm")
    im.save(os.path.join(out, "slide-1.jpg"), quality=95, subsampling=0)
    return "slide-1.jpg"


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
    files = [hook(spec, evs, out, cache, TOT)]

    # 1 copertina
    im, d, y = base(1, TOT, "Grand Archive TCG · Italy", "The numbers", tsize=74)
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
    files.append("slide-2.jpg"); im.save(os.path.join(out, "slide-2.jpg"), quality=95, subsampling=0)

    # 2 archetipi
    im, d, y = base(2, TOT, f"{len(evs)} events · {ndecks} decks", "Most played archetypes")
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
    files.append("slide-3.jpg"); im.save(os.path.join(out, "slide-3.jpg"), quality=95, subsampling=0)

    # 3.. un torneo per slide
    for i, e in enumerate(evs):
        n = 3 + i
        im, d, y = base(n, TOT, f"{e['date_label']} · {len(e['players'])} players · {e['venue']}", e["short"], tsize=58)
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
        fn = f"slide-{n + 1}.jpg"
        files.append(fn); im.save(os.path.join(out, fn), quality=95, subsampling=0)

    # ultima: the regulars
    n = TOT
    im, d, y = base(n, TOT, "Both events", "The regulars")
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
    fn = f"slide-{n + 1}.jpg"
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
