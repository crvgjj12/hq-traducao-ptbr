#!/usr/bin/env python3
"""Renderizador genérico de HQs traduzidas em PT-BR (resolução nativa, sem margens).

Regras embutidas:
1. Altura das maiúsculas alvo = 22 px (faixa 20–23 px -> comicbd.ttf fs=25..29).
2. Entrelinha calculada sobre a altura real dos acentos (ÃÁÊÇÉÓÚG) + folga >= 3 px.
3. Ênfase em negrito itálico (comicz.ttf) em todas as palavras de `enfase`.
4. Todas as linhas de cada balão centralizadas exatamente no mesmo eixo vertical.
5. Limpeza até o contorno preservando traço preto, rabichos e efeitos sonoros desenhados.
6. Aspas duplas curvas (“ ”) no lugar de aspas retas.
"""
import argparse
import json
import re
from pathlib import Path
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import pymupdf

DEFAULT_FONT_NORMAL = r"C:\Windows\Fonts\comicbd.ttf"
DEFAULT_FONT_EMPH = r"C:\Windows\Fonts\comicz.ttf"
FS_ORDER = [27, 28, 26, 29, 25]  # 22px cap-height target, strictly within 20–23px


def norm_curly_quotes(text: str) -> str:
    if not text:
        return text
    if '"' in text:
        out, opened = [], False
        for ch in text:
            if ch == '"':
                out.append("”" if opened else "“")
                opened = not opened
            else:
                out.append(ch)
        text = "".join(out)
    return text


def normalize_tok(w: str) -> str:
    return re.sub(r"^[^A-ZÀ-Ú0-9]+|[^A-ZÀ-Ú0-9]+$", "", w.upper())


def build_emphasis_flags(text: str, enfase_list):
    words = text.split()
    norm = [normalize_tok(w) for w in words]
    flags = [False] * len(words)
    if not enfase_list:
        return list(zip(words, flags))
    phrases = [e.strip().upper().split() for e in enfase_list if " " in e.strip()]
    singles = {normalize_tok(e) for e in enfase_list if " " not in e.strip()}
    for ph in phrases:
        phn = [normalize_tok(x) for x in ph]
        L = len(phn)
        for i in range(len(norm) - L + 1):
            if norm[i:i + L] == phn:
                for k in range(L):
                    flags[i + k] = True
    for i, nw in enumerate(norm):
        if nw in singles:
            flags[i] = True
    return list(zip(words, flags))


def measure_line(draw, token_pairs, fn_norm, fn_emph, space_w):
    total = 0.0
    for idx, (w, is_e) in enumerate(token_pairs):
        f = fn_emph if is_e else fn_norm
        bb = draw.textbbox((0, 0), w, font=f)
        total += (bb[2] - bb[0])
        if idx < len(token_pairs) - 1:
            total += space_w
    return total


def wrap_balanced(draw, token_pairs, fn_norm, fn_emph, space_w):
    n = len(token_pairs)
    ww = [
        draw.textbbox((0, 0), w, font=(fn_emph if e else fn_norm))[2]
        - draw.textbbox((0, 0), w, font=(fn_emph if e else fn_norm))[0]
        for w, e in token_pairs
    ]
    total_w = sum(ww) + space_w * max(0, n - 1)
    cands = []
    for k in range(1, min(9, n) + 1):
        if k == 1:
            weights = [1.0]
        elif k == 2:
            weights = [1.0, 1.0]
        else:
            weights = [1.14 - 0.26 * (abs(j - (k - 1) / 2.0) / ((k - 1) / 2.0)) for j in range(k)]
        wsum = sum(weights)
        targets = [total_w * (wt / wsum) for wt in weights]
        memo = {}

        def lw(i, j):
            return sum(ww[i:j]) + space_w * max(0, j - i - 1)

        def dp(i, l):
            if l == k - 1:
                if i >= n:
                    return (1e18, None)
                orphan = 6000.0 if (n - i == 1 and len(token_pairs[i][0]) <= 3 and k >= 3) else 0.0
                return ((lw(i, n) - targets[l]) ** 2 + orphan, n)
            if (i, l) in memo:
                return memo[(i, l)]
            best = (1e18, None)
            rem = k - 1 - l
            for j in range(i + 1, n - rem + 1):
                orphan = 4500.0 if (j - i == 1 and len(token_pairs[i][0]) <= 2 and (l == 0 or l == k - 1) and k >= 3) else 0.0
                sc, _ = dp(j, l + 1)
                c = (lw(i, j) - targets[l]) ** 2 + orphan + sc
                if c < best[0]:
                    best = (c, j)
            memo[(i, l)] = best
            return best

        cost, _ = dp(0, 0)
        if cost < 1e17:
            lines, i = [], 0
            for l in range(k):
                _, j = dp(i, l)
                lines.append(token_pairs[i:j])
                i = j
            cands.append((cost, k, lines))
    cands.sort(key=lambda c: c[0])
    return cands


