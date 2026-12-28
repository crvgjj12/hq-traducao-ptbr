#!/usr/bin/env python3
"""Auditor pós-render: roda RapidOCR em todas as páginas traduzidas buscando sobras em inglês."""
import argparse
import re
from pathlib import Path
from rapidocr_onnxruntime import RapidOCR

EN_STOP = {
    "THE", "AND", "YOU", "THAT", "THIS", "WITH", "FOR", "FROM", "WHAT", "WHEN",
    "WHERE", "WHO", "WHY", "HOW", "ARE", "WAS", "WERE", "HAVE", "HAS", "HAD",
    "NOT", "BUT", "ALL", "OUT", "OUTTA", "YOUR", "THEY", "THEM", "THEIR", "WILL",
    "WOULD", "SHOULD", "COULD", "STILL", "TELL", "STOP", "ABOUT", "TAKE", "FUN",
    "FRIENDS", "AGAIN", "TOUGH", "MOVE", "DOWN", "MISS", "ONLY", "LEFT", "SPACE",
    "SHARKS", "BABY", "STOLE", "BUILT", "USED", "DIFFERENCE", "NEEDED", "STEALING",
    "STUPID", "ANYWAY", "EARTH", "WANNA", "LISTEN", "FORGET", "SORRY", "GALAXY",
    "SHUT", "CARE", "HAPPY", "NOW", "MAYBE", "THINK", "OKAY", "FINE", "YES",
    "FAULT", "JOURNEY", "DESTINATION", "HUNGRY", "SOMETHING", "LATER", "CLOSED",
    "CONTINUED", "SHORT", "ARMY", "PERSONAL", "KILL", "BEFORE", "PLEASE", "HELP",
}


def main():
    ap = argparse.ArgumentParser(description="Audita páginas renderizadas procurando inglês sobrando")
    ap.add_argument("--dir", required=True, type=Path, help="Diretório com JPEGs/PNGs renderizados")
    ap.add_argument("--allow", nargs="*", default=[], help="Palavras permitidas (glossário/nomes próprios)")
    args = ap.parse_args()

    allow = {w.upper() for w in args.allow}
    ocr = RapidOCR()
    files = sorted([p for p in args.dir.iterdir() if p.suffix.lower() in (".jpg", ".jpeg", ".png")])
    total_hits = 0
    for f in files:
        res, _ = ocr(str(f))
        hits = []
        for _, txt, _ in (res or []):
            toks = re.findall(r"[A-Za-zÀ-Úà-ú]+", txt.upper())
            bad = [t for t in toks if t in EN_STOP and t not in allow]
            if bad:
                hits.append((txt, bad))
        if hits:
            total_hits += len(hits)
            print(f"[ALERTA] {f.name}: {hits}")
        else:
            print(f"[LIMPO]  {f.name}")
    print(f"\nResumo: {len(files)} páginas verificadas, {total_hits} alertas.")


if __name__ == "__main__":
    main()
