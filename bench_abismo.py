#!/usr/bin/env python3
"""A/B base vs parcheado sobre el abismo: parejas alternando orden, medianas.

Uso: bench_abismo.py BIN_BASE BIN_NUEVO PDF [PAREJAS] [HILOS]
El tiempo que cuenta es el que el propio adaptador declara para la pagina
(paso "pagina", campo "s"), que excluye escribir el PPM, como en la arena.
"""
import hashlib
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time


def correr(binario, pdf, hilos, tmp, etiqueta):
    prefijo = os.path.join(tmp, etiqueta)
    env = dict(os.environ, GRAIMITO_THREADS=str(hilos))
    t0 = time.perf_counter()
    salida = subprocess.run(
        [binario, pdf, "992", prefijo, "1"],
        capture_output=True, text=True, env=env, timeout=300,
    )
    pared = time.perf_counter() - t0
    if salida.returncode != 0:
        raise SystemExit(f"{etiqueta} fallo ({salida.returncode}): {salida.stderr[-2000:]}")
    pagina = None
    for linea in salida.stdout.splitlines():
        try:
            paso = json.loads(linea)
        except json.JSONDecodeError:
            continue
        if paso.get("paso") == "pagina":
            pagina = paso["s"]
    if pagina is None:
        raise SystemExit(f"{etiqueta} no emitio paso pagina: {salida.stdout[-2000:]}")
    with open(prefijo + "_p1.ppm", "rb") as f:
        huella = hashlib.sha256(f.read()).hexdigest()
    return pagina, pared, huella


def main():
    base, nuevo, pdf = sys.argv[1], sys.argv[2], sys.argv[3]
    parejas = int(sys.argv[4]) if len(sys.argv) > 4 else 15
    hilos = int(sys.argv[5]) if len(sys.argv) > 5 else 3
    with tempfile.TemporaryDirectory() as tmp:
        # Calentamiento + identidad de salida, fuera de la medicion.
        _, _, h_base = correr(base, pdf, hilos, tmp, "cal_base")
        _, _, h_nuevo = correr(nuevo, pdf, hilos, tmp, "cal_nuevo")
        print(f"PPM identico bit a bit: {h_base == h_nuevo} ({h_base[:16]}...)")
        if h_base != h_nuevo:
            raise SystemExit("Las salidas difieren: no se mide velocidad sobre dibujos distintos.")
        tiempos = {"base": [], "nuevo": []}
        for i in range(parejas):
            orden = [("base", base), ("nuevo", nuevo)] if i % 2 == 0 else [("nuevo", nuevo), ("base", base)]
            for nombre, binario in orden:
                pagina, pared, _ = correr(binario, pdf, hilos, tmp, f"{nombre}_{i}")
                tiempos[nombre].append(pagina)
                print(f"pareja {i + 1:2d} {nombre:5s} pagina {pagina * 1000:8.1f} ms  pared {pared * 1000:8.1f} ms")
    mb, mn = statistics.median(tiempos["base"]), statistics.median(tiempos["nuevo"])
    ratios = [n / b for b, n in zip(tiempos["base"], tiempos["nuevo"])]
    gana = sum(1 for r in ratios if r < 1)
    print()
    print(f"hilos={hilos} parejas={parejas}")
    print(f"base     mediana {mb * 1000:.1f} ms  (min {min(tiempos['base']) * 1000:.1f}, max {max(tiempos['base']) * 1000:.1f})")
    print(f"parcheado mediana {mn * 1000:.1f} ms  (min {min(tiempos['nuevo']) * 1000:.1f}, max {max(tiempos['nuevo']) * 1000:.1f})")
    print(f"mediana parcheado/base: {mn / mb:.4f}  ({(1 - mn / mb) * 100:+.2f} %)")
    print(f"mediana de ratios por pareja: {statistics.median(ratios):.4f}; parejas ganadas por el parche: {gana}/{parejas}")


if __name__ == "__main__":
    main()