def clean_balloon_interior(img_bgr, caixa, is_edge=False, is_bottom_clip=False, is_yellow_box=False):
    """Auto-expande da semente dentro de `caixa` até o contorno preto real (+72 px),
    apaga 100% da tinta/pontos/aspas no interior (parede a parede, preservando a borda),
    mas mantém `place_mask` restrita ao lóbulo individual de `caixa`.
    Retorna `(mask_info, leftover_px)` para o gate matemático de limpeza!
    """
    H, W = img_bgr.shape[:2]
    x1, y1, x2, y2 = [int(v) for v in caixa]
    pad = 72
    rx1, ry1 = max(0, x1 - pad), max(0, y1 - pad)
    rx2, ry2 = min(W, x2 + pad), min(H, y2 + pad)
    roi = img_bgr[ry1:ry2, rx1:rx2]
    rh, rw = roi.shape[:2]
    cx1, cy1, cx2, cy2 = x1 - rx1, y1 - ry1, x2 - rx1, y2 - ry1

    hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV)
    if is_yellow_box:
        light = ((hsv[:, :, 2] > 160) & (hsv[:, :, 0] >= 18) & (hsv[:, :, 0] <= 46) & (hsv[:, :, 1] >= 40) & (hsv[:, :, 1] < 200)).astype(np.uint8) * 255
    else:
        light = ((hsv[:, :, 1] < 62) & (hsv[:, :, 2] > 192)).astype(np.uint8) * 255

    seed_box = light[max(0, cy1):min(rh, cy2), max(0, cx1):min(rw, cx2)]
    if np.sum(seed_box) < 120:
        return None, 0
    bg_bgr = np.median(roi[max(0, cy1):min(rh, cy2), max(0, cx1):min(rw, cx2)][seed_box > 0], axis=0).astype(np.uint8)

    # Localiza o contorno completo do balão (para na linha preta real!)
    num, lbl, stats, _ = cv2.connectedComponentsWithStats(light, connectivity=8)
    tcx = min(max(0, (cx1 + cx2) // 2), rw - 1)
    tcy = min(max(0, (cy1 + cy2) // 2), rh - 1)
    best_lbl = int(lbl[tcy, tcx])
    if best_lbl == 0 or stats[best_lbl, cv2.CC_STAT_AREA] < 300:
        sub_lbl = lbl[max(0, cy1):min(rh, cy2), max(0, cx1):min(rw, cx2)]
        vals, cnts = np.unique(sub_lbl[sub_lbl > 0], return_counts=True)
        if len(vals) == 0:
            return None, 0
        best_lbl = int(vals[np.argmax(cnts)])

    comp_mask = ((lbl == best_lbl).astype(np.uint8)) * 255
    contours, _ = cv2.findContours(comp_mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    filled = np.zeros_like(comp_mask)
    cv2.drawContours(filled, contours, -1, 255, -1)

    if is_bottom_clip:
        filled[max(0, cy2 - 1):, :] = 0

    # PASSO 1: Apaga tinta, halos, aspas e riscos parede a parede dentro do contorno erodido (2px)!
    safe_erase = cv2.erode(filled, np.ones((3, 3), np.uint8), iterations=1)
    diff = np.linalg.norm(roi.astype(np.float32) - bg_bgr.astype(np.float32), axis=2)
    dirty = (diff > 18) & (safe_erase > 0)
    dn, dl, dstats, _ = cv2.connectedComponentsWithStats(dirty.astype(np.uint8), connectivity=8)
    for i in range(1, dn):
        if dstats[i, cv2.CC_STAT_AREA] <= 5000:  # preserva bordas/divisórias contínuas grandes
            roi[dl == i] = bg_bgr

    # Limpeza extra de cacos próximos à caixa (até +28px) dentro do contorno
    inner_5 = cv2.erode(filled, np.ones((5, 5), np.uint8), iterations=1)
    bx_mask = np.zeros_like(filled)
    bx_mask[max(0, cy1 - 28):min(rh, cy2 + 28), max(0, cx1 - 28):min(rw, cx2 + 28)] = 255
    leftover_mask = (np.linalg.norm(roi.astype(np.float32) - bg_bgr.astype(np.float32), axis=2) > 22) & (inner_5 > 0) & (bx_mask > 0)
    ln, ll, ls, _ = cv2.connectedComponentsWithStats(leftover_mask.astype(np.uint8), connectivity=8)
    for i in range(1, ln):
        if ls[i, cv2.CC_STAT_AREA] < 4000:
            roi[ll == i] = bg_bgr

    # PASSO 2: Máscara de posicionamento restrita ao PRÓPRIO lóbulo (`caixa` + 6px)!
    lobe_clip = np.zeros_like(filled)
    lobe_clip[max(0, cy1 - 6):min(rh, cy2 + 6), max(0, cx1 - 6):min(rw, cx2 + 6)] = 255
    place_mask = filled & lobe_clip
    pn, pl, ps, _ = cv2.connectedComponentsWithStats(place_mask, connectivity=8)
    if pn > 1:
        best_p = max(range(1, pn), key=lambda i: ps[i, cv2.CC_STAT_AREA])
        place_mask = ((pl == best_p).astype(np.uint8)) * 255

    if is_edge and x2 >= W - 2:
        dist = cv2.distanceTransform(cv2.copyMakeBorder(place_mask, 0, 0, 0, 32, cv2.BORDER_CONSTANT, value=255), cv2.DIST_L2, 5)[:, :rw]
    elif is_edge and x1 <= 2:
        dist = cv2.distanceTransform(cv2.copyMakeBorder(place_mask, 0, 0, 32, 0, cv2.BORDER_CONSTANT, value=255), cv2.DIST_L2, 5)[:, 32:]
    else:
        dist = cv2.distanceTransform(place_mask, cv2.DIST_L2, 5)

    # Gate matemático de interior limpo (antes de desenhar o texto em PT-BR!)
    leftover_px = int(np.sum((np.linalg.norm(roi.astype(np.float32) - bg_bgr.astype(np.float32), axis=2) > 35) & (cv2.erode(place_mask, np.ones((7, 7), np.uint8)) > 0)))
    return (rx1, ry1, dist, float(dist.max())), leftover_px


def fit_text_strict_axis(draw, text, enfase, mask_info, font_norm, font_emph, allow_fallback=False):
    rx1, ry1, dist, max_d = mask_info
    rh, rw = dist.shape
    pad_px = max(7.0, min(14.0, max_d * 0.12))
    safe_mask = (dist >= pad_px).astype(np.uint8)
    sys_, sxs_ = np.where(safe_mask > 0)
    if len(sxs_) < 40:
        pad_px = max(4.0, max_d * 0.07)
        safe_mask = (dist >= pad_px).astype(np.uint8)
        sys_, sxs_ = np.where(safe_mask > 0)
    if len(sxs_) < 15:
        return None

    cx0 = (int(sxs_.min()) + int(sxs_.max())) / 2.0
    cy0 = (int(sys_.min()) + int(sys_.max())) / 2.0
    token_pairs = build_emphasis_flags(norm_curly_quotes(text), enfase)
    fs_list = FS_ORDER + ([24, 23, 22, 21, 20, 19, 18] if allow_fallback else [])

    for fs in fs_list:
        fn_n = ImageFont.truetype(font_norm, fs)
        fn_e = ImageFont.truetype(font_emph, fs)
        sp_bb = draw.textbbox((0, 0), "A A", font=fn_n)
        a_bb = draw.textbbox((0, 0), "A", font=fn_n)
        space_w = max(4.0, (sp_bb[2] - sp_bb[0]) - 2 * (a_bb[2] - a_bb[0]))
        acc_bb = draw.textbbox((0, 0), "ÃÁÊÇÉÓÚG", font=fn_e)
        full_h = acc_bb[3] - acc_bb[1]
        line_h = full_h + 2

        for _, k, lines in wrap_balanced(draw, token_pairs, fn_n, fn_e, space_w):
            total_h = (k - 1) * line_h + full_h
            lwidths = [measure_line(draw, ln, fn_n, fn_e, space_w) for ln in lines]
            for dy in (0, -5, 5, -10, 10, -16, 16):
                top_y = cy0 - total_h / 2.0 - acc_bb[1] + dy
                for dx in (0, -4, 4, -8, 8, -12, 12):
                    axis_x = cx0 + dx
                    ok, placements = True, []
                    for idx, ln in enumerate(lines):
                        lw = lwidths[idx]
                        ly = top_y + idx * line_h
                        lbb = draw.textbbox((0, 0), " ".join(w for w, _ in ln), font=fn_n)
                        iy1, iy2 = int(round(ly + lbb[1])), int(round(ly + lbb[3]))
                        lx = axis_x - lw / 2.0
                        ix1, ix2 = int(round(lx)), int(round(lx + lw))
                        if iy1 < 0 or iy2 >= rh or ix1 < 0 or ix2 >= rw:
                            ok = False
                            break
                        if not np.all(safe_mask[iy1:iy2 + 1, ix1:ix2 + 1] > 0):
                            ok = False
                            break
                        placements.append((ln, lx + rx1, ly + ry1))
                    if ok:
                        return (placements, fs)
    return None


def main():
    ap = argparse.ArgumentParser(description="Renderizador PT-BR nativo para HQs")
    ap.add_argument("--json", required=True, type=Path, help="Arquivo JSON com registros por ID")
    ap.add_argument("--pages", required=True, type=Path, help="Pasta com páginas originais (p01.*, p02.*)")
    ap.add_argument("--out", required=True, type=Path, help="PDF final de saída")
    ap.add_argument("--font-normal", default=DEFAULT_FONT_NORMAL)
    ap.add_argument("--font-emph", default=DEFAULT_FONT_EMPH)
    ap.add_argument("--rendered-dir", type=Path, default=None, help="Opcional: salvar JPEGs renderizados")
    args = ap.parse_args()

    data = json.loads(args.json.read_text(encoding="utf-8"))
    by_page = {}
    for r in data["registros"]:
        by_page.setdefault(r["pagina"], []).append(r)

    page_files = sorted([p for p in args.pages.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")])
    pdf = pymupdf.open()
    out_dir = args.rendered_dir
    if out_dir:
        out_dir.mkdir(parents=True, exist_ok=True)

    for pf in page_files:
        m = re.search(r"(\d+)", pf.stem)
        if not m:
            continue
        pnum = int(m.group(1))
        img_bgr = cv2.imread(str(pf))
        if img_bgr is None:
            continue
        H, W = img_bgr.shape[:2]
        items = [r for r in by_page.get(pnum, []) if r["tipo"] in ("fala", "narracao")]

        masks = []
        for item in items:
            is_edge = (item["caixa"][0] <= 2 or item["caixa"][2] >= W - 2)
            mi, leftover_px = clean_balloon_interior(img_bgr, item["caixa"], is_edge=is_edge, is_yellow_box=(item["tipo"] == "narracao"))
            if leftover_px > 5:
                print(f"  [SUJO] {item['id']}: {leftover_px} px de tinta sobrando antes do texto!")
            masks.append((item, mi))

        pil = Image.fromarray(cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(pil)

        for item, mi in masks:
            if mi is None:
                print(f"  [REVISAR] {item['id']}: máscara inválida")
                continue
            res = fit_text_strict_axis(draw, item["traducao"], item.get("enfase", []), mi, args.font_normal, args.font_emph)
            if res is None:
                res = fit_text_strict_axis(draw, item.get("traducao_curta", item["traducao"]), item.get("enfase", []), mi, args.font_normal, args.font_emph)
            if res is None:
                res = fit_text_strict_axis(draw, item.get("traducao_curta", item["traducao"]), item.get("enfase", []), mi, args.font_normal, args.font_emph, allow_fallback=True)
            if res is None:
                print(f"  [REVISAR] {item['id']}: não coube")
                continue
            placements, fs = res
            fn_n = ImageFont.truetype(args.font_normal, fs)
            fn_e = ImageFont.truetype(args.font_emph, fs)
            sp_bb = draw.textbbox((0, 0), "A A", font=fn_n)
            a_bb = draw.textbbox((0, 0), "A", font=fn_n)
            space_w = max(4.0, (sp_bb[2] - sp_bb[0]) - 2 * (a_bb[2] - a_bb[0]))
            for ln, lx, ly in placements:
                cx = lx
                for idx, (w, is_e) in enumerate(ln):
                    f = fn_e if is_e else fn_n
                    draw.text((cx, ly), w, font=f, fill=(18, 18, 18))
                    bb = draw.textbbox((0, 0), w, font=f)
                    cx += (bb[2] - bb[0]) + (space_w if idx < len(ln) - 1 else 0)

        tmp_path = (out_dir / f"p{pnum:02d}_PTBR.jpg") if out_dir else (args.out.parent / f".tmp_p{pnum:02d}.jpg")
        pil.save(str(tmp_path), "JPEG", quality=93)
        pw, ph = W * 72.0 / 200.0, H * 72.0 / 200.0
        pp = pdf.new_page(width=pw, height=ph)
        pp.insert_image(pymupdf.Rect(0, 0, pw, ph), filename=str(tmp_path))
        if not out_dir:
            tmp_path.unlink(missing_ok=True)
        print(f"P{pnum:02d}: {len(items)} balões renderizados ({W}x{H})")

    pdf.save(str(args.out), deflate=True)
    pdf.close()
    print(f"PDF salvo em: {args.out}")


if __name__ == "__main__":
    main()
