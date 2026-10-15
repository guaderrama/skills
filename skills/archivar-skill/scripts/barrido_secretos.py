#!/usr/bin/env python3
"""Barrido de secretos para la biblioteca PÚBLICA de skills (lo usa archivar-skill).

Por qué existe: la biblioteca es un repo público; lo que entra en su historial no se borra
nunca. Este barrido es la última puerta antes de publicar y busca los formatos REALES de
llaves que existen en los servidores de Ivan (GitHub, Stripe, Telegram, webhooks firmados,
Apify, enlaces de Drive, "clave"/KEY=, llaves privadas, .env, IPs...).

Uso:
  python3 -I barrido_secretos.py RUTA [RUTA ...]           archivos o carpetas
  python3 -I barrido_secretos.py --git REPO [--rango A..B]  líneas añadidas en commits (git log -p)
Opciones:
  --json             salida para máquinas (la usan archivar.py y las pruebas)
  --estricto         los avisos "revisar" también bloquean
  --lista-privada F  archivo con términos que nunca deben publicarse (clientes, dominios,
                     correos), uno por línea. Por defecto: $ARCHIVAR_LISTA_PRIVADA o
                     ~/.config/archivar-skill/privado.txt si existe. Esa lista NO va al repo.

Nunca imprime el valor encontrado: solo categoría, archivo:línea:columna y longitud.
Códigos de salida: 0 = limpio (o solo avisos sin --estricto) · 1 = hay hallazgos que
bloquean · 2 = error de uso.
"""
from __future__ import annotations

import argparse
import ipaddress
import json
import os
import re
import subprocess
import sys

BLOQUEA = "bloquea"
REVISAR = "revisar"

# Valores que son plantillas o ejemplos, no secretos ("TU_TOKEN", "xxxx", "<token>", "${VAR}").
_PLANTILLA = re.compile(
    r"(?i)(x{4,}|\*{3,}|\.\.\.|<[^>]*>|\$\{|\{\{|example|ejemplo|placeholder|changeme|"
    r"redacted|redactado|dummy|^(?:your|tu|my|mi)[_-])"
)
# Valores que son referencias a código o variables, no literales.
_REFERENCIA = re.compile(r"[$({\[]|process\.env|os\.environ|getenv|secrets\.")
_IDENTIFICADOR = re.compile(r"^[a-z_][a-z0-9_]*(?:\.[a-z_][a-z0-9_]*)*$")
_MAYUSCULAS = re.compile(r"^[A-Z_]+$")  # "KEY=VALUE", "TOKEN=MI_TOKEN": plantilla, no secreto


def _es_plantilla(valor: str, baja_entropia: bool = True) -> bool:
    if _PLANTILLA.search(valor):
        return True
    if not baja_entropia:
        return False
    nucleo = re.sub(r"^[A-Za-z]+[_-](?:(?:live|test|api|pat)[_-])?", "", valor)
    return len(set(nucleo)) <= 3


def _literal(valor: str, baja_entropia: bool = True) -> bool:
    """Para etiquetas genéricas (KEY=, token:): descarta plantillas y referencias."""
    return not (_es_plantilla(valor, baja_entropia) or _REFERENCIA.search(valor)
                or _IDENTIFICADOR.match(valor) or _MAYUSCULAS.match(valor))


def _con_digito(valor: str) -> bool:
    # Las claves cortas (p. ej. 4 dígitos) pueden repetir cifras: no se descartan por entropía.
    return _literal(valor, baja_entropia=False) and any(c.isdigit() for c in valor)


def _mezclado(valor: str) -> bool:
    clases = sum(bool(re.search(p, valor)) for p in (r"[a-z]", r"[A-Z]", r"[0-9]"))
    return _literal(valor) and clases >= 2


def _drive_id(valor: str) -> bool:
    return _mezclado(valor) and any(c.isdigit() for c in valor)


def _no_plantilla(valor: str) -> bool:
    return not _es_plantilla(valor)


# (categoría, nivel, descripción, expresión, grupo con el valor, validador del valor)
_P = []


def _patron(cat, nivel, desc, expr, grupo=1, valida=_no_plantilla):
    _P.append((cat, nivel, desc, re.compile(expr), grupo, valida))


_patron("github-token", BLOQUEA, "Token de GitHub (ghp_, gho_, ghu_, ghs_, ghr_)",
        r"\b(gh[pousr]_[A-Za-z0-9]{36,255})\b")
