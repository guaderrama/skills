#!/usr/bin/env python3
"""Regenera README.md con el índice de skills de la biblioteca.

- Portable: trabaja sobre el repo donde vive este script (o --raiz) y no depende de rutas de
  ningún servidor.
- No borra entradas: si un skill existe pero su SKILL.md no se puede leer en esta máquina (por
  ejemplo, un enlace que solo resuelve en otro servidor), conserva su fila del README actual.
- Idempotente: si el índice no cambió, el README queda igual byte a byte (la fecha solo cambia
  cuando cambia el índice).
- Lee bien las descripciones YAML de una línea, entre comillas o en bloque (`>`, `|`).

Uso: python3 -I tools/gen-readme.py [--raiz DIR] [--comprobar]
  --comprobar  no escribe nada; sale con 1 si el README no está al día.
"""
import argparse
import datetime
import os
import re
import sys

CATS = {
 'web-studio': ['art-direction-pro','awwwards-effects','clone-reference','motion-premium','qa-premium','scroll-cinematic-pro','media-pipeline','competitive-intel'],
 'seo-geo': [], 'ingenieria': ['diagnose','improve-codebase-architecture','grill-me','caveman','design','zoom-out','frontend-design','archivar-skill'],
 '3d-y-media': ['blender-web-pipeline','threejs-webgl','lightweight-3d-effects','lottie-animations'],
 'investigacion': ['storm-research'], 'operaciones': ['auditoria-vps'],
}
# Viven en el kit privado ivan-web-studio (se instalan con su install.sh), no en esta biblioteca.
KIT = ['art-direction-pro', 'awwwards-effects', 'clone-reference', 'competitive-intel', 'media-pipeline',
       'motion-premium', 'qa-premium', 'scroll-cinematic-pro', 'seo-geo-foundation']
LARGO_MAX = 150
NO_DISPONIBLE = '(SKILL.md no disponible en esta máquina)'
FILA = re.compile(r'^\| \[([^\]]+)\]\(skills/[^)]*\) \| (.*) \|$', re.MULTILINE)


def cat_of(n):
    if n.startswith('seo'): return 'seo-geo'
    for c, names in CATS.items():
        if n in names: return c
    return 'otros'


def _cierre(texto, comilla):
    """Posición de la comilla que cierra (respeta \\" en dobles y '' en simples), o None."""
    i = 0
    while i < len(texto):
        c = texto[i]
        if comilla == '"' and c == '\\':
            i += 2
            continue
        if c == comilla:
            if comilla == "'" and texto[i + 1:i + 2] == "'":
                i += 2
                continue
            return i
        i += 1
    return None


def valor_yaml(lineas, clave):
    """Valor de una clave de primer nivel en YAML sencillo: plano, entre comillas o en bloque."""
    for i, linea in enumerate(lineas):
        m = re.match(rf'^{re.escape(clave)}:(?:[ \t]+(.*))?$', linea)
        if not m:
            continue
        resto = (m.group(1) or '').rstrip()
        siguientes = []
        for x in lineas[i + 1:]:
            if x.strip() and x[:1] not in (' ', '\t'):
                break
            siguientes.append(x.strip())
        if resto[:1] in ('>', '|'):
            return ' '.join(siguientes)
        if resto[:1] in ('"', "'"):
            comilla, texto = resto[0], resto[1:]
            for extra in [None] + siguientes:
                if extra is not None:
                    texto += ' ' + extra
                fin = _cierre(texto, comilla)
                if fin is not None:
                    texto = texto[:fin]
                    break
            if comilla == '"':
                return re.sub(r'\\(.)', r'\1', texto)
            return texto.replace("''", "'")
        return ' '.join([resto] + [s for s in siguientes if s])
    return None


def desc(p):
    try:
        with open(p, encoding='utf-8') as f:
            t = f.read()
    except OSError:
        return None
    lineas = t.split('\n')
    if not lineas or lineas[0].strip() != '---':
        return '(sin description)'
    try:
        fin = next(i for i in range(1, len(lineas)) if lineas[i].strip() == '---')
    except StopIteration:
        return '(sin description)'
    d = valor_yaml(lineas[1:fin], 'description')
    if not d:
        return '(sin description)'
    d = re.sub(r'\s+', ' ', d).strip()
    d = (d[:LARGO_MAX] + '…') if len(d) > LARGO_MAX else d
    return d.replace('|', '\\|')


def terceros(raiz, nombres):
    """Skills con licencia propia en su carpeta (LICENSE*, LICENCE*, COPYING*): son de terceros."""
    out = []
    for n in nombres:
        try:
            archivos = os.listdir(os.path.join(raiz, 'skills', n))
        except OSError:
            continue
        if any(a.upper().startswith(('LICENSE', 'LICENCE', 'COPYING')) for a in archivos):
            out.append(n)
    return sorted(out)


