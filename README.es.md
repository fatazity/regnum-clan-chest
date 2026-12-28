[English](README.md) | [繁體中文](README.zh-TW.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | **Español**

> Esta es una traducción; la versión principal es el [README en inglés](README.md).

# Captura de cofre de clan + web de filtros

Una herramienta de captura para los cofres de clan de **Champions of Regnum** y una web de filtros en inglés que puede publicarse en **GitHub Pages**.

- Sin OCR y sin pasar el cursor objeto por objeto.
- Sin cambios en `scripts.ngz`; usa un hook de ejecución del cliente.
- Un clan por página, HTML totalmente autocontenido (datos, CSS y JS integrados). No requiere backend.
- Datos actuales: **Fallen Angels**, 246 objetos (capturados el 2026-12-28 09:21 UTC).

![Página del cofre de clan Fallen Angels](tests/fallen-angels-screenshot.png)

---

## Estado

- ✅ Captura en vivo correcta. `data/clan_chest_capture.json` contiene los 246 objetos completos de Fallen Angels.
- ✅ `data/clan_chest_hook_native.log` muestra `game_core entity is available`, `selected client Lua state ...` y `Lua hook installed successfully`.
- ✅ `data/clan_chest_hook_lua.log` muestra el hook instalado y 246 objetos capturados al abrir el cofre.
- ✅ La web de filtros en inglés está terminada; `web/` es la versión de desarrollo y `docs/` la versión estática en un solo HTML publicable.
- ✅ Salida de GitHub Pages generada: `docs/index.html`, `docs/fallen-angels.html`, `docs/.nojekyll`.
- ✅ Chrome headless verificó el HTML único abierto mediante `file://`: los filtros, la búsqueda, el orden y la carga diferida de datos brutos funcionan.
- ✅ GitHub Pages: https://fatazity.github.io/regnum-clan-chest/ (repo: `fatazity/regnum-clan-chest`).

---

## Ver el resultado

### HTML único (sin backend)

Abrir:

```text
docs/fallen-angels.html
```

O después del despliegue:

```text
https://fatazity.github.io/regnum-clan-chest/fallen-angels.html
```

`docs/index.html` es el índice de clanes y más adelante podrá enlazar a otras páginas de clan.

### Versión de desarrollo (servidor local)

```sh
cd /path/to/regnum-clan-chest
./serve_web.sh
# open http://127.0.0.1:8765/web/
```

La versión de desarrollo conserva las herramientas Load JSON / Reload capture / Sample data / Auto reload; en el HTML único publicado quedan ocultas.

---

## Capturar de nuevo (requiere el juego)

```sh
cd /path/to/regnum-clan-chest
./run_with_capture.sh
```

Inicia sesión en el juego y **abre el cofre de clan**; esto sobrescribe:

```text
data/clan_chest_capture.json
```

Probar con una instalación secundaria:

```sh
GAME_DIR=/path/to/regnum2 ./run_with_capture.sh
```

Proceso:

1. `run_with_capture.sh` añade `native/libclanchest.so` a `LD_PRELOAD` (manteniendo el `regnum-hideproc.so` existente).
2. La biblioteca engancha `glXSwapBuffers`; después del fotograma obtiene la entidad `game_core` y el `lua_State*` del cliente del juego.
3. Carga `scripts/clan_chest_hook.lua` mediante la API C de Lua exportada (`luaL_loadstring` / `lua_pcall`).
4. El hook de Lua envuelve `ClanChest.update(dds)`: deja que la actualización oficial rellene el global `ClanChestItems` y luego serializa todo el array a JSON.

Las entradas de `ClanChestItems` son las tablas completas producidas por `unpack_inventory_item()` (nombre, calidad, material, subcategoría, modificadores, clases/nivel/subclase requeridos, peso, durabilidad, valores y más), no solo los iconos que muestra la interfaz.

> `run_with_capture.sh` omite intencionadamente el flujo de copia de seguridad/promoción de tu `launch.sh` original para aislar la prueba de captura. Si quieres ese flujo, intégralo por separado.

### Notas de captura

- Esto es instrumentación en tiempo de ejecución inyectada en el proceso del cliente; no modifica archivos del juego, pero puede considerarse modificación del cliente por el anti-cheat o los términos de servicio. Valora el riesgo de tu cuenta y prueba primero con `regnum2`.
- La captura depende de los símbolos exportados del binario actual del cliente y de los offsets de `LuaEntity`; una actualización del juego puede requerir volver a comprobarlos.
- Tres objetos de la captura tienen como calidad la cadena de reserva del juego `[err][item_quality][-1]`; la generación estática la elimina.
- Algunos modificadores no están en las tablas de texto (`2_9`, `14_27`, categoría 30, etc.). La web los etiqueta como `Normal Protection` y `Armor Set`; los indicadores de objeto de categoría 30 no se muestran como atributos, pero permanecen en los datos brutos.
- En la captura actual, `meta.language` es una tabla vacía; la generación estática la elimina.

---

## Generar el sitio de GitHub Pages

### Generar todo

```sh
python3 tools/build_site.py
```

Salida:

```text
docs/
├── index.html              # índice de clanes
├── fallen-angels.html      # página única autocontenida (CSS + JS + datos completos)
└── .nojekyll
```

- `docs/fallen-angels.html` ocupa aproximadamente 1,0 MiB porque incluye los 246 registros de objetos.
- CSS, JavaScript y los datos de objetos van integrados; no se necesita fetch de JSON ni servidor.
- Funciona al abrirse mediante `file://` y al desplegarse en GitHub Pages.
- Los datos brutos de cada objeto se generan al abrir su `<details>`, para que el DOM inicial siga siendo pequeño.

### Añadir o actualizar otro clan

1. Haz una captura para generar `data/clan_chest_capture.json`.
2. Cópiala al archivo del clan:

   ```sh
   cp data/clan_chest_capture.json data/clans/fallen-angels.json
   ```

   Otros clanes pueden usar `data/clans/<slug>.json`.

3. Añade una entrada en `clans.json`:

   ```json
   {
     "slug": "fallen-angels",
     "name": "Fallen Angels",
     "source": "data/clans/fallen-angels.json"
   }
   ```

   - `slug` se convierte en el nombre de archivo, p. ej. `docs/fallen-angels.html`.
   - `name` es el nombre del clan que se muestra en la página.
   - `source` es relativo a `clans.json`.

4. Regenera:

   ```sh
   python3 tools/build_site.py
   ```

5. Confirma y sube `docs/`.

El script de generación comprueba que existe un array `items` y rechaza `meta.sample = true`, de modo que los datos simulados no puedan publicarse como clan.

### Configuración de GitHub Pages

1. Sube este repo a GitHub.
2. Repo → **Settings → Pages**.
3. Build and deployment → Source: **Deploy from a branch**.
4. Selecciona la rama `main` (o tu rama por defecto) y la carpeta **`/docs`**.
5. Tras guardar, la URL del sitio es:

   ```text
   https://fatazity.github.io/regnum-clan-chest/
   ```

   La raíz sirve `docs/index.html`; la página de Fallen Angels está en `docs/fallen-angels.html`.

> Si quieres que la raíz muestre Fallen Angels directamente, copia `docs/fallen-angels.html` sobre `docs/index.html`, o cambia el índice por tu página de entrada preferida. Por defecto es un índice de clanes para poder añadir más clanes después.

Nota pública: publicar en GitHub Pages público hace públicos los datos del cofre de clan. En esta captura de Fallen Angels, `mail_sender`, `mail_subject`, `mail_content`, `original_owner` y campos similares están vacíos; aun así, confirma que el clan acepta que estos datos sean públicos.

---

## Funciones del filtro (interfaz en inglés)

- Búsqueda: nombre, descripción, atributos, clase, material, ID de plantilla/instancia (varias palabras clave separadas por espacios; todas deben coincidir)
- Categoría, Calidad, Rareza, Material
- Nivel de objeto Min/Max
- Usabilidad: usable por clase, subclase, mi nivel (los objetos que solo indican una subclase se asignan a la clase padre, p. ej. Barbarian → Warrior)
- Atributo + valor mínimo del atributo
- Ordenar: nombre, nivel de objeto, nivel requerido, calidad, rareza, cantidad
- Cada tarjeta: insignias de rareza/calidad, requisitos, peso (kg), alcance, durabilidad, velocidad de ataque (Ultra fast … Ultra slow), apilable/equipable, modificadores
- Los datos brutos se pueden desplegar para ver el JSON completo
- Las páginas estáticas están en inglés y usan horas UTC; la calidad de fabricación y la rareza de tipo se muestran por separado

Recuentos de filtro verificados (Fallen Angels, 246 objetos):

| Filtro | Resultado |
|---|---:|
| Rareza = Legendary | 11 |
| Clase = Warrior, Mi nivel = 60 | 117 |
| Atributo = Critical chance, Min = 30 | 18 |
| Rareza = Magical, Categoría = Hammers | 6 |
| Búsqueda = staff | 37 |

---

## Código de la web de filtros

- `web/index.html`, `web/app.js`, `web/style.css`: fuente de desarrollo compartida; también la plantilla de la generación estática.
- `tools/build_site.py`: combina `web/` y el JSON de cada clan en un solo HTML y genera `docs/index.html`.
- `clans.json`: lista de clanes.
- `docs/`: salida de la generación para GitHub Pages.
- `data/clans/fallen-angels.json`: captura bruta de Fallen Angels (fuente de la generación estática).
- `data/clan_chest_capture.json`: última captura bruta.
- `data/sample_capture.json`: muestra simulada (10 objetos) para la interfaz de desarrollo.
- `data/item_catalog.json`: 5.758 entradas de texto de objetos extraídas de `data5.sdb`, útiles para comprobar nombres/descripciones/etiquetas de atributos.

---

## Extracto del último registro de captura en vivo

```text
[... pid=257633] clan_chest_hook.so loaded
[... pid=257633] resolved game symbols (EntityManager + Lua C API)
[... pid=257633] game_core entity is available
[... pid=257633] selected client Lua state 0x7769b40b9380
[... pid=257633] installation marker found; hook is active, no further retries
[... pid=257633] Lua hook installed successfully
```

```text
2026-12-28 17:15:21 installed runtime hook on ClanChest.update
2026-12-28 17:17:37 captured 246 item(s) -> .../data/clan_chest_capture.json
2026-12-28 17:21:19 captured 246 item(s) -> .../data/clan_chest_capture.json
```

---

## Verificación

- `luajit tests/test_hook.lua`: simula `ClanChest.update` / `ClanChestItems`; comprueba el JSON, la calidad/material/rareza, los nombres de modificadores y el marcador.
- `tests/fake_game`: símbolos sintéticos de `EntityManager` / API de Lua y campos de entidad falsos; comprueba la resolución de símbolos del preload, la selección de lua_State, la carga del hook y la detención por marcador.
- Juego en vivo: 246 objetos de Fallen Angels capturados; registros nativo y de Lua correctos.
- `node --check web/app.js` y `python3 -m py_compile tools/build_site.py`.
- Chrome headless abrió `docs/fallen-angels.html` mediante `file://`: título, Source, hora de captura UTC, 246 objetos, recuentos de filtro y datos brutos diferidos funcionan.
- Chrome headless abrió `web/` mediante HTTP y confirmó que el flujo de fetch de desarrollo sigue funcionando.

### Reconstrucción / comprobaciones manuales

```sh
# Reconstruir el HTML único
python3 tools/build_site.py

# O reconstruir primero el preload nativo
./build.sh

# Abrir la versión de desarrollo
./serve_web.sh
# http://127.0.0.1:8765/web/

# Comprobar la captura actual
python3 - <<'EOF'
import json
d=json.load(open('data/clan_chest_capture.json'))
print(len(d['items']), 'items', d['meta'])
EOF
```

---

## Estructura de archivos

```text
clan-chest/
├── README.md
├── README.zh-TW.md
├── README.fr.md
├── README.de.md
├── README.es.md
├── clans.json                       # lista de clanes (usada por la generación estática)
├── build.sh                         # compila native/libclanchest.so
├── run_with_capture.sh              # inicia el juego con el preload
├── serve_web.sh                     # sirve la interfaz de filtros de desarrollo
├── native/
│   ├── clan_chest_hook.cpp          # biblioteca de captura LD_PRELOAD
│   └── libclanchest.so
├── scripts/
│   ├── clan_chest_hook.lua          # hook en el estado de Lua del cliente
│   └── extract_item_catalog.py      # extrae textos de objetos de data5.sdb
├── tools/
│   └── build_site.py                # genera docs/ HTML único + índice
├── web/
│   ├── index.html                   # plantilla dev/filtro (inglés)
│   ├── app.js
│   └── style.css
├── data/
│   ├── clan_chest_capture.json      # última captura
│   ├── clans/
│   │   └── fallen-angels.json       # captura de Fallen Angels
│   ├── sample_capture.json          # muestra simulada
│   └── item_catalog.json
├── docs/                            # salida de GitHub Pages
│   ├── index.html
│   ├── fallen-angels.html
│   └── .nojekyll
└── tests/
    ├── test_hook.lua
    ├── fake_game.cpp
    ├── fallen-angels-screenshot.png
    └── index-screenshot.png
```

---

## Por qué no otros métodos

- **Modificar `scripts.ngz`**: el ResourceManager del cliente compara los recursos locales con la lista del servidor y vuelve a descargar todo lo que difiere.
- **OCR + hover**: requiere mover el ratón de celda en celda, lento y automatización; este proyecto lee directamente el estado de Lua del cliente.
- **Consola del juego**: el juego tiene una consola integrada, pero su tecla de activación no está en la lista actual de ajustes asignables; este hook no depende de ella.

---

## Si una futura actualización del juego rompe la captura

Comprueba primero dos registros:

```text
data/clan_chest_hook_native.log
data/clan_chest_hook_lua.log
```

| Síntoma | Dirección |
|---|---|
| el registro nativo solo tiene el pid del lanzador | `rolauncher` no pasó `LD_PRELOAD` al proceso real del juego |
| no aparece `game_core entity is available` | aún no se ha iniciado sesión, o cambió el estado/nombre de la entidad `game_core` |
| aparece `selected client Lua state` pero no hay marcador de instalación | el estado seleccionado no tiene `ClanChest`, o los scripts de interfaz aún no están cargados |
| hay marcador pero no hay captura | no se ha abierto el cofre de clan, o no se disparó `ClanChest.update` |
| el juego se cuelga | usa primero el lanzador original y luego prueba `GAME_DIR=/path/to/regnum2`; conserva el registro nativo |

---

## Riesgos y limitaciones

- La instrumentación en tiempo de ejecución del cliente puede estar prohibida por el anti-cheat o los términos de servicio; valora el riesgo tú mismo y prueba primero con `regnum2`.
- El hook depende de los símbolos exportados del binario actual del cliente y de los offsets de `LuaEntity`; puede requerir una nueva comprobación tras una actualización del juego.
- Cada `ClanChest.update` sobrescribe el mismo JSON de captura; no hay historial. Añade copias versionadas si necesitas historial.
- `data/sample_capture.json` son datos simulados; `tools/build_site.py` se niega a publicar datos con `meta.sample = true`.
- Antes de crear un sitio público de GitHub Pages, confirma que el clan acepta que el contenido del cofre sea público; los campos personales (mail/owner) de esta captura están vacíos.
