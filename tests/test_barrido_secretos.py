#!/usr/bin/env python3
"""Pruebas del barrido de secretos de archivar-skill.

Los "secretos" de prueba se ARMAN AL CORRER (concatenando trozos y con valores al azar de
semilla fija): así este repo público nunca contiene una cadena con forma de llave, ni
siquiera falsa (GitHub y los proveedores escanean los repos públicos), y el barrido del
propio repo no se tropieza con sus fixtures.

Correr:  python3 -I tests/test_barrido_secretos.py
"""
import json
import os
import random
import shutil
import string
import subprocess
import sys
import tempfile
import unittest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BARRIDO = os.path.join(RAIZ, "skills", "archivar-skill", "scripts", "barrido_secretos.py")

_R = random.Random(20261015)
ALNUM = string.ascii_letters + string.digits
HEX = "0123456789abcdef"


def azar(n, alfabeto=ALNUM):
    return "".join(_R.choice(alfabeto) for _ in range(n))


def P(*trozos):
    return "".join(trozos)


def ip_publica():
    import ipaddress
    while True:
        ip = ".".join(str(_R.randint(1, 223)) for _ in range(4))
        if ipaddress.ip_address(ip).is_global:
            return ip


# categoría esperada -> línea de texto que la contiene
DEBE_DETECTAR = [
    ("github-token", "ghp_", P("token = '", "gh", "p_", azar(36), "'")),
    ("github-token", "gho_", P("gh", "o_", azar(36))),
    ("github-token", "github_pat_", P("github", "_pat_", azar(22), "_", azar(59))),
    ("stripe", "sk_live_", P("STRIPE = ", "sk", "_live_", azar(24))),
    ("stripe", "rk_live_", P("rk", "_live_", azar(24))),
    ("stripe", "whsec_", P("wh", "sec_", azar(32))),
    ("telegram-bot", "bot de Telegram",
     P("https://api.telegram.org/bot", str(_R.randint(10 ** 8, 10 ** 9 - 1)), ":AA", azar(33, ALNUM + "_-"), "/sendMessage")),
    ("url-firmada", "webhook firmado (Power Automate)",
     P("https://prod-12.westus.logic.azure.com/workflows/", azar(32, HEX),
       "/triggers/manual/paths/invoke?api-version=2016-06-01&sp=%2Ftriggers%2Fmanual%2Frun&sv=1.0&s", "ig=", azar(43))),
    ("apify", "apify_api_", P("apify", "_api_", azar(36))),
    ("google-drive", "enlace a carpeta de Drive", P("https://drive.google.com/drive/", "folders/1", azar(32, ALNUM + "_-"))),
    ("google-drive", "enlace a archivo de Drive", P("https://drive.google.com/file/", "d/1", azar(32, ALNUM + "_-"), "/view")),
    ("google-drive", "enlace a Google Docs", P("https://docs.google.com/spreadsheets/", "d/1", azar(43, ALNUM + "_-"), "/edit")),
    ("google-drive", "ID de Drive en variable", P('DRIVE_', 'FOLDER_ID="1', azar(32), '"')),
    ("clave", "clave del catálogo (número)", P("Catálogo visual (cla", "ve ", str(_R.randint(1000, 9999)), ")")),
    ("clave", "clave entre comillas invertidas", P("acceso con cla", "ve `", str(_R.randint(1000, 9999)), "`")),
    ("clave", "clave más adelante en la línea", P("cla", "ve del visor: ", str(_R.randint(1000, 9999)))),
    ("clave", "contraseña", P("contra", "seña: ", azar(10), "7")),
    ("asignacion-secreta", "var KEY='...'", P("var KE", "Y='", str(_R.randint(1000, 9999)), "';")),
    ("asignacion-secreta", "MIXPOST_TOKEN=...", P("MIXPOST", "_TOKEN=", azar(40))),
    ("asignacion-secreta", "Lightspeed/Vend sin prefijo", P("VEND", "_API_KEY: ", azar(40, ALNUM))),
    ("etiqueta-secreta", "token entre comillas", P('{"to', 'ken": "', azar(32), '"}')),
    ("bearer", "Authorization: Bearer", P("curl -H 'Authorization: Bea", "rer ", azar(40), "'")),
    ("llave-privada", "llave privada", P("-----BEGIN OPENSSH ", "PRIVATE KEY-----")),
    ("aws", "AKIA", P("AK", "IA", azar(16, string.ascii_uppercase + string.digits))),
    ("openai-anthropic", "sk-proj-", P("sk", "-proj-", azar(48))),
    ("openai-anthropic", "sk-ant-", P("sk", "-ant-api03-", azar(80, ALNUM + "_-"))),
    ("firecrawl", "fc-", P("f", "c-", azar(32, HEX))),
    ("google", "AIza", P("AI", "za", azar(35))),
    ("google", "ya29.", P("ya", "29.", azar(60))),
    ("google", "1//0", P("refresh: 1/", "/0", azar(60))),
    ("slack", "xoxb-", P("xo", "xb-", str(_R.randint(10 ** 10, 10 ** 11)), "-", azar(24))),
    ("shopify", "shpat_", P("shp", "at_", azar(32, HEX))),
    ("supabase", "sbp_", P("sb", "p_", azar(40, HEX))),
    ("jwt", "JWT", P("ey", "J", azar(20), ".ey", "J", azar(30), ".", azar(43, ALNUM + "_-"))),
    ("meta", "EAA", P("EA", "A", azar(150))),
    ("npm-hf-sendgrid", "npm_", P("np", "m_", azar(36))),
    ("ip", "IP pública", P("ssh root@", ip_publica())),
    ("ruta-ssh", "ruta a una llave SSH", P("ssh -i ~/.s", "sh/id_", "ed25519_prod usuario@servidor")),
    ("invisible", "carácter invisible", P("texto", "\u200b", "oculto")),
]