def render(skills, fecha, de_terceros=()):
    out = ['# Biblioteca de skills de Ivan\n',
     f'> Repo **público**. {sum(len(v) for v in skills.values())} skills · actualizado {fecha}.',
     '> Instalar en una máquina: `bash install.sh all` (o `bash install.sh <skill>`); para Codex o ambos: '
     '`--target codex|both`. Destinos: `$CLAUDE_SKILLS_DIR` (por defecto `~/.claude/skills`) y `$CODEX_HOME/skills`. '
     'No pisa lo ya instalado si es distinto (para reemplazarlo: `--forzar`, guarda copia; para ver qué haría: '
     '`--simular`).',
     '> Archivar uno nuevo: dile a Claude "guarda este skill en mi biblioteca" (skill archivar-skill).',
     '> Comprobar la biblioteca (sin red ni credenciales): `bash tests/correr.sh`.',
     f'> Los {len(KIT)} skills del kit de sitios web (' + ', '.join(KIT) + ') no están aquí: viven en '
     'el kit privado `guaderrama/ivan-web-studio` y se instalan con su `install.sh`.\n',
     '⚠️ **Reglas**: el repo es público — cero secretos, IPs, rutas internas o datos de clientes · el código del pack '
     'Animmaster nunca entra · los skills de terceros conservan su licencia y su atribución.\n']
    for c in sorted(skills):
        out.append(f'## {c} ({len(skills[c])})\n')
        out.append('| Skill | Qué hace |')
        out.append('|---|---|')
        for n, d in skills[c]: out.append(f'| [{n}](skills/{n}/SKILL.md) | {d} |')
        out.append('')
    if de_terceros:
        out.append('## Atribución y licencias\n')
        out.append('Los skills de terceros se publican con su licencia original dentro de su carpeta (`LICENSE.txt`) y '
                   'sin cambios en su contenido. Origen exacto de cada uno (repositorio, commit verificado y titular): '
                   '**[TERCEROS.md](TERCEROS.md)**.\n')
        out.append(f'Skills de terceros ({len(de_terceros)}): ' + ', '.join(de_terceros) + '.')
        out.append('')
    return '\n'.join(out) + '\n'


def main(argv=None):
    ap = argparse.ArgumentParser(description='Regenera el README-índice de la biblioteca.')
    ap.add_argument('--raiz', default=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                    help='carpeta de la biblioteca (por defecto, la del repo de este script)')
    ap.add_argument('--comprobar', action='store_true', help='no escribe; sale con 1 si el README no está al día')
    a = ap.parse_args(argv)
    raiz = a.raiz
    readme = os.path.join(raiz, 'README.md')
    try:
        with open(readme, encoding='utf-8') as f:
            viejo = f.read()
    except OSError:
        viejo = ''
    anteriores = dict(FILA.findall(viejo))
    skills = {}
    for d in sorted(os.listdir(os.path.join(raiz, 'skills'))):
        carpeta = os.path.join(raiz, 'skills', d)
        if not (os.path.isdir(carpeta) or os.path.islink(carpeta)):
            continue
        texto = desc(os.path.join(carpeta, 'SKILL.md'))
        if texto is None:
            if not (os.path.islink(carpeta) and not os.path.exists(carpeta)):
                continue  # carpeta real sin SKILL.md: no es un skill
            # Enlace que no resuelve en esta máquina (p. ej. a otro servidor): no se borra su fila.
            texto = anteriores.get(d, NO_DISPONIBLE)
        skills.setdefault(cat_of(d), []).append((d, texto))
    total = sum(len(v) for v in skills.values())
    ajenos = terceros(raiz, [n for v in skills.values() for n, _ in v])
    m = re.search(r'actualizado (\d{4}-\d{2}-\d{2})\.', viejo)
    nuevo = render(skills, m.group(1), ajenos) if m else None
    if nuevo != viejo:
        nuevo = render(skills, datetime.date.today().isoformat(), ajenos)
    if a.comprobar:
        print('README al día' if nuevo == viejo else 'README desactualizado: corre tools/gen-readme.py')
        return 0 if nuevo == viejo else 1
    if nuevo == viejo:
        print(f'README sin cambios: {total} skills')
        return 0
    with open(readme, 'w', encoding='utf-8') as f:
        f.write(nuevo)
    print(f'README regenerado: {total} skills')
    return 0


if __name__ == '__main__':
    sys.exit(main())
