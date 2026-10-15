#!/usr/bin/env python3
"""Archiva un skill en la biblioteca PÚBLICA copiando su CONTENIDO real (nunca enlaces).

Uso:
  python3 -I archivar.py RUTA_O_NOMBRE [--biblioteca DIR] [--aplicar] [--aceptar-avisos]
                         [--permitir-kit] [--pack DIR] [--lista-privada ARCHIVO]

Sin --aplicar es una SIMULACIÓN: copia el skill a una carpeta temporal, aplica la política
(privados, pack de efectos, kit, enlaces) y el barrido de secretos, y dice qué cambiaría.
Con --aplicar reemplaza skills/<nombre> ENTERO en la biblioteca (sin restos de la versión
anterior) y regenera el README. Nunca hace commit ni push: eso va con OK de Ivan.

Códigos de salida: 0 = listo · 1 = el barrido encontró secretos, o avisos sin
--aceptar-avisos · 2 = error de uso · 3 = rechazado por política.
"""
from __future__ import annotations

import argparse
import collections
import filecmp
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import zipfile

AQUI = os.path.dirname(os.path.realpath(__file__))
BARRIDO = os.path.join(AQUI, "barrido_secretos.py")

# Nunca se publican, ni con --permitir-kit.
PRIVADOS = {"awwwards-effects"}
# Viven en el kit privado ivan-web-studio: su fuente de verdad es el kit, no esta biblioteca.
KIT = {"art-direction-pro", "awwwards-effects", "clone-reference", "competitive-intel", "media-pipeline",
       "motion-premium", "qa-premium", "scroll-cinematic-pro", "seo-geo-foundation"}
MARCADOR_PRIVADO = ".privado"
# Referencias técnicas al pack de efectos (carpeta, rutas internas, variable de entorno, scripts).
# Se escriben por trozos para que este archivo no se detecte a sí mismo al archivar archivar-skill.
HUELLAS_PACK = re.compile("|".join([
    "anim" + "master-pack", "Awwwards " + "Pack/", "ANIM" + "MASTER_PACK", r"\banim" + r"-src\b",
    "extract" + r"-effect\.sh", "bootstrap" + r"-pack\.sh",
]), re.IGNORECASE)
# Dónde buscar el pack (si está en esta máquina) para comparar su código. Por trozos, por lo mismo.
ENV_PACK = "ANIM" + "MASTER_PACK"
PACK_POR_DEFECTO = "~/workspace/anim" + "master-pack"
OMITIR = {"__pycache__", ".DS_Store"}
NOMBRE_VALIDO = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")
# Código del pack: líneas largas que aparecen en 1-2 zips del pack (las que salen en más son
# librerías comunes). Medido el 15/10/2026: archivos legítimos comparten como máximo 4 líneas
# (6,7 %); un archivo del pack, aunque se reescriba la mitad, 12-74 líneas (63-100 %).
EXT_CODIGO = (".js", ".mjs", ".ts", ".html", ".css", ".scss", ".glsl", ".frag", ".vert", ".vue",
              ".jsx", ".tsx", ".txt", ".md")
MIN_LARGO = 40
UMBRAL_LINEAS_ARCHIVO, UMBRAL_PROPORCION, UMBRAL_TOTAL = 8, 0.25, 30
# Los textos legales estándar (MIT, Apache...) vienen también en las librerías de los zips: no son
# código del pack. Se ignoran los archivos de licencia y las líneas típicas de una licencia.
ARCHIVO_LICENCIA = re.compile(r"(^|/)(LICEN[CS]E|COPYING|NOTICE)[^/]*$", re.IGNORECASE)
LINEA_LEGAL = re.compile(r"permission is hereby granted|without warranty|the software is provided|licensed under|"
                         r"copyright \(c\)|all rights reserved|merchantability|noninfringement|liable for any|"
                         r"apache license|spdx-license-identifier|the above copyright notice", re.IGNORECASE)


class Rechazo(Exception):
    """El skill no se puede archivar por política (código 3)."""


def _h(linea: str) -> bytes:
    return hashlib.sha1(linea.encode("utf-8", "replace")).digest()[:8]


