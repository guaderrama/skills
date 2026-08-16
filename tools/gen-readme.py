#!/usr/bin/env python3
"""Regenera README.md con el índice de skills de la biblioteca."""
import os, re, datetime
L = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CATS = {
 'web-studio': [
   'art-direction-pro','awwwards-effects','clone-reference','motion-premium',
   'qa-premium','scroll-cinematic-pro','media-pipeline','competitive-intel',
   'design-polished-web-experiences','direct-purposeful-web-motion',
   'verify-responsive-web-quality',
 ],
 'seo-geo': [], 'ingenieria': ['diagnose','improve-codebase-architecture','grill-me','caveman','zoom-out','frontend-design','archivar-skill'],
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

def existing_descs():
    """Preserva el catálogo de symlinks absolutos que no resuelven en esta máquina."""
    try:
        text = open(f'{L}/README.md', encoding='utf-8').read()
        rows = re.findall(
            r'^\| \[([^\]]+)\]\([^)]+\) \| (.*?) \|$',
            text,
            re.MULTILINE,
        )
        return dict(rows)
    except OSError:
        return {}

previous = existing_descs()
skills = {}
for d in sorted(os.listdir(f'{L}/skills')):
    skill_path = f'{L}/skills/{d}'
    p = f'{skill_path}/SKILL.md'
    if os.path.isfile(p):
        skills.setdefault(cat_of(d), []).append((d, desc(p)))
    elif os.path.islink(skill_path) and d in previous:
        skills.setdefault(cat_of(d), []).append((d, previous[d]))
out = [f'# Biblioteca de skills de Ivan\n',
 f'> Repo **público**. {sum(len(v) for v in skills.values())} skills · actualizado {datetime.date.today().isoformat()}.',
 '> Instalar en Claude y Codex: `bash install.sh both all`. Para uno solo: `claude` o `codex` en lugar de `both`.',
 '> Archivar uno nuevo: dile a Claude "guarda este skill en mi biblioteca" (skill archivar-skill).',
 '> Procedencia de la suite web: [fuentes y commits verificados](provenance/web-experience-suite.sources.lock.yaml).\n',
 '⚠️ **Reglas**: cero secretos/IPs (aunque sea privado) · el código del pack Animmaster nunca entra · skills de terceros conservan su atribución/licencia.\n']
for c in sorted(skills):
    out.append(f'## {c} ({len(skills[c])})\n')
    out.append('| Skill | Qué hace |')
    out.append('|---|---|')
    for n, d in skills[c]: out.append(f'| [{n}](skills/{n}/SKILL.md) | {d} |')
    out.append('')
open(f'{L}/README.md', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
print(f'README regenerado: {sum(len(v) for v in skills.values())} skills')
