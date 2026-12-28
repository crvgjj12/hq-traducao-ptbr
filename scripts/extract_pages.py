#!/usr/bin/env python3
"""Extrai páginas de um PDF de HQ na resolução nativa (sem margens brancas),
gera grades com coordenadas em pixels (pXX_grid.jpg) e detecta caixas candidatas de balões.
"""
import argparse
from pathlib import Path
import cv2
import numpy as np
import pymupdf


def extract_pdf(pdf_path: Path, out_dir: Path, make_grids: bool = True, grid_step: int = 200):
    orig_dir = out_dir / "orig_pages"
    grids_dir = out_dir / "grids"
    orig_dir.mkdir(parents=True, exist_ok=True)
    if make_grids:
        grids_dir.mkdir(parents=True, exist_ok=True)

    doc = pymupdf.open(str(pdf_path))
    print(f"PDF: {pdf_path.name} ({len(doc)} páginas)")

    for i, page in enumerate(doc, 1):
        imgs = page.get_images(full=True)
        out_file = None
        if len(imgs) == 1:
            xref = imgs[0][0]
            raw = doc.extract_image(xref)
            ext = raw["ext"].lower()
            out_file = orig_dir / f"p{i:02d}.{ext}"
            out_file.write_bytes(raw["image"])
        else:
            # Render at high DPI if page has vector layers or multiple images
            pix = page.get_pixmap(dpi=200, alpha=False)
            out_file = orig_dir / f"p{i:02d}.png"
            pix.save(str(out_file))

        im = cv2.imread(str(out_file))
        if im is None:
            print(f"  P{i:02d}: aviso — não foi possível ler {out_file.name}")
            continue
        H, W = im.shape[:2]
        print(f"  P{i:02d}: {out_file.name} ({W}x{H})")

        if make_grids:
            vis = im.copy()
            for x in range(grid_step, W, grid_step):
                cv2.line(vis, (x, 0), (x, H), (0, 220, 0), 2)
                cv2.putText(vis, str(x), (x + 4, 38), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 120, 0), 3)
                cv2.putText(vis, str(x), (x + 4, H - 14), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 120, 0), 3)
            for y in range(grid_step, H, grid_step):
                cv2.line(vis, (0, y), (W, y), (0, 220, 0), 2)
                cv2.putText(vis, str(y), (6, y + 30), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 120, 0), 3)
            tw = 1150 if W <= 2200 else 1500
            th = int(tw * H / W)
            small = cv2.resize(vis, (tw, th), interpolation=cv2.INTER_AREA)
            cv2.imwrite(str(grids_dir / f"p{i:02d}_grid.jpg"), small, [cv2.IMWRITE_JPEG_QUALITY, 86])

    doc.close()
    print(f"Concluído! Imagens originais em {orig_dir}")


def main():
    ap = argparse.ArgumentParser(description="Extrator nativo de HQs + grades de coordenadas")
    ap.add_argument("--pdf", required=True, type=Path, help="Caminho do PDF original")
    ap.add_argument("--out", required=True, type=Path, help="Diretório de saída")
    ap.add_argument("--no-grids", action="store_true", help="Pular geração das grades pXX_grid.jpg")
    ap.add_argument("--step", type=int, default=200, help="Espaçamento da grade em pixels")
    args = ap.parse_args()
    extract_pdf(args.pdf, args.out, make_grids=not args.no_grids, grid_step=args.step)


if __name__ == "__main__":
    main()