def _es_texto(ruta: str) -> str | None:
    try:
        with open(ruta, "rb") as f:
            datos = f.read()
    except OSError:
        return None
    return None if b"\x00" in datos[:8192] else datos.decode("utf-8", "replace")


def _dentro(ruta: str, raiz: str) -> bool:
    return os.path.commonpath([ruta, raiz]) == raiz


def resolver_biblioteca(arg: str | None) -> str:
    candidatos = [arg, os.environ.get("IVAN_SKILLS_DIR"),
                  os.path.dirname(os.path.dirname(os.path.dirname(AQUI))),
                  os.path.expanduser("~/workspace/ivan-skills")]
    for c in candidatos:
        if c and os.path.isfile(os.path.join(c, "tools", "gen-readme.py")) and os.path.isdir(os.path.join(c, "skills")):
            return os.path.realpath(c)
        if c and c is arg:
            raise SystemExit(f"error: {arg} no parece la biblioteca (falta tools/gen-readme.py o skills/)")
    raise SystemExit("error: no encuentro la biblioteca; usa --biblioteca DIR o define IVAN_SKILLS_DIR")


def resolver_origen(arg: str) -> str:
    if "/" in arg or arg.startswith((".", "~")):
        return os.path.abspath(os.path.expanduser(arg))
    candidatos = []
    for base in (os.environ.get("CLAUDE_SKILLS_DIR"), os.path.expanduser("~/.claude/skills"),
                 os.path.join(os.getcwd(), ".claude", "skills")):
        if base and os.path.isdir(os.path.join(base, arg)):
            ruta = os.path.join(base, arg)
            if all(os.path.realpath(ruta) != os.path.realpath(c) for c in candidatos):
                candidatos.append(ruta)
    if not candidatos:
        raise SystemExit(f"error: no encuentro el skill '{arg}'; pasa su ruta")
    if len(candidatos) > 1:
        raise SystemExit("error: hay varias versiones de '" + arg + "': " + ", ".join(candidatos)
                         + ". Pregunta a Ivan cuál y pasa la ruta.")
    return candidatos[0]


def politica(nombre: str, real: str, permitir_kit: bool) -> None:
    if nombre in PRIVADOS:
        raise Rechazo(f"'{nombre}' es privado: lleva el catálogo y las recetas del pack de efectos comprado. "
                      "Nunca va a la biblioteca pública.")
    if os.path.exists(os.path.join(real, MARCADOR_PRIVADO)):
        raise Rechazo(f"la carpeta tiene el marcador {MARCADOR_PRIVADO}: el skill está marcado como privado.")
    desde_kit = re.search(r"(^|/)ivan-web-studio[^/]*/skills/", real + "/")
    if (nombre in KIT or desde_kit) and not permitir_kit:
        raise Rechazo(f"'{nombre}' pertenece al kit privado ivan-web-studio; su fuente de verdad es el kit "
                      "(se instala con el install.sh del kit). Publicarlo aquí lo duplica y lo hace público. "
                      "Solo con OK explícito de Ivan: --permitir-kit.")


def huellas_del_pack(copia: str) -> None:
    for actual, dirs, archivos in os.walk(copia):
        dirs.sort()
        for a in sorted(archivos):
            texto = _es_texto(os.path.join(actual, a))
            if texto and HUELLAS_PACK.search(texto):
                rel = os.path.relpath(os.path.join(actual, a), copia)
                raise Rechazo(f"{rel} hace referencia al pack de efectos (sus rutas, variable o scripts). "
                              "Nada del pack entra en la biblioteca pública.")