NO_DEBE_DETECTAR = [
    "Elige las palabras clave del sitio y los estados clave (reposo/interacción).",
    "| Código | Qué es | Dónde vive / truco clave |",
    "La clave es medir antes de diagnosticar.",
    P("token de ejemplo: gh", "p_", "x" * 36),
    'TOKEN=$(cat ~/.config/token)  # se lee de un archivo privado',
    "API_KEY=${API_KEY}",
    'password = os.environ["DB_PASS"]',
    'export GITHUB_TOKEN="<tu token>"',
    "STRIPE_KEY=tu_llave_aqui",
    "Al final se imprimen como KEY=VALUE para que el agente los lea.",
    "Servidor local: 127.0.0.1:8080 · escucha en 0.0.0.0 · máscara 255.255.255.0",
    "Documentación: 192.0.2.10 y 203.0.113.7 (rangos de ejemplo) · DNS 1.1.1.1 y 8.8.8.8",
    "versión 1.2.3 y v1.2.3.4 y 1.2.3.4.5",
    "Sube el respaldo a Google Drive (https://drive.google.com/) o a docs.google.com",
    "curl -H 'Authorization: Bearer $TOKEN' · Bearer <token> · Bearer ${GITHUB_TOKEN}",
    "Escribe a user@example.com · Co-Authored-By: Bot <noreply@anthropic.com> · 123+ivan@users.noreply.github.com",
    P("AK", "IA", "IOSFODNN7EXAMPLE"),
    P("-----BEGIN PUBLIC ", "KEY-----"),
    "-----BEGIN CERTIFICATE-----",
    "Las llaves viven en ~/.ssh (nunca se publican).",
    "pip install x==1.2.3 · el PIN se pide al usuario",
    P("sk", "-proj-", "XXXXXXXXXXXXXXXXXXXXXXXXXXXX"),
]