_patron("github-token", BLOQUEA, "Token fino de GitHub (github_pat_)",
        r"\b(github_pat_[A-Za-z0-9_]{22,255})\b")
_patron("stripe", BLOQUEA, "Llave de Stripe (sk_/rk_, live o test)",
        r"\b((?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,})")
_patron("stripe", BLOQUEA, "Secreto de webhook de Stripe (whsec_)",
        r"\b(whsec_[A-Za-z0-9+/=]{16,})")
_patron("telegram-bot", BLOQUEA, "Token de bot de Telegram",
        r"(?<![0-9])([0-9]{8,10}:AA[A-Za-z0-9_-]{33})(?![A-Za-z0-9_-])")
_patron("url-firmada", BLOQUEA, "URL con firma (sig=, típico de Power Automate/Azure)",
        r"[?&](?:sig|signature)=([A-Za-z0-9%_.~+/-]{16,})")
_patron("apify", BLOQUEA, "Token de Apify (apify_api_)",
        r"\b(apify_api_[A-Za-z0-9]{20,})")
_patron("google-drive", BLOQUEA, "Enlace a una carpeta o archivo de Google Drive/Docs",
        r"((?:drive|docs|drive\.usercontent)\.google\.com/[^\s\"'<>)\]]*?"
        r"(?:folders/|/d/|[?&]id=)[A-Za-z0-9_-]{15,})")
_patron("google-drive", BLOQUEA, "ID de carpeta/archivo de Drive en una variable",
        r"(?i)\b(?:g?drive|folder|carpeta)[_-]?(?:folder[_-]?|carpeta[_-]?)?id\b\s*[:=]\s*"
        r"[\"']?([A-Za-z0-9_-]{20,})", valida=_drive_id)
_patron("google-drive", BLOQUEA, "ID de Drive pasado a gdown",
        r"\bgdown\b[^\n]*?[\s\"']([A-Za-z0-9_-]{25,})", valida=_drive_id)
_patron("clave", BLOQUEA, "Clave/contraseña escrita junto a su valor",
        r"(?i)\b(?:clave|contrase[ñn]a|password|passwd|passcode|pwd|pin)\b[\s:=(`'\"]{1,4}"
        r"([^\s`'\")\],;]{4,})", valida=_con_digito)
_patron("clave", BLOQUEA, "Clave/contraseña con su valor más adelante en la línea",
        r"(?i)\b(?:clave|contrase[ñn]a|password)\b[^\n:=]{0,40}[:=]\s*[`'\"]?"
        r"([^\s`'\",;]{4,})", valida=_con_digito)
_patron("asignacion-secreta", BLOQUEA, "Asignación tipo KEY=valor / TOKEN=valor",
        r"\b[A-Z0-9_]*(?:KEY|TOKEN|SECRET|PASSWORD|PASSWD|PASS|PWD|CLAVE|CREDENTIALS?)"
        r"(?:_[A-Z0-9]+)*\b\s*[:=]\s*[`'\"]?([^\s`'\"#;,]{4,})", valida=_literal)
_patron("etiqueta-secreta", BLOQUEA, "token/secret/api_key con un valor entre comillas",
        r"(?i)\b(?:api[_-]?key|apikey|access[_-]?key|secret[_-]?key|client[_-]?secret|"
        r"auth[_-]?token|access[_-]?token|refresh[_-]?token|private[_-]?key|token|secret)\b"
        r"[\"']?\s*[:=]\s*[\"']([^\"'\s]{16,})[\"']", valida=_mezclado)
_patron("bearer", BLOQUEA, "Cabecera Authorization: Bearer con un token",
        r"(?i)\bbearer\s+([A-Za-z0-9._~+/-]{20,}=*)", valida=_mezclado)
_patron("llave-privada", BLOQUEA, "Bloque de llave privada",
        "(-----BEGIN" + r" (?:[A-Z0-9]+ )*PRIVATE KEY(?: BLOCK)?-----)", valida=lambda v: True)
_patron("aws", BLOQUEA, "Llave de acceso de AWS",
        r"\b((?:AKIA|ASIA)[A-Z0-9]{16})\b")
_patron("openai-anthropic", BLOQUEA, "Llave de OpenAI/Anthropic (sk-...)",
        r"\b(sk-(?:proj-|ant-(?:api\d+-|admin\d+-)?|svcacct-)?[A-Za-z0-9_-]{20,})", valida=_mezclado)
