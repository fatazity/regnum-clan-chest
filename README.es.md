[English](README.md) | [繁體中文](README.zh-TW.md) | [Français](README.fr.md) | [Deutsch](README.de.md) | **Español**

> Esta es una traducción; la versión principal es el [README en inglés](README.md).

# Champions of Regnum · filtros de cofres de clan

Páginas públicas de solo lectura para filtrar los cofres de clan de **Champions of Regnum**. Elige un clan, busca objetos y filtra por rareza, clase, nivel y atributos. Las páginas son estáticas: no requieren inicio de sesión, instalación ni backend.

![Página del cofre de clan Fallen Angels](tests/fallen-angels-screenshot.png)

---

## Abrir las páginas

- **Índice de clanes:** https://fatazity.github.io/regnum-clan-chest/
- **Fallen Angels:** https://fatazity.github.io/regnum-clan-chest/fallen-angels.html

Instantánea actual: **Fallen Angels**, **246 objetos**, capturada el **2026-12-28 a las 09:21 UTC**.

Las páginas muestran una instantánea tomada en ese momento; no son una vista en tiempo real del cofre de clan.

---

## Qué puedes hacer

- Buscar por nombre de objeto, descripción, atributos, clase, material o ID de objeto.
- Filtrar por categoría, calidad, rareza, material y nivel de objeto.
- Comprobar si un objeto es utilizable por tu clase, subclase y nivel.
- Encontrar objetos con un atributo concreto y un valor mínimo.
- Ordenar por nombre, nivel de objeto, nivel requerido, calidad, rareza o cantidad.
- Desplegar **Raw data** en una tarjeta de objeto para ver todos los datos subyacentes.

Las etiquetas de la interfaz se pueden cambiar entre inglés y español; los datos de los objetos permanecen en el idioma del juego en el que se capturaron.

Ejemplos de filtros (Fallen Angels, 246 objetos):

| Filtro | Resultado |
|---|---:|
| Rareza = Legendary | 11 |
| Clase = Warrior, Mi nivel = 60 | 117 |
| Atributo = Critical chance, Min = 30 | 18 |
| Rareza = Magical, Categoría = Hammers | 6 |
| Búsqueda = staff | 37 |

---

## Qué contiene una página

Cada tarjeta de objeto muestra el nombre, la calidad y la rareza, el material y la categoría, el nivel de objeto, la clase/subclase y el nivel requeridos, el peso, el alcance, la durabilidad, la velocidad de ataque y los modificadores. Los objetos que solo indican una subclase se asignan a la clase padre (por ejemplo, los objetos Barbarian aparecen en Warrior).

Los datos publicados cubren solo objetos de cofres de clan. No se incluyen campos de jugador, correo, propietario ni cuenta.

---

## Páginas estáticas

- Cada clan tiene una página HTML totalmente autocontenida.
- Las páginas funcionan sin servidor, inicio de sesión ni instalación, y se pueden marcar como favoritas o compartir.
- El índice de clanes enlaza a cada página de clan disponible.
- Si un clan se publica en más de un idioma del juego, cada versión aparece como una tarjeta separada en el índice de clanes; la insignia de la tarjeta indica el idioma de los datos.