def copiar_contenido(raiz_real: str, destino: str, avisos: list[str]) -> None:
    """Copia archivos reales. Los enlaces se resuelven solo si apuntan DENTRO del skill."""
    visitados = {raiz_real}

    def copia(origen: str, dest: str) -> None:
        os.makedirs(dest, exist_ok=True)
        for e in sorted(os.scandir(origen), key=lambda x: x.name):
            if e.name in OMITIR or e.name.endswith(".pyc"):
                continue
            rel = os.path.relpath(e.path, raiz_real)
            if e.name == ".git":
                avisos.append(f"se omitió la carpeta {rel} (un repo dentro del skill no se publica)")
                continue
            fuente = e.path
            if e.is_symlink():
                fuente = os.path.realpath(e.path)
                if not _dentro(fuente, raiz_real):
                    raise Rechazo(f"{rel} es un enlace que sale del skill: se publicaría contenido ajeno. "
                                  "Copia ese archivo dentro del skill o quita el enlace.")
                if not os.path.exists(fuente):
                    raise Rechazo(f"{rel} es un enlace roto.")
            if os.path.isdir(fuente):
                if fuente in visitados:
                    raise Rechazo(f"{rel} crea un ciclo de enlaces.")
                visitados.add(fuente)
                copia(fuente, os.path.join(dest, e.name))
            elif os.path.isfile(fuente):
                shutil.copy2(fuente, os.path.join(dest, e.name))
            else:
                raise Rechazo(f"{rel} no es un archivo normal (dispositivo, socket o tubería).")

    copia(raiz_real, destino)


def indice_del_pack(pack: str) -> set[bytes]:
    origenes: dict[bytes, set[int]] = collections.defaultdict(set)
    n = 0

    def agrega(texto: str, origen: int) -> None:
        for linea in texto.splitlines():
            linea = linea.strip()
            if len(linea) >= MIN_LARGO and not LINEA_LEGAL.search(linea):
                origenes[_h(linea)].add(origen)

    for actual, dirs, archivos in os.walk(pack):
        dirs.sort()
        for a in sorted(archivos):
            ruta = os.path.join(actual, a)
            n += 1
            if a.lower().endswith(".zip"):
                try:
                    with zipfile.ZipFile(ruta) as z:
                        for i in z.infolist():
                            nombre = i.filename
                            if (i.is_dir() or not nombre.lower().endswith(EXT_CODIGO) or "__MACOSX" in nombre
                                    or "node_modules" in nombre or i.file_size > 2_000_000
                                    or ARCHIVO_LICENCIA.search(nombre)):
                                continue
                            agrega(z.read(i).decode("utf-8", "replace"), n)
                except (zipfile.BadZipFile, OSError):
                    continue
            elif a.lower().endswith(EXT_CODIGO) and not ARCHIVO_LICENCIA.search(a):
                texto = _es_texto(ruta)
                if texto:
                    agrega(texto, n)
    return {h for h, o in origenes.items() if len(o) <= 2}


def codigo_del_pack(copia: str, indice: set[bytes]) -> list[str]:
    sospechosos, total = [], set()
    for actual, _, archivos in os.walk(copia):
        for a in archivos:
            texto = None if ARCHIVO_LICENCIA.search(a) else _es_texto(os.path.join(actual, a))
            if not texto:
                continue
            largas = {l.strip() for l in texto.splitlines()
                      if len(l.strip()) >= MIN_LARGO and not LINEA_LEGAL.search(l)}
            iguales = {_h(l) for l in largas} & indice
            total |= iguales
            if len(iguales) >= UMBRAL_LINEAS_ARCHIVO and len(iguales) / max(len(largas), 1) >= UMBRAL_PROPORCION:
                sospechosos.append(f"{os.path.relpath(os.path.join(actual, a), copia)} "
                                   f"({len(iguales)} de {len(largas)} líneas largas son del pack)")
    if not sospechosos and len(total) >= UMBRAL_TOTAL:
        sospechosos.append(f"el skill completo comparte {len(total)} líneas con el pack")
    return sospechosos


