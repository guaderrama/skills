#!/usr/bin/env python3
"""Pruebas de install.sh en un HOME temporal: destinos configurables, sin enlaces rotos,
idempotente y sin pisar lo instalado sin avisar.

Correr:  python3 -I tests/test_install.py
"""
import filecmp
import os
import shutil
import subprocess
import tempfile
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INSTALL = os.path.join(RAIZ, "install.sh")


def skills_reales(raiz=RAIZ):
    base = os.path.join(raiz, "skills")
    return sorted(n for n in os.listdir(base)
                  if not os.path.islink(os.path.join(base, n)) and os.path.isfile(os.path.join(base, n, "SKILL.md")))


def foto(carpeta):
    """Estado de una carpeta (rutas, tipo y contenido) para comparar antes/después."""
    out = {}
    for actual, dirs, archivos in os.walk(carpeta):
        for x in sorted(dirs + archivos):
            ruta = os.path.join(actual, x)
            rel = os.path.relpath(ruta, carpeta)
            if os.path.islink(ruta):
                out[rel] = ("enlace", os.readlink(ruta))
            elif os.path.isfile(ruta):
                with open(ruta, "rb") as f:
                    out[rel] = ("archivo", f.read())
            else:
                out[rel] = ("carpeta",)
    return out


class TestInstall(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="home con espacios-")
        self.addCleanup(shutil.rmtree, self.home, True)

    def correr(self, *args, env_extra=None, script=INSTALL):
        env = {"HOME": self.home, "PATH": os.environ.get("PATH", "/usr/bin:/bin"), "LANG": "C.UTF-8"}
        env.update(env_extra or {})
        r = subprocess.run(["bash", script, *args], capture_output=True, text=True, env=env)
        return r.returncode, r.stdout + r.stderr

    def enlaces(self, carpeta):
        return [os.path.join(a, x) for a, ds, fs in os.walk(carpeta) for x in ds + fs
                if os.path.islink(os.path.join(a, x))]

    def test_all_dos_veces_es_idempotente_y_sin_enlaces(self):
        destino = os.path.join(self.home, ".claude", "skills")
        rc, out = self.correr("all")
        self.assertEqual(rc, 0, out)
        self.assertEqual(sorted(os.listdir(destino)), skills_reales(), "debe instalar todos los skills reales")
        self.assertEqual(self.enlaces(destino), [], "no debe crear ningún enlace (ni roto ni no)")
        for s in skills_reales():
            cmp = filecmp.dircmp(os.path.join(RAIZ, "skills", s), os.path.join(destino, s))
            self.assertFalse(cmp.left_only or cmp.right_only or cmp.diff_files, f"{s} no quedó idéntico")
        antes = foto(self.home)
        rc, out = self.correr("all")
        self.assertEqual(rc, 0, out)
        self.assertEqual(foto(self.home), antes, "la segunda corrida no debe cambiar nada")
        self.assertIn("ya instalado e idéntico", out)
        self.assertEqual(os.listdir(self.home), [".claude"], "no debe dejar restos (temporales, respaldos)")

    def test_destinos_configurables(self):
        claude = os.path.join(self.home, "otra ruta", "skills claude")
        codex = os.path.join(self.home, "codex home")
        rc, out = self.correr("--target", "both", "seo", "caveman",
                              env_extra={"CLAUDE_SKILLS_DIR": claude, "CODEX_HOME": codex})
        self.assertEqual(rc, 0, out)
        for d in (claude, os.path.join(codex, "skills")):
            self.assertEqual(sorted(os.listdir(d)), ["caveman", "seo"], d)
        self.assertFalse(os.path.exists(os.path.join(self.home, ".claude")), "no debe usar ~/.claude si hay destino")
        rc, out = self.correr("codex", "grill-me")  # forma corta, compatible con la del PR #1
        self.assertEqual(rc, 0, out)
        self.assertTrue(os.path.isfile(os.path.join(self.home, ".codex", "skills", "grill-me", "SKILL.md")))

    def test_no_pisa_lo_distinto_sin_forzar(self):
        self.correr("seo")
        skill_md = os.path.join(self.home, ".claude", "skills", "seo", "SKILL.md")
        resto = os.path.join(self.home, ".claude", "skills", "seo", "obsoleto.md")
        with open(skill_md, "a") as f:
            f.write("\nedición local\n")
        with open(resto, "w") as f:
            f.write("archivo de una versión vieja\n")
        rc, out = self.correr("seo")
        self.assertEqual(rc, 3, out)
        self.assertIn("es distinto", out)
        with open(skill_md) as f:
            self.assertIn("edición local", f.read())
        rc, out = self.correr("--forzar", "seo")
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.exists(resto), "con --forzar se reemplaza entero, sin restos")
        with open(skill_md) as f:
            self.assertNotIn("edición local", f.read())
        respaldos = os.path.join(self.home, ".claude", "skills.respaldos")
        guardado = os.listdir(respaldos)
        self.assertEqual(len(guardado), 1)
        with open(os.path.join(respaldos, guardado[0], "SKILL.md")) as f:
            self.assertIn("edición local", f.read(), "la versión anterior debe quedar respaldada")

    def test_no_toca_un_enlace_en_el_destino(self):
        destino = os.path.join(self.home, ".claude", "skills")
        os.makedirs(destino)
        os.symlink("/ruta/del/kit/seo", os.path.join(destino, "seo"))
        rc, out = self.correr("seo", "--forzar")
        self.assertEqual(rc, 3, out)
        self.assertEqual(os.readlink(os.path.join(destino, "seo")), "/ruta/del/kit/seo")

    def test_simular_no_cambia_nada(self):
        rc, out = self.correr("--simular", "all")
        self.assertEqual(rc, 0, out)
        self.assertIn("(simulación)", out)
        self.assertEqual(os.listdir(self.home), [])

    def test_nombres_invalidos_o_inexistentes(self):
        for nombre in ("../../etc", "no-existe-este-skill", "Seo"):
            with self.subTest(nombre=nombre):
                rc, out = self.correr(nombre)
                self.assertEqual(rc, 2, out)
        self.assertEqual(os.listdir(self.home), [], "no debe crear nada")

    def test_enlaces_de_la_biblioteca_no_se_instalan(self):
        """Una biblioteca con skills enlazados (como los 9 del kit): no se copian enlaces rotos."""
        lib = tempfile.mkdtemp(prefix="lib-")
        self.addCleanup(shutil.rmtree, lib, True)
        os.makedirs(os.path.join(lib, "skills"))
        shutil.copy2(INSTALL, lib)
        shutil.copytree(os.path.join(RAIZ, "skills", "grill-me"), os.path.join(lib, "skills", "grill-me"))
        os.symlink("/ruta/de/otro/servidor/qa-premium", os.path.join(lib, "skills", "qa-premium"))
        rc, out = self.correr("all", script=os.path.join(lib, "install.sh"))
        self.assertEqual(rc, 0, out)
        self.assertIn("kit privado ivan-web-studio", out)
        destino = os.path.join(self.home, ".claude", "skills")
        self.assertEqual(os.listdir(destino), ["grill-me"])
        self.assertEqual(self.enlaces(destino), [])
        rc, out = self.correr("qa-premium", script=os.path.join(lib, "install.sh"))
        self.assertEqual(rc, 2, "pedirlo por nombre es un error explícito")

    def test_skill_con_enlace_interno_no_se_instala(self):
        lib = tempfile.mkdtemp(prefix="lib-")
        self.addCleanup(shutil.rmtree, lib, True)
        os.makedirs(os.path.join(lib, "skills", "raro"))
        shutil.copy2(INSTALL, lib)
        with open(os.path.join(lib, "skills", "raro", "SKILL.md"), "w") as f:
            f.write("---\nname: raro\n---\n")
        os.symlink("/no/existe", os.path.join(lib, "skills", "raro", "dato.md"))
        rc, out = self.correr("raro", script=os.path.join(lib, "install.sh"))
        self.assertEqual(rc, 2, out)
        self.assertFalse(os.path.exists(os.path.join(self.home, ".claude", "skills", "raro")))


if __name__ == "__main__":
    unittest.main(verbosity=1)
