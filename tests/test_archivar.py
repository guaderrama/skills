#!/usr/bin/env python3
"""Pruebas de archivar.py: copia contenido real, rechaza privados/kit/pack y no pisa nada.

Cada prueba crea una biblioteca temporal (repo git con tools/gen-readme.py) y skills de
prueba en carpetas temporales; el repo real no se toca. Lo que tiene forma de secreto o de
ruta interna se arma al correr (ver test_barrido_secretos.py).

Correr:  python3 -I tests/test_archivar.py
"""
import os
import random
import shutil
import string
import subprocess
import sys
import tempfile
import unittest
import zipfile

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARCHIVAR = os.path.join(RAIZ, "skills", "archivar-skill", "scripts", "archivar.py")
SIN_PACK = os.path.join(tempfile.gettempdir(), "no-existe-pack-de-prueba")
# Carpeta local del pack de efectos (privado); el nombre se arma por trozos como en archivar.py.
PACK = os.environ.get("ANIM" + "MASTER_PACK") or os.path.expanduser("~/workspace/anim" + "master-pack")


def P(*trozos):
    return "".join(trozos)


def git(repo, *args):
    subprocess.run(["git", "-C", repo, "-c", "user.name=Prueba", "-c", "user.email=prueba@example.com",
                    "-c", "commit.gpgsign=false", *args], check=True, capture_output=True)


class Base(unittest.TestCase):
    def temporal(self, prefijo):
        d = tempfile.mkdtemp(prefix=prefijo)
        self.addCleanup(shutil.rmtree, d, True)
        return d

    def setUp(self):
        self.lib = self.temporal("biblioteca-")
        os.makedirs(os.path.join(self.lib, "tools"))
        os.makedirs(os.path.join(self.lib, "skills"))
        shutil.copy2(os.path.join(RAIZ, "tools", "gen-readme.py"), os.path.join(self.lib, "tools"))
        self.skill_existente("base", "Skill base de la biblioteca de prueba.")
        git(self.lib, "init", "-q")
        git(self.lib, "add", ".")
        git(self.lib, "commit", "-q", "-m", "inicio")
        self.fuera = self.temporal("skills-fuera-")

    def skill_existente(self, nombre, desc, extra=None):
        d = os.path.join(self.lib, "skills", nombre)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "SKILL.md"), "w") as f:
            f.write(f"---\nname: {nombre}\ndescription: {desc}\n---\n\n# {nombre}\n")
        for rel, txt in (extra or {}).items():
            with open(os.path.join(d, rel), "w") as f:
                f.write(txt)
        return d

    def skill(self, nombre, cuerpo="Instrucciones de prueba.", archivos=None, base=None):
        d = os.path.join(base or self.fuera, nombre)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, "SKILL.md"), "w") as f:
            f.write(f"---\nname: {nombre}\ndescription: Skill de prueba {nombre}.\n---\n\n{cuerpo}\n")
        for rel, txt in (archivos or {}).items():
            ruta = os.path.join(d, rel)
            os.makedirs(os.path.dirname(ruta), exist_ok=True)
            with open(ruta, "w") as f:
                f.write(txt)
        return d

    def archivar(self, origen, *opciones, pack=SIN_PACK):
        r = subprocess.run([sys.executable, "-I", ARCHIVAR, origen, "--biblioteca", self.lib, "--pack", pack,
                            *opciones], capture_output=True, text=True)
        return r.returncode, r.stdout + r.stderr

    def estado_lib(self):
        r = subprocess.run(["git", "-C", self.lib, "status", "--porcelain", "--untracked-files=all"],
                           capture_output=True, text=True, check=True)
        return r.stdout

    def enlaces_en(self, ruta):
        return [os.path.join(a, x) for a, ds, fs in os.walk(ruta) for x in ds + fs
                if os.path.islink(os.path.join(a, x))]