def diferencias(nuevo: str, viejo: str) -> tuple[list[str], list[str], list[str]]:
    nuevos, borrados, cambiados = [], [], []

    def recorre(c: filecmp.dircmp, pre: str) -> None:
        for n in c.left_only:
            nuevos.append(pre + n)
        for n in c.right_only:
            borrados.append(pre + n)
        for n in c.diff_files + c.funny_files:
            cambiados.append(pre + n)
        for n, sub in sorted(c.subdirs.items()):
            recorre(sub, pre + n + "/")

    recorre(filecmp.dircmp(nuevo, viejo, ignore=[]), "")
    return sorted(nuevos), sorted(borrados), sorted(cambiados)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Archiva un skill en la biblioteca pública (copia contenido real).")
    ap.add_argument("skill", help="ruta del skill, o su nombre (se busca en ~/.claude/skills y .claude/skills)")
    ap.add_argument("--biblioteca", help="carpeta de la biblioteca (por defecto $IVAN_SKILLS_DIR o ~/workspace/ivan-skills)")
    ap.add_argument("--aplicar", action="store_true", help="reemplazar la carpeta en la biblioteca y regenerar el README")
    ap.add_argument("--aceptar-avisos", action="store_true", help="seguir con avisos 'revisar' que Ivan ya aceptó")
    ap.add_argument("--permitir-kit", action="store_true", help="archivar un skill del kit privado (solo con OK de Ivan)")
    ap.add_argument("--pack", help=f"carpeta del pack de efectos para buscar su código (por defecto ${ENV_PACK} "
                                   f"o {PACK_POR_DEFECTO}, si existen)")
    ap.add_argument("--lista-privada", help="términos privados para el barrido (ver references/barrido.md)")
    a = ap.parse_args(argv)

    lib = resolver_biblioteca(a.biblioteca)
    origen = resolver_origen(a.skill)
    nombre = os.path.basename(os.path.normpath(origen))
    if not NOMBRE_VALIDO.match(nombre):
        print(f"error: nombre de skill no válido: {nombre!r}", file=sys.stderr)
        return 2
    real = os.path.realpath(origen)
    if not os.path.isfile(os.path.join(real, "SKILL.md")):
        print(f"error: {origen} no es un skill (no tiene SKILL.md)", file=sys.stderr)
        return 2
    destino = os.path.join(lib, "skills", nombre)
    print(f"archivar-skill · {nombre}")
    print(f"  origen: {origen}" + (f" (enlace a {real})" if os.path.islink(origen) else ""))
    print(f"  biblioteca: {lib}")

    avisos: list[str] = []
    tmp = tempfile.mkdtemp(prefix="archivar-")
    try:
        try:
            politica(nombre, real, a.permitir_kit)
            misma = os.path.realpath(destino) == real
            copia = real if misma else os.path.join(tmp, nombre)
            if not misma:
                copiar_contenido(real, copia, avisos)
            huellas_del_pack(copia)
            print("  ✓ política: no es privado, no es del kit (o hay permiso), sin enlaces que salgan del skill")
            pack = a.pack or os.environ.get(ENV_PACK) or os.path.expanduser(PACK_POR_DEFECTO)
            if os.path.isdir(pack):
                sospechosos = codigo_del_pack(copia, indice_del_pack(pack))
                if sospechosos:
                    raise Rechazo("parece código del pack de efectos: " + "; ".join(sospechosos[:5]))
                print("  ✓ código del pack: ninguna coincidencia (pack local consultado)")
            else:
                print("  · código del pack: comprobación omitida (el pack no está en esta máquina)")
        except Rechazo as e:
            print(f"  ✗ RECHAZADO: {e}")
            return 3

        cmd = [sys.executable, "-I", BARRIDO, "--json", copia]
        if a.lista_privada:
            cmd[3:3] = ["--lista-privada", a.lista_privada]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode not in (0, 1):
            print(f"error: el barrido falló: {r.stderr.strip()}", file=sys.stderr)
            return 2
        datos = json.loads(r.stdout)
        for h in datos["hallazgos"]:
            donde = h["archivo"] + (f":{h['linea']}:{h['columna']}" if h["linea"] else "")
            print(f"    {h['nivel'].upper():8} {h['categoria']:18} {donde} — {h['descripcion']}")
        for av in avisos:
            print(f"    REVISAR  {av}")
        if datos["bloquean"]:
            print(f"  ✗ barrido de secretos: {datos['bloquean']} hallazgo(s) que bloquean. NO se archiva.")
            return 1
        if (datos["revisar"] or avisos) and not a.aceptar_avisos:
            print("  ⚠ barrido: sin secretos, pero con avisos. Enséñaselos a Ivan; si los acepta, repite con "
                  "--aceptar-avisos.")
            return 1
        print(f"  ✓ barrido de secretos: sin secretos ({datos['revisar'] + len(avisos)} aviso(s) aceptados)")

        if misma:
            print("  = el origen ya es la carpeta de la biblioteca: no hay nada que copiar.")
        elif os.path.islink(destino):
            print("  ~ en la biblioteca hoy es un ENLACE; se reemplazará por el contenido real.")
        elif os.path.isdir(destino):
            nuevos, borrados, cambiados = diferencias(copia, destino)
            if not (nuevos or borrados or cambiados):
                print("  = idéntico a la copia de la biblioteca: no hay nada que archivar.")
                return 0
            print(f"  ~ ya existe en la biblioteca: {len(cambiados)} modificado(s), {len(nuevos)} nuevo(s), "
                  f"{len(borrados)} que desaparecen (pide OK a Ivan para reemplazar)")
            for etiqueta, lista in (("modificado", cambiados), ("nuevo", nuevos), ("desaparece", borrados)):
                for x in lista[:20]:
                    print(f"      {etiqueta}: {x}")
        else:
            print("  + skill nuevo en la biblioteca")

        licencias = [f for f in os.listdir(copia) if f.upper().startswith(("LICENSE", "LICENCE", "COPYING"))]
        terceros = os.path.join(lib, "TERCEROS.md")
        registrado = False
        if os.path.isfile(terceros):
            with open(terceros, encoding="utf-8") as f:
                registrado = bool(re.search(rf"\b{re.escape(nombre)}\b", f.read()))
        if licencias and not registrado:
            print(f"  ⚠ trae {licencias[0]} (¿es de terceros?) pero no aparece en TERCEROS.md: añade su fila.")
        elif not licencias:
            print("  · si es de terceros: falta su LICENSE original dentro de la carpeta y su fila en TERCEROS.md.")

        if not a.aplicar:
            print("SIMULACIÓN: no se tocó la biblioteca. Para aplicar, repite con --aplicar.")
            return 0
        r = subprocess.run(["git", "-C", lib, "status", "--porcelain", "--", os.path.join("skills", nombre)],
                           capture_output=True, text=True)
        if r.returncode == 0 and r.stdout.strip() and not misma:
            print(f"  ✗ skills/{nombre} tiene cambios sin commit en la biblioteca; revísalos (o haz commit) antes "
                  "de reemplazarlo. No se tocó nada.")
            return 2
        if not misma:
            respaldo = None
            if os.path.lexists(destino):
                respaldo = os.path.join(tmp, "respaldo-anterior")
                shutil.move(destino, respaldo)
            try:
                shutil.copytree(copia, destino, symlinks=True)
            except Exception:
                if os.path.lexists(destino):
                    shutil.rmtree(destino, ignore_errors=True)
                if respaldo:
                    shutil.move(respaldo, destino)
                raise
        r = subprocess.run([sys.executable, "-I", os.path.join(lib, "tools", "gen-readme.py")],
                           capture_output=True, text=True)
        if r.returncode != 0:
            print(f"error: gen-readme falló: {r.stderr.strip()}", file=sys.stderr)
            return 2
        print(f"  ✓ copiado a skills/{nombre} y README regenerado ({r.stdout.strip()})")
        print("Siguiente (con nombres exactos, nunca git add -A):")
        print(f"  git -C {lib} add skills/{nombre} README.md   # + TERCEROS.md si es de terceros")
        print(f'  git -C {lib} commit -m "skill: {nombre} (<origen>)"')
        print(f"  python3 -I {BARRIDO} --git {lib} --rango origin/main..HEAD")
        print("  # Solo con OK explícito de Ivan:")
        print(f"  git -C {lib} pull --rebase origin main")
        print(f"  IVAN_ALLOW_PUSH=1 git -C {lib} push origin main")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    sys.exit(main())
