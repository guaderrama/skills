#!/usr/bin/env python3
"""Pruebas de portabilidad: un clon de la biblioteca funciona en cualquier máquina.

- Ningún enlace simbólico (en otra máquina quedarían rotos; así llegaron los 9 del kit).
- Ninguna ruta absoluta de este servidor, salvo las rutas de contenedores de auditoria-vps
  (documentadas: si ese skill sigue siendo público es una decisión pendiente de Ivan).

Correr:  python3 -I tests/test_portable.py
"""
import os
import re
import subprocess
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Por trozos, para que esta prueba no se encuentre a sí misma.
RUTA_SERVIDOR = re.compile(r"(?<![\w./-])/" + "config/")
PERMITIDAS = {"skills/auditoria-vps/SKILL.md"}


def versionados():
    r = subprocess.run(["git", "-C", RAIZ, "ls-files", "-s"], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    return [linea.split(None, 3) for linea in r.stdout.splitlines()]


class TestPortable(unittest.TestCase):
    def test_sin_enlaces_simbolicos(self):
        enlaces = [os.path.relpath(os.path.join(a, x), RAIZ) for a, ds, fs in os.walk(RAIZ)
                   for x in ds + fs if os.path.islink(os.path.join(a, x)) and "/.git" not in a + "/"]
        self.assertEqual(enlaces, [])
        filas = versionados()
        if filas is not None:
            self.assertEqual([f[3] for f in filas if f[0] == "120000"], [], "git guarda enlaces simbólicos")

    def test_sin_rutas_de_este_servidor(self):
        filas = versionados()
        archivos = [f[3] for f in filas] if filas is not None else [
            os.path.relpath(os.path.join(a, x), RAIZ) for a, _, fs in os.walk(RAIZ) for x in fs if "/.git" not in a + "/"]
        hallazgos = []
        for rel in archivos:
            if rel in PERMITIDAS:
                continue
            with open(os.path.join(RAIZ, rel), "rb") as f:
                datos = f.read()
            if b"\x00" in datos[:8192]:
                continue
            for n, linea in enumerate(datos.decode("utf-8", "replace").splitlines(), 1):
                if RUTA_SERVIDOR.search(linea):
                    hallazgos.append(f"{rel}:{n}")
        self.assertEqual(hallazgos, [])


if __name__ == "__main__":
    unittest.main(verbosity=1)