class TestArchivar(Base):
    def test_copia_contenido_y_no_enlaces(self):
        real = self.skill("demo", archivos={"references/guia.md": "Guía.\n", "scripts/x.sh": "echo hola\n"})
        os.symlink("references/guia.md", os.path.join(real, "atajo.md"))  # enlace INTERNO: se copia su contenido
        instalado = os.path.join(self.temporal("home-skills-"), "demo")
        os.symlink(real, instalado)  # como los skills enlazados de ~/.claude/skills
        rc, out = self.archivar(instalado)
        self.assertEqual(rc, 0, out)
        self.assertIn("SIMULACIÓN", out)
        self.assertEqual(self.estado_lib(), "", "la simulación no debe tocar la biblioteca")
        rc, out = self.archivar(instalado, "--aplicar")
        self.assertEqual(rc, 0, out)
        destino = os.path.join(self.lib, "skills", "demo")
        self.assertFalse(os.path.islink(destino), "debe ser una carpeta real, no un enlace")
        self.assertEqual(self.enlaces_en(destino), [], "no debe quedar ningún enlace")
        with open(os.path.join(destino, "atajo.md")) as f:
            self.assertEqual(f.read(), "Guía.\n")
        self.assertTrue(os.path.isfile(os.path.join(destino, "scripts", "x.sh")))
        with open(os.path.join(self.lib, "README.md")) as f:
            self.assertIn("[demo](skills/demo/SKILL.md)", f.read())
        self.assertIn("IVAN_ALLOW_PUSH=1", out)
        self.assertNotIn("add -A", out.replace("nunca git add -A", ""))

    def test_reemplazo_entero_sin_restos(self):
        self.skill_existente("demo", "Versión vieja.", {"viejo.md": "resto de la versión anterior\n"})
        git(self.lib, "add", "."); git(self.lib, "commit", "-q", "-m", "demo viejo")
        nuevo = self.skill("demo", "Versión nueva.")
        rc, out = self.archivar(nuevo)
        self.assertEqual(rc, 0, out)
        self.assertIn("desaparece: viejo.md", out)
        rc, out = self.archivar(nuevo, "--aplicar")
        self.assertEqual(rc, 0, out)
        self.assertFalse(os.path.exists(os.path.join(self.lib, "skills", "demo", "viejo.md")))

    def test_no_pisa_cambios_sin_commit(self):
        d = self.skill_existente("demo", "Versión comprometida.")
        git(self.lib, "add", "."); git(self.lib, "commit", "-q", "-m", "demo")
        with open(os.path.join(d, "SKILL.md"), "a") as f:
            f.write("edición local sin commit\n")
        rc, out = self.archivar(self.skill("demo", "Otra versión."), "--aplicar")
        self.assertEqual(rc, 2, out)
        with open(os.path.join(d, "SKILL.md")) as f:
            self.assertIn("edición local sin commit", f.read())

    def test_identico_no_hace_nada(self):
        d = self.skill_existente("demo", "Igual.")
        git(self.lib, "add", "."); git(self.lib, "commit", "-q", "-m", "demo")
        copia = os.path.join(self.fuera, "demo")
        shutil.copytree(d, copia)
        rc, out = self.archivar(copia, "--aplicar")
        self.assertEqual(rc, 0, out)
        self.assertIn("idéntico", out)
        self.assertEqual(self.estado_lib(), "")

    def test_rechaza_privado_por_nombre_aunque_haya_permiso(self):
        rc, out = self.archivar(self.skill("awwwards-effects"), "--permitir-kit")
        self.assertEqual(rc, 3, out)
        self.assertIn("privado", out)

    def test_rechaza_marcador_privado(self):
        d = self.skill("notas-internas", archivos={".privado": ""})
        rc, out = self.archivar(d)
        self.assertEqual(rc, 3, out)

    def test_rechaza_kit_salvo_permiso(self):
        d = self.skill("qa-premium")
        rc, out = self.archivar(d)
        self.assertEqual(rc, 3, out)
        self.assertIn("kit privado", out)
        rc, out = self.archivar(d, "--permitir-kit")
        self.assertEqual(rc, 0, out)
        kit = os.path.join(self.temporal("kit-"), "ivan-web-studio", "skills")
        rc, out = self.archivar(self.skill("otro-del-kit", base=kit))
        self.assertEqual(rc, 3, "un skill dentro de ivan-web-studio/skills/ es del kit aunque el nombre sea nuevo")

    def test_rechaza_referencias_al_pack(self):
        for texto in (P("Copia el efecto desde ~/workspace/anim", "master-pack/ antes."),
                      P("export ANIM", "MASTER_PACK=/ruta"),
                      P("bash scripts/extract", "-effect.sh scroll-14")):
            with self.subTest(texto=texto[:30]):
                rc, out = self.archivar(self.skill("efectos-demo", archivos={"notas.md": texto + "\n"}))
                self.assertEqual(rc, 3, out)
                self.assertIn("pack de efectos", out)
                shutil.rmtree(os.path.join(self.fuera, "efectos-demo"))

    def test_rechaza_enlace_que_sale_del_skill(self):
        secreto = os.path.join(self.temporal("fuera-"), "llaves.txt")
        with open(secreto, "w") as f:
            f.write("contenido ajeno\n")
        d = self.skill("con-enlace")
        os.symlink(secreto, os.path.join(d, "llaves.txt"))
        rc, out = self.archivar(d, "--aplicar")
        self.assertEqual(rc, 3, out)
        self.assertIn("sale del skill", out)
        self.assertEqual(self.estado_lib(), "")

    def test_bloquea_secretos_y_no_toca_la_biblioteca(self):
        alfabeto = string.ascii_letters + string.digits
        azar = random.Random(1)
        llave = P("apify", "_api_", "".join(azar.choice(alfabeto) for _ in range(36)))
        d = self.skill("con-llave", archivos={"config.md": f"APIFY = {llave}\n"})
        rc, out = self.archivar(d, "--aplicar")
        self.assertEqual(rc, 1, out)
        self.assertNotIn(llave, out, "nunca se imprime el valor")
        self.assertEqual(self.estado_lib(), "")

    def test_avisos_requieren_aceptacion(self):
        d = self.skill("con-ruta", archivos={"notas.md": P("Los datos están en /con", "fig/workspace/proyecto-x\n")})
        rc, out = self.archivar(d)
        self.assertEqual(rc, 1, out)
        self.assertIn("--aceptar-avisos", out)
        rc, out = self.archivar(d, "--aceptar-avisos")
        self.assertEqual(rc, 0, out)

    @unittest.skipUnless(os.path.isdir(PACK), "el pack de efectos no está en esta máquina")
    def test_rechaza_codigo_del_pack(self):
        """Un archivo del pack (leído en memoria, solo en una carpeta temporal) debe rechazarse."""
        muestra = None
        for actual, _, archivos in sorted(os.walk(PACK)):
            for a in sorted(archivos):
                if a.lower().endswith(".zip") and muestra is None:
                    with zipfile.ZipFile(os.path.join(actual, a)) as z:
                        for i in z.infolist():
                            if i.filename.endswith(".js") and "__MACOSX" not in i.filename and 4000 < i.file_size < 20000:
                                muestra = z.read(i).decode("utf-8", "replace")
                                break
        self.assertIsNotNone(muestra, "no encontré un .js de muestra en el pack")
        d = self.skill("efecto-portado", archivos={"assets/efecto.js": muestra})
        rc, out = self.archivar(d, pack=PACK)
        self.assertEqual(rc, 3, out)
        self.assertIn("código del pack", out)

    @unittest.skipUnless(os.path.isdir(PACK), "el pack de efectos no está en esta máquina")
    def test_licencias_no_son_codigo_del_pack(self):
        """El texto MIT también viene en librerías de los zips: no debe confundirse con código del pack."""
        with open(os.path.join(RAIZ, "skills", "grill-me", "LICENSE.txt")) as f:
            mit = f.read()
        cabecera = "/*\n" + mit + "*/\nexport const saludo = () => 'hola desde un skill propio';\n"
        d = self.skill("con-licencia", archivos={"LICENSE.txt": mit, "assets/x.js": cabecera})
        rc, out = self.archivar(d, pack=PACK)
        self.assertEqual(rc, 0, out)

    def test_los_skills_actuales_pasan_la_politica(self):
        """Ningún skill real de la biblioteca (salvo los enlaces del kit) es rechazado: sin falsos positivos."""
        pack = PACK if os.path.isdir(PACK) else SIN_PACK
        for nombre in sorted(os.listdir(os.path.join(RAIZ, "skills"))):
            ruta = os.path.join(RAIZ, "skills", nombre)
            if os.path.islink(ruta) or not os.path.isfile(os.path.join(ruta, "SKILL.md")):
                continue
            with self.subTest(skill=nombre):
                rc, out = self.archivar(ruta, "--aceptar-avisos", pack=pack)
                self.assertEqual(rc, 0, out)


if __name__ == "__main__":
    unittest.main(verbosity=1)
