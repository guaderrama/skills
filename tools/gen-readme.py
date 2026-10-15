#!/usr/bin/env python3
"""Regenera README.md con el índice de skills de la biblioteca."""
import os, re, datetime
L = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATS = {
 'web-studio': ['art-direction-pro','awwwards-effects','clone-reference','motion-premium','qa-premium','scroll-cinematic-pro','media-pipeline','competitive-intel'],
 'seo-geo': [], 'ingenieria': ['diagnose','improve-codebase-architecture','grill-me','caveman','design','zoom-out','frontend-design','archivar-skill'],
 '3d-y-media': ['blender-web-pipeline','threejs-webgl','lightweight-3d-effects','lottie-animations'],
 'investigacion': ['storm-research'], 'operaciones': ['auditoria-vps'],
}
def cat_of(n):
    if n.startswith('seo'): return 'seo-geo'
    for c, names in CATS.items():
        if n in names: return c
    return 'otros'
def desc(p):
    try:
        t = open(p, encoding='utf-8').read()
        m = re.match(r'^---\n.*?description:\s*["\']?(.+?)(?:["\']?\n[a-z\-]+:|["\']?\n---)', t, re.DOTALL)
        d = re.sub(r'\s+', ' ', m.group(1)).strip() if m else '(sin description)'
        return (d[:150] + '…') if len(d) > 150 else d
    except Exception as e: return f'(error: {e})'
skills = {}
for d in sorted(os.listdir(f'{L}/skills')):
    p = f'{L}/skills/{d}/SKILL.md'
    if os.path.isfile(p): skills.setdefault(cat_of(d), []).append((d, desc(p)))
out = [f'# Biblioteca de skills de Ivan\n',
 f'> Repo **público**. {sum(len(v) for v in skills.values())} skills · actualizado {datetime.date.today().isoformat()}.',
 '> Instalar en una máquina: `bash install.sh all` (o `bash install.sh <skill>`).',
 '> Archivar uno nuevo: dile a Claude "guarda este skill en mi biblioteca" (skill archivar-skill).\n',
 '⚠️ **Reglas**: cero secretos/IPs (aunque sea privado) · el código del pack Animmaster nunca entra · skills de terceros conservan su atribución/licencia.\n']
for c in sorted(skills):
    out.append(f'## {c} ({len(skills[c])})\n')
    out.append('| Skill | Qué hace |')
    out.append('|---|---|')
    for n, d in skills[c]: out.append(f'| [{n}](skills/{n}/SKILL.md) | {d} |')
    out.append('')
open(f'{L}/README.md', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print(f'README regenerado: {sum(len(v) for v in skills.values())} skills')
