# Barrido de secretos — qué busca y por qué

La biblioteca `guaderrama/skills` es **pública**: lo que entra en su historial de git se queda ahí para siempre
(borrarlo después no lo saca del historial, y GitHub y los buscadores ya lo pudieron copiar). Por eso el barrido es
un **script** (`scripts/barrido_secretos.py`) y no una lista que el agente interpreta: siempre revisa lo mismo y no
se le olvida ningún formato.

## Cómo se usa

```bash
python3 -I scripts/barrido_secretos.py <carpeta-o-archivo> [...]        # antes de copiar a la biblioteca
python3 -I scripts/barrido_secretos.py --git <biblioteca> --rango origin/main..HEAD   # antes del push
```

- **Código 0**: limpio (puede haber avisos "revisar"; enséñaselos a Ivan).
- **Código 1**: hay algo que **bloquea**. No se archiva ni se sube. Se quita el dato y se repite.
- **Código 2**: error de uso (ruta que no existe, etc.).
- `--estricto`: los avisos "revisar" también bloquean. `--json`: salida para otros scripts.

El script **nunca imprime el valor encontrado**: solo la categoría, `archivo:línea:columna` y cuántos caracteres
mide. Para verlo, se abre el archivo en esa línea.

## Qué BLOQUEA

| Categoría | Ejemplos de formato (sin valores reales) |
|---|---|
| `github-token` | `ghp_`, `gho_`, `ghu_`, `ghs_`, `ghr_` + 36 caracteres; `github_pat_…` |
| `stripe` | `sk_live_`, `rk_live_`, `sk_test_`, `rk_test_`, `whsec_` |
| `telegram-bot` | número de 8-10 cifras + `:AA` + 33 caracteres |
| `url-firmada` | URLs con `sig=` o `signature=` (webhooks de Power Automate / Azure) |
| `apify` | `apify_api_…` |
| `google-drive` | enlaces de Drive/Docs con `folders/`, `/d/` o `id=`; IDs en variables (`DRIVE_FOLDER_ID=…`) o pasados a `gdown` |
| `clave` | "clave", "contraseña", "password", "pin"… seguida de un valor con cifras (la clave del catálogo visual es de este tipo) |
| `asignacion-secreta` | `ALGO_KEY=valor`, `TOKEN=…`, `var KEY='…'` con un valor literal (no `$VAR` ni `os.environ`) |
| `etiqueta-secreta` | `"token": "…"`, `api_key: '…'`, `client_secret = "…"` con 16+ caracteres |
| `bearer` | `Authorization: Bearer <token real>` |
| `llave-privada` | bloques `BEGIN … PRIVATE KEY` |
| `aws`, `openai-anthropic`, `firecrawl`, `google`, `slack`, `shopify`, `supabase`, `jwt`, `meta`, `npm-hf-sendgrid` | prefijos conocidos de esos servicios |
| `ip` | IPs públicas (se ignoran 127.x, 0.0.0.0, máscaras, rangos de documentación y DNS públicos como 1.1.1.1) |
| `ruta-ssh` | rutas a archivos dentro de `.ssh` (nombres de llaves) |
| `invisible` | caracteres de ancho cero o de dirección (pueden esconder instrucciones) |
| `archivo-prohibido` | por nombre: `.env` (salvo `.env.example`), `id_rsa`, `*.pem`, `*.key`, `credentials.json`, `.netrc`… |
| `lista-privada` | términos de tu lista privada (ver abajo) |

Se ignoran las plantillas evidentes (`xxxx`, `<token>`, `${VAR}`, `TU_TOKEN`, "example"/"ejemplo").

## Qué marca para REVISAR (no bloquea salvo `--estricto`)

- `ruta-interna`: rutas absolutas de un servidor (la carpeta de trabajo y las carpetas ocultas del code-server,
  carpetas personales bajo /home, la carpeta de root). No son secretos, pero dibujan cómo está montado el servidor.
- `correo`: direcciones de correo (salvo `noreply` y dominios de ejemplo). ¿Es personal o de un cliente?
- `ip-privada`: IPs de red interna.
- `enlace-simbolico`: en otra máquina queda roto (así quedaron los 9 skills del kit en la biblioteca).
- `archivo-grande`: más de 10 MB.

## Lista privada (clientes y datos personales)

Los nombres de clientes no se pueden escribir en el script (el script es público). Se ponen en un archivo **fuera
del repo**, uno por línea (se ignoran las líneas que empiezan con `#`):

- `$ARCHIVAR_LISTA_PRIVADA`, o
- `~/.config/archivar-skill/privado.txt` (si existe, se usa solo).

Si un término aparece (sin distinguir mayúsculas), **bloquea**. Pídele a Ivan la lista; nunca la subas a un repo.

## Si aparece un formato nuevo

Añade el patrón en `_patron(...)` del script y un caso en `tests/test_barrido_secretos.py` de la biblioteca
(los casos se arman por trozos al correr la prueba, para que el repo no contenga nada con forma de llave). La prueba
`test_el_propio_repo_esta_limpio` comprueba además que el patrón nuevo no da falsos positivos en todo el repo.
