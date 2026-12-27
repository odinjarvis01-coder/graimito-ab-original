#!/usr/bin/env python3
"""A/B base/parcheado en páginas lentas de internet (pasar): baja solo esos PDFs de Digital
Corpora con el método _sacar de la arena, comprueba PPM idéntico y cronometra alternando."""
import hashlib, json, os, statistics, subprocess, sys, urllib.request, zlib

COLECCION = "https://digitalcorpora.s3.amazonaws.com/corpora/files/CC-MAIN-2021-31-PDF-UNTRUNCATED/zipfiles/"
PAGINAS = [("3949072", 11), ("3949072", 1), ("3949072", 23), ("3949713", 12),
           ("1811795", 15), ("1359631", 15), ("0760840", 18), ("1449238", 1),
           ("7868020", 1), ("4252578", 8), ("2684727", 2), ("3309453", 7)]

def pedir(url, desde, hasta):
    req = urllib.request.Request(url, headers={"User-Agent": "curl/8", "Range": f"bytes={desde}-{hasta}"})
    for intento in range(4):
        try:
            return urllib.request.urlopen(req, timeout=120).read()
        except OSError:
            if intento == 3:
                raise

def sacar(d):
    z = d["zip"]
    url = "%s%04d-%04d/%04d.zip" % (COLECCION, z // 1000 * 1000, z // 1000 * 1000 + 999, z)
    cab = pedir(url, d["en"], d["en"] + d["ocupa"] + 1024)
    ini = 30 + int.from_bytes(cab[26:28], "little") + int.from_bytes(cab[28:30], "little")
    datos = cab[ini:ini + d["ocupa"]]
    return zlib.decompress(datos, -15) if d["deflate"] else datos

def bajar(dest):
    os.makedirs(dest, exist_ok=True)
    lista = {d["id"]: d for d in json.load(open("arena/medir/internet_lista.json"))["pdfs"]}
    for doc in sorted({d for d, _ in PAGINAS}):
        ruta = os.path.join(dest, doc + ".pdf")
        if os.path.exists(ruta):
            continue
        datos = sacar(lista[doc])
        assert hashlib.sha256(datos).hexdigest() == lista[doc]["sha256"], doc
        open(ruta, "wb").write(datos)
        print("bajado", doc, len(datos), flush=True)

def correr(binario, pdf, pagina, reps, prefijo):
    args = [binario, pdf, "1000", prefijo] + [str(pagina)] * reps
    out = subprocess.run(args, capture_output=True, text=True)
    ts = [json.loads(l)["s"] * 1000 for l in out.stdout.splitlines() if '"pagina"' in l]
    assert len(ts) == reps, (binario, pdf, pagina, out.stdout, out.stderr)
    return ts

def main():
    base, nuevo = sys.argv[1], sys.argv[2]
    dest = os.path.join(os.environ.get("RUNNER_TEMP", "/tmp"), "internet")
    reps = 15
    bajar(dest)
    for doc, pagina in PAGINAS:
        pdf = os.path.join(dest, doc + ".pdf")
        correr(base, pdf, pagina, 1, "/tmp/base")
        correr(nuevo, pdf, pagina, 1, "/tmp/nuevo")
        a = open(f"/tmp/base_p{pagina}.ppm", "rb").read()
        b = open(f"/tmp/nuevo_p{pagina}.ppm", "rb").read()
        identico = a == b
        med = {0: [], 1: []}
        for ronda in range(3):
            orden = [0, 1] if ronda % 2 == 0 else [1, 0]
            for i in orden:
                ts = correr([base, nuevo][i], pdf, pagina, reps, "/tmp/ab")
                med[i].append(statistics.median(ts[1:]))
        mb, mn = statistics.median(med[0]), statistics.median(med[1])
        print(f"{doc}|{pagina} PPM-identico={identico} base {mb:.2f}ms nuevo {mn:.2f}ms {(mb/mn-1)*100:+.1f}%", flush=True)

if __name__ == "__main__":
    main()
