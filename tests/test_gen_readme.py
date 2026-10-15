#!/usr/bin/env python3
"""Pruebas de tools/gen-readme.py: portable, idempotente, no borra entradas, lee bien el YAML.

Correr:  python3 -I tests/test_gen_readme.py
"""
import datetime
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GEN = os.path.join(RAIZ, "tools", "gen-readme.py")


def correr(raiz, *args):
    r = subprocess.run([sys.executable, "-I", GEN, "--raiz", raiz, *args], capture_output=True, text=True)
    return r.returncode, r.stdout + r.stderr


class TestGenReadme(unittest.TestCase):
    def temporal(self):
        d = tempfile.mkdtemp(prefix="gen-readme-")
        self.addCleanup(shutil.rmtree, d, True)
        os.makedirs(os.path.join(d, "skills"))
        return d

    def skill(self, raiz, nombre, frontmatter):
        d = os.path.join(raiz, "skills", nombre)
        os.makedirs(d)
        with open(os.path.join(d, "SKILL.md"), "w", encoding="utf-8") as f:
            f.write(f"---\nname: {nombre}\n{frontmatter}\n---\n\n# {nombre}\n")

    def leer(self, raiz):
        with open(os.path.join(raiz, "README.md"), encoding="utf-8") as f:
            return f.read()

    def test_el_readme_del_repo_esta_al_dia(self):
        rc, out = correr(RAIZ, "--comprobar")
        self.assertEqual(rc, 0, out)

    def test_idempotente_sobre_una_copia_del_repo(self):
        d = tempfile.mkdtemp(prefix="gen-readme-copia-")
        self.addCleanup(shutil.rmtree, d, True)
        shutil.copytree(os.path.join(RAIZ, "skills"), os.path.join(d, "skills"), symlinks=True)
        shutil.copy2(os.path.join(RAIZ, "README.md"), d)
        antes = self.leer(d)
        for _ in range(2):
            rc, out = correr(d)
            self.assertEqual(rc, 0, out)
        self.assertEqual(self.leer(d), antes, "dos corridas seguidas no deben cambiar el README")

    def test_lee_descripciones_yaml(self):
        d = self.temporal()
        casos = {
            "plegada": ("description: >\n  Primera línea\n  segunda línea.\nallowed-tools: Bash",
                        "Primera línea segunda línea."),
            "literal": ("description: |-\n  Uno\n  dos", "Uno dos"),
            "dobles": ('description: "Dice \\"hola\\" y sigue\n  en otra línea"', 'Dice "hola" y sigue en otra línea'),
            "simples": ("description: 'It''s fine'", "It's fine"),
            "plana": ("description: Texto plano\n  que continúa.\nlicense: MIT", "Texto plano que continúa."),
            "tuberia": ("description: Usa a | b en la tabla", "Usa a \\| b en la tabla"),
            "sin-desc": ("license: MIT", "(sin description)"),
        }
        for nombre, (fm, _) in casos.items():
            self.skill(d, nombre, fm)
        rc, out = correr(d)
        self.assertEqual(rc, 0, out)
        readme = self.leer(d)
        for nombre, (_, esperado) in casos.items():
            with self.subTest(caso=nombre):
                self.assertIn(f"| [{nombre}](skills/{nombre}/SKILL.md) | {esperado} |", readme)
        self.assertNotIn("| > ", readme)

    def test_no_borra_entradas_de_enlaces_que_no_resuelven(self):
        d = self.temporal()
        self.skill(d, "local", "description: Un skill normal.")
        os.symlink("/ruta/de/otro/servidor/kit-x", os.path.join(d, "skills", "kit-x"))
        os.symlink("/ruta/de/otro/servidor/kit-y", os.path.join(d, "skills", "kit-y"))
        with open(os.path.join(d, "README.md"), "w", encoding="utf-8") as f:
            f.write("| [kit-x](skills/kit-x/SKILL.md) | Descripción que ya estaba. |\n")
        rc, out = correr(d)
        self.assertEqual(rc, 0, out)
        readme = self.leer(d)
        self.assertIn("| [kit-x](skills/kit-x/SKILL.md) | Descripción que ya estaba. |", readme)
        self.assertIn("| [kit-y](skills/kit-y/SKILL.md) | (SKILL.md no disponible en esta máquina) |", readme)
        self.assertIn("3 skills", readme)

    def test_carpeta_sin_skill_md_no_es_un_skill(self):
        d = self.temporal()
        self.skill(d, "uno", "description: Uno.")
        os.makedirs(os.path.join(d, "skills", "a-medias"))
        correr(d)
        self.assertNotIn("a-medias", self.leer(d))

    def test_la_fecha_solo_cambia_si_cambia_el_indice(self):
        d = self.temporal()
        self.skill(d, "uno", "description: Uno.")
        correr(d)
        with open(os.path.join(d, "README.md"), encoding="utf-8") as f:
            texto = f.read()
        hoy = datetime.date.today().isoformat()
        viejo = texto.replace(f"actualizado {hoy}.", "actualizado 2000-01-01.")
        with open(os.path.join(d, "README.md"), "w", encoding="utf-8") as f:
            f.write(viejo)
        rc, out = correr(d)
        self.assertIn("sin cambios", out)
        self.assertEqual(self.leer(d), viejo, "sin cambios en el índice no se toca la fecha")
        rc, out = correr(d, "--comprobar")
        self.assertEqual(rc, 0)
        self.skill(d, "dos", "description: Dos.")
        rc, out = correr(d, "--comprobar")
        self.assertEqual(rc, 1, "un skill nuevo deja el README desactualizado")
        correr(d)
        self.assertIn(f"actualizado {hoy}.", self.leer(d))


if __name__ == "__main__":
    unittest.main(verbosity=1)
