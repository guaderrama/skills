#!/usr/bin/env python3
"""Pruebas de licencias de terceros: cada aviso viaja con su copia y coincide con TERCEROS.md.

Correr:  python3 -I tests/test_licencias.py
"""
import hashlib
import os
import re
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(RAIZ, "skills")
FILA = re.compile(r"^\| ([a-z0-9-]+) \| `[^`]*` \| ([^|]+) \| (.+) \|$", re.MULTILINE)
ARCHIVO = re.compile(r"([\w.-]+\.txt) `([0-9a-f]{12})`")
ES_LICENCIA = re.compile(r"^(LICEN[CS]E|COPYING)", re.IGNORECASE)


def filas():
    with open(os.path.join(RAIZ, "TERCEROS.md"), encoding="utf-8") as f:
        texto = f.read()
    return {m.group(1): (m.group(2).strip(), ARCHIVO.findall(m.group(3))) for m in FILA.finditer(texto)}


def con_licencia():
    out = {}
    for n in sorted(os.listdir(SKILLS)):
        d = os.path.join(SKILLS, n)
        if os.path.islink(d) or not os.path.isdir(d):
            continue
        lic = sorted(a for a in os.listdir(d) if ES_LICENCIA.match(a))
        if lic:
            out[n] = lic
    return out


class TestLicencias(unittest.TestCase):
    def test_cada_carpeta_con_licencia_esta_registrada(self):
        registradas = filas()
        for skill, archivos in con_licencia().items():
            with self.subTest(skill=skill):
                self.assertIn(skill, registradas, f"{skill} trae licencia pero no tiene fila en TERCEROS.md")
                self.assertEqual(sorted(a for a, _ in registradas[skill][1]), archivos)

    def test_cada_fila_coincide_con_su_archivo(self):
        for skill, (licencia, archivos) in filas().items():
            for nombre, huella in archivos:
                with self.subTest(skill=skill, archivo=nombre):
                    ruta = os.path.join(SKILLS, skill, nombre)
                    self.assertTrue(os.path.isfile(ruta), f"falta {ruta}")
                    with open(ruta, "rb") as f:
                        datos = f.read()
                    self.assertEqual(hashlib.sha256(datos).hexdigest()[:12], huella,
                                     "el archivo de licencia no es el texto original registrado")
                    texto = datos.decode("utf-8")
                    if licencia == "MIT":
                        self.assertIn("Permission is hereby granted", texto)
                        self.assertRegex(texto, r"Copyright \(c\) \d{4} \S")
                    elif licencia == "Apache-2.0":
                        self.assertIn("Apache License", texto)
                        self.assertIn("Version 2.0", texto)
                    else:
                        self.fail(f"licencia no reconocida en TERCEROS.md: {licencia}")

    def test_los_terceros_conocidos_tienen_licencia(self):
        """Los 23 skills de terceros identificados el 15/10/2026 deben llevar su aviso."""
        esperados = {"seo", "seo-audit", "seo-competitor-pages", "seo-content", "seo-geo", "seo-hreflang",
                     "seo-images", "seo-page", "seo-plan", "seo-programmatic", "seo-schema", "seo-sitemap",
                     "seo-technical", "caveman", "diagnose", "grill-me", "improve-codebase-architecture",
                     "zoom-out", "threejs-webgl", "lightweight-3d-effects", "lottie-animations",
                     "blender-web-pipeline", "frontend-design"}
        faltan = sorted(n for n in esperados if os.path.isdir(os.path.join(SKILLS, n)) and n not in con_licencia())
        self.assertEqual(faltan, [], "skills de terceros sin su archivo de licencia")


if __name__ == "__main__":
    unittest.main(verbosity=1)