def barrer(*args):
    r = subprocess.run([sys.executable, "-I", BARRIDO, "--json", *args], capture_output=True, text=True)
    if r.returncode not in (0, 1):
        raise AssertionError(f"el barrido falló ({r.returncode}): {r.stderr}")
    return r.returncode, json.loads(r.stdout), r.stdout


class TestBarrido(unittest.TestCase):
    def setUp(self):
        self.tmp = self.temporal("barrido-")

    def temporal(self, prefijo):
        d = tempfile.mkdtemp(prefix=prefijo)
        self.addCleanup(shutil.rmtree, d, True)
        return d

    def escribe(self, nombre, texto):
        ruta = os.path.join(self.tmp, nombre)
        os.makedirs(os.path.dirname(ruta), exist_ok=True)
        with open(ruta, "w", encoding="utf-8") as f:
            f.write(texto + "\n")
        return ruta

    def test_detecta_cada_formato(self):
        for cat, nombre, linea in DEBE_DETECTAR:
            with self.subTest(formato=nombre):
                ruta = self.escribe(f"caso-{cat}.md", "texto normal\n" + linea)
                rc, datos, salida = barrer(ruta)
                cats = {h["categoria"] for h in datos["hallazgos"] if h["nivel"] == "bloquea"}
                self.assertEqual(rc, 1, f"{nombre}: debía bloquear; hallazgos={datos['hallazgos']}")
                self.assertIn(cat, cats, f"{nombre}: categoría esperada {cat}, vista {cats}")
                os.remove(ruta)

    def test_no_imprime_los_valores(self):
        todo = "\n".join(l for _, _, l in DEBE_DETECTAR)
        ruta = self.escribe("todo.md", todo)
        for modo in ([], ["--json"]):
            r = subprocess.run([sys.executable, "-I", BARRIDO, *modo, ruta], capture_output=True, text=True)
            self.assertEqual(r.returncode, 1)
            for _, nombre, linea in DEBE_DETECTAR:
                for trozo in linea.split():
                    if len(trozo) >= 16 and any(c.isdigit() for c in trozo):
                        self.assertNotIn(trozo, r.stdout + r.stderr, f"se imprimió el valor de {nombre}")

    def test_sin_falsos_positivos(self):
        for linea in NO_DEBE_DETECTAR:
            with self.subTest(linea=linea[:50]):
                ruta = self.escribe("benigno.md", linea)
                rc, datos, _ = barrer(ruta)
                self.assertEqual(rc, 0, f"falso positivo: {datos['hallazgos']}")
                self.assertEqual(datos["hallazgos"], [], f"aviso inesperado: {datos['hallazgos']}")

    def test_archivos_prohibidos_por_nombre(self):
        for nombre in (".env", ".env.local", "id_rsa", "certs/servidor.pem", "credentials.json"):
            with self.subTest(nombre=nombre):
                d = self.temporal("nombres-")
                ruta = os.path.join(d, nombre)
                os.makedirs(os.path.dirname(ruta), exist_ok=True)
                with open(ruta, "w") as f:
                    f.write("contenido inocente\n")
                rc, datos, _ = barrer(d)
                self.assertEqual(rc, 1)
                self.assertIn("archivo-prohibido", {h["categoria"] for h in datos["hallazgos"]})
        d = self.temporal("nombres-")
        with open(os.path.join(d, ".env.example"), "w") as f:
            f.write("API_URL=https://api.ejemplo.dev\n")
        self.assertEqual(barrer(d)[0], 0, ".env.example es una plantilla: no debe bloquear")

    def test_avisos_para_revisar(self):
        texto = "\n".join([
            P("Los respaldos viven en /con", "fig/respaldos/kit/ y el repo en /ho", "me/ivan/proyectos/x"),
            P("Escríbele a ana.cliente", "@", "gmail.com"),
            P("La base de datos está en 192.168.", "1.20"),
        ])
        ruta = self.escribe("avisos.md", texto)
        rc, datos, _ = barrer(ruta)
        self.assertEqual(rc, 0, "los avisos no bloquean sin --estricto")
        cats = sorted({h["categoria"] for h in datos["hallazgos"]})
        self.assertEqual(cats, ["correo", "ip-privada", "ruta-interna"])
        rc, _, _ = barrer("--estricto", ruta)
        self.assertEqual(rc, 1, "con --estricto los avisos bloquean")

    def test_enlace_simbolico_es_aviso(self):
        d = self.temporal("enlace-")
        os.symlink("/no/existe/en/otra/maquina", os.path.join(d, "skill-enlazado"))
        rc, datos, _ = barrer(d)
        self.assertEqual([h["categoria"] for h in datos["hallazgos"]], ["enlace-simbolico"])

    def test_lista_privada(self):
        lista = self.escribe("privado.txt", "# clientes\nCliente Ficticio Ejemplar\n")
        ruta = self.escribe("nota.md", "Proyecto hecho para cliente ficticio ejemplar en 2026.")
        rc, datos, _ = barrer("--lista-privada", lista, ruta)
        self.assertEqual(rc, 1)
        self.assertIn("lista-privada", {h["categoria"] for h in datos["hallazgos"]})

    def test_historial_git(self):
        repo = self.temporal("historial-")
        def git(*a):
            subprocess.run(["git", "-C", repo, "-c", "user.name=Prueba", "-c", "user.email=prueba@example.com",
                            "-c", "commit.gpgsign=false", *a], check=True, capture_output=True)
        git("init", "-q")
        llave = P("apify", "_api_", azar(36))
        with open(os.path.join(repo, "a.md"), "w") as f:
            f.write("hola\n" + llave + "\n")
        git("add", "a.md"); git("commit", "-q", "-m", "primero")
        with open(os.path.join(repo, "a.md"), "w") as f:
            f.write("hola\n")
        git("commit", "-q", "-am", "quita la llave")
        self.assertEqual(barrer(repo)[0], 0, "el árbol actual ya está limpio")
        rc, datos, salida = barrer("--git", repo, "--rango", "HEAD")
        self.assertEqual(rc, 1, "el historial conserva la llave: debe bloquear")
        h = [x for x in datos["hallazgos"] if x["categoria"] == "apify"]
        self.assertEqual(len(h), 1)
        self.assertEqual((h[0]["archivo"], h[0]["linea"]), ("a.md", 2))
        self.assertNotIn(llave, salida)
        # Un secreto en el MENSAJE del commit también cuenta.
        git("commit", "-q", "--allow-empty", "-m", P("nota ", "gh", "p_", azar(36)))
        rc, datos, _ = barrer("--git", repo, "--rango", "HEAD~1..HEAD")
        self.assertEqual(rc, 1)
        self.assertEqual(datos["hallazgos"][0]["archivo"], "(mensaje del commit)")

    def test_el_propio_repo_esta_limpio(self):
        """Barrido de TODO el árbol de la biblioteca: 0 hallazgos que bloquean."""
        rc, datos, _ = barrer(RAIZ)
        bloquean = [h for h in datos["hallazgos"] if h["nivel"] == "bloquea"]
        self.assertEqual(bloquean, [], "el repo tiene hallazgos que bloquean")
        # Avisos conocidos y documentados: rutas de contenedores en auditoria-vps (decisión
        # pendiente de Ivan) y, mientras existan, los enlaces del kit privado.
        for h in datos["hallazgos"]:
            permitido = (h["categoria"] == "ruta-interna" and h["archivo"].startswith("skills/auditoria-vps/")) or \
                        (h["categoria"] == "enlace-simbolico" and h["archivo"].startswith("skills/"))
            self.assertTrue(permitido, f"aviso no esperado: {h}")


if __name__ == "__main__":
    unittest.main(verbosity=1)