_patron("firecrawl", BLOQUEA, "Llave de Firecrawl (fc-)",
        r"\b(fc-[a-f0-9]{32})\b")
_patron("google", BLOQUEA, "Llave de API de Google (AIza)",
        r"\b(AIza[0-9A-Za-z_-]{35})")
_patron("google", BLOQUEA, "Token OAuth de Google (ya29. / 1//0)",
        r"(\bya29\.[0-9A-Za-z_-]{20,}|(?<![\w/])1//0[0-9A-Za-z_-]{20,})")
_patron("slack", BLOQUEA, "Token de Slack (xox?-)",
        r"\b(xox[abposr]-[A-Za-z0-9-]{10,})")
_patron("shopify", BLOQUEA, "Token de Shopify",
        r"\b(shp(?:at|ca|pa|ss)_[a-fA-F0-9]{32})\b")
_patron("supabase", BLOQUEA, "Llave de Supabase",
        r"(\bsbp_[a-f0-9]{40}\b|\bsb_secret_[A-Za-z0-9_-]{20,})")
_patron("jwt", BLOQUEA, "JWT (token firmado)",
        r"\b(eyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,})")
_patron("meta", BLOQUEA, "Token de acceso de Meta (EAA...)",
        r"\b(EAA[A-Za-z0-9]{100,})")
_patron("npm-hf-sendgrid", BLOQUEA, "Token de npm, Hugging Face o SendGrid",
        r"(\bnpm_[A-Za-z0-9]{36}\b|\bhf_[A-Za-z0-9]{34,}\b|\bSG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}\b)")
# Las raíces se escriben sin la barra inicial para que el propio barrido no se detecte a sí mismo.
_RAICES_SSH = ["~", r"\$HOME", "/" + r"home/[^/\s]+", "/" + "root", "/" + "config"]
_patron("ruta-ssh", BLOQUEA, "Ruta a un archivo dentro de .ssh",
        r"((?:" + "|".join(_RAICES_SSH) + r")/\.ssh/[^\s`'\")]+)", valida=lambda v: True)
_patron("invisible", BLOQUEA, "Carácter invisible (zero-width/bidi): puede esconder instrucciones",
        "([\u200b-\u200d\u2060\ufeff\u202a-\u202e\u2066-\u2069])", valida=lambda v: True)
_RAICES_INTERNAS = [r"config/(?:workspace|respaldos)\b", r"config/\.[A-Za-z0-9_.-]+", r"home/[a-z][a-z0-9_-]*",
                    r"root(?=/|\b)", r"Users/[^/\s]+", r"tmp/claude-[0-9]+"]
_patron("ruta-interna", REVISAR, "Ruta absoluta de un servidor (revela estructura interna)",
        r"(?<![\w.])(/(?:" + "|".join(_RAICES_INTERNAS) + r")(?:/[^\s`'\")\]]*)?)",
        valida=lambda v: True)
_patron("correo", REVISAR, "Dirección de correo (¿personal o de un cliente?)",
        r"(?<![\w.+-])([A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})\b",
        valida=lambda v: not re.search(
            r"(?i)@(?:example\.(?:com|org|net)|[\w-]+\.example|test|localhost|invalid)\b"
            r"|^(?:no-?reply|noreply)@|users\.noreply\.github\.com$", v))

_IPV4 = re.compile(r"(?<![\w.])((?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(?:\.(?:25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)){3})(?![\w.]*\d)")
_IP_PUBLICAS_CONOCIDAS = {"1.1.1.1", "1.0.0.1", "8.8.8.8", "8.8.4.4", "9.9.9.9", "149.112.112.112"}
_IP_DOCUMENTACION = [ipaddress.ip_network(n) for n in ("192.0.2.0/24", "198.51.100.0/24", "203.0.113.0/24")]

# Archivos que por su NOMBRE no deben publicarse nunca.
_NOMBRES_PROHIBIDOS = re.compile(
    r"(?i)^(?:\.env(?:\.(?!example$|sample$|template$|dist$|ejemplo$)[\w.-]+)?|id_(?:rsa|dsa|ecdsa|ed25519)|"
    r".*\.(?:pem|p12|pfx|key|keystore|jks)|credentials\.json|client_secret.*\.json|"
    r"service[-_]?account.*\.json|\.netrc|\.git-credentials|\.npmrc|\.pypirc)$"
)
_OMITIR_DIRS = {".git"}
_TAM_AVISO = 10 * 1024 * 1024


class Barrido:
    def __init__(self, privados: list[str]):
        self.hallazgos: list[dict] = []
        self.privados = [t for t in privados if len(t) >= 3]

    def _agrega(self, nivel, cat, desc, archivo, linea=0, col=0, longitud=0, commit=None):
        h = {"nivel": nivel, "categoria": cat, "descripcion": desc, "archivo": archivo,
             "linea": linea, "columna": col, "longitud": longitud}
        if commit:
            h["commit"] = commit
        self.hallazgos.append(h)

    def texto(self, contenido: str, archivo: str, primera_linea: int = 1, commit=None,
              numeros: list[int] | None = None):
        lineas = contenido.split("\n")
        for i, linea in enumerate(lineas):
            n = numeros[i] if numeros else primera_linea + i
            self._linea(linea, archivo, n, commit, inicio_archivo=(n == 1 and not numeros))

    def _linea(self, linea, archivo, n, commit, inicio_archivo=False):
        for cat, nivel, desc, expr, grupo, valida in _P:
            for m in expr.finditer(linea):
                valor = m.group(grupo)
                if cat == "invisible" and valor == "\ufeff" and inicio_archivo and m.start() == 0:
                    continue  # BOM al principio del archivo: no es un truco
                if valida(valor):
                    self._agrega(nivel, cat, desc, archivo, n, m.start(grupo) + 1, len(valor), commit)
        for m in _IPV4.finditer(linea):
            ip = m.group(1)
            try:
                d = ipaddress.ip_address(ip)
            except ValueError:
                continue
            if (d.is_loopback or d.is_unspecified or d.is_reserved or d.is_multicast or d.is_link_local
                    or ip in _IP_PUBLICAS_CONOCIDAS or any(d in r for r in _IP_DOCUMENTACION)):
                continue
            if d.is_private:
                self._agrega(REVISAR, "ip-privada", "IP de red privada (revela la red interna)",
                             archivo, n, m.start(1) + 1, len(ip), commit)
            else:
                self._agrega(BLOQUEA, "ip", "IP pública (posible servidor)", archivo, n,
                             m.start(1) + 1, len(ip), commit)
        if self.privados:
            baja = linea.lower()
            for t in self.privados:
                p = baja.find(t)
                if p >= 0:
                    self._agrega(BLOQUEA, "lista-privada", "Término de la lista privada (cliente/dato personal)",
                                 archivo, n, p + 1, len(t), commit)

    def nombre(self, ruta_rel: str, commit=None):
        base = ruta_rel.rsplit("/", 1)[-1]
        if _NOMBRES_PROHIBIDOS.match(base):
            self._agrega(BLOQUEA, "archivo-prohibido", "Archivo de credenciales (.env, llave, certificado...)",
                         ruta_rel, commit=commit)

    def archivo(self, ruta: str, rel: str):
        self.nombre(rel)
        if os.path.islink(ruta):
            self._agrega(REVISAR, "enlace-simbolico",
                         "Enlace simbólico: en otra máquina queda roto y no publica contenido", rel)
            return
        try:
            tam = os.path.getsize(ruta)
            with open(ruta, "rb") as f:
                datos = f.read()
        except OSError as e:
            self._agrega(REVISAR, "ilegible", f"No se pudo leer ({e.strerror})", rel)
            return
        if tam > _TAM_AVISO:
            self._agrega(REVISAR, "archivo-grande", "Archivo de más de 10 MB", rel, longitud=tam)
        if b"\x00" in datos[:8192]:
            return  # binario: solo cuenta el nombre
        self.texto(datos.decode("utf-8", errors="replace"), rel)

    def ruta(self, raiz: str):
        if os.path.isfile(raiz) or os.path.islink(raiz):
            self.archivo(raiz, os.path.basename(raiz))
            return
        for actual, dirs, archivos in os.walk(raiz, followlinks=False):
            for d in sorted(dirs):
                completo = os.path.join(actual, d)
                rel = os.path.relpath(completo, raiz)
                if d in _OMITIR_DIRS:
                    continue
                if os.path.islink(completo):
                    self._agrega(REVISAR, "enlace-simbolico",
                                 "Enlace simbólico: en otra máquina queda roto y no publica contenido", rel)
            dirs[:] = sorted(d for d in dirs if d not in _OMITIR_DIRS
                             and not os.path.islink(os.path.join(actual, d)))
            for a in sorted(archivos):
                completo = os.path.join(actual, a)
                self.archivo(completo, os.path.relpath(completo, raiz))

    def git(self, repo: str, rango: str | None):
        if not rango:
            r = subprocess.run(["git", "-C", repo, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}"],
                               capture_output=True, text=True)
            rango = "@{u}..HEAD" if r.returncode == 0 else "HEAD"
        args = ["git", "-C", repo, "log", "-p", "--no-color", "--no-ext-diff", "--no-renames",
                "--format=@@commit %H%n%B", rango]
        r = subprocess.run(args, capture_output=True, text=True, errors="replace")
        if r.returncode != 0:
            raise SystemExit(f"error: git log falló: {r.stderr.strip()}")
        commit = None
        archivo = None
        n_nuevo = 0
        en_mensaje = False
        for linea in r.stdout.split("\n"):
            if linea.startswith("@@commit "):
                commit = linea.split()[1][:12]
                archivo, en_mensaje = None, True
                continue
            if linea.startswith("diff --git "):
                en_mensaje = False
                continue
            if en_mensaje:
                self._linea(linea, "(mensaje del commit)", 0, commit)
                continue
            if linea.startswith("+++ "):
                destino = linea[4:]
                archivo = destino[2:] if destino.startswith("b/") else None
                if archivo:
                    self.nombre(archivo, commit)
                continue
            m = re.match(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@", linea)
            if m:
                n_nuevo = int(m.group(1))
                continue
            if archivo is None:
                continue
            if linea.startswith("+"):
                self._linea(linea[1:], archivo, n_nuevo, commit)
                n_nuevo += 1
            elif linea.startswith(" "):
                n_nuevo += 1


def _lista_privada(ruta: str | None) -> list[str]:
    ruta = ruta or os.environ.get("ARCHIVAR_LISTA_PRIVADA") or os.path.expanduser(
        "~/.config/archivar-skill/privado.txt")
    if not os.path.isfile(ruta):
        return []
    terminos = []
    with open(ruta, encoding="utf-8", errors="replace") as f:
        for linea in f:
            t = linea.strip().lower()
            if t and not t.startswith("#"):
                terminos.append(t)
    return terminos


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Barrido de secretos antes de publicar en la biblioteca pública.")
    ap.add_argument("rutas", nargs="*", help="archivos o carpetas a revisar")
    ap.add_argument("--git", metavar="REPO", help="revisar las líneas añadidas en los commits de REPO")
    ap.add_argument("--rango", help="rango de commits (por defecto: los que aún no están en el remoto)")
    ap.add_argument("--json", action="store_true", help="salida JSON")
    ap.add_argument("--estricto", action="store_true", help="los avisos 'revisar' también bloquean")
    ap.add_argument("--lista-privada", metavar="ARCHIVO", help="términos privados (uno por línea)")
    a = ap.parse_args(argv)
    if not a.rutas and not a.git:
        ap.print_usage(sys.stderr)
        return 2
    b = Barrido(_lista_privada(a.lista_privada))
    for r in a.rutas:
        if not os.path.lexists(r):
            print(f"error: no existe: {r}", file=sys.stderr)
            return 2
        b.ruta(r)
    if a.git:
        b.git(a.git, a.rango)
    bloquean = [h for h in b.hallazgos if h["nivel"] == BLOQUEA or a.estricto]
    revisar = [h for h in b.hallazgos if h not in bloquean]
    if a.json:
        print(json.dumps({"bloquean": len(bloquean), "revisar": len(revisar), "hallazgos": b.hallazgos},
                         ensure_ascii=False, indent=1))
    else:
        print(f"Barrido de secretos: {len(bloquean)} hallazgo(s) que BLOQUEAN, {len(revisar)} para revisar")
        for h in bloquean + revisar:
            donde = h["archivo"] + (f":{h['linea']}:{h['columna']}" if h["linea"] else "")
            if h.get("commit"):
                donde = f"{h['commit']} {donde}"
            extra = f" (valor de {h['longitud']} caracteres, oculto)" if h["longitud"] else ""
            nivel = "BLOQUEA" if h in bloquean else "REVISAR"
            print(f"  {nivel:7} {h['categoria']:18} {donde}{extra} — {h['descripcion']}")
        if bloquean:
            print("Resultado: NO se puede publicar. Quita el dato (o archiva otra versión) y repite.")
        elif revisar:
            print("Resultado: sin secretos; hay avisos que Ivan debe revisar antes de publicar.")
        else:
            print("Resultado: limpio.")
    return 1 if bloquean else 0


if __name__ == "__main__":
    sys.exit(main())
