[English](README.md) | [繁體中文](README.zh-TW.md) | **Français** | [Deutsch](README.de.md) | [Español](README.es.md)

> Cette page est une traduction ; la version de référence est le [README en anglais](README.md).

# Capture de coffre de clan + site de filtrage

Un outil de capture pour les coffres de clan de **Champions of Regnum** et un site de filtrage en anglais publiable sur **GitHub Pages**.

- Pas d'OCR et pas de survol objet par objet.
- Aucune modification de `scripts.ngz` ; utilise un hook d'exécution côté client.
- Un clan par page, HTML entièrement autonome (données, CSS et JS intégrés). Aucun backend requis.
- Données actuelles : **Fallen Angels**, 246 objets (capturés le 2026-12-28 à 09:21 UTC).

![Page du coffre de clan Fallen Angels](tests/fallen-angels-screenshot.png)

---

## État

- ✅ Capture en direct réussie. `data/clan_chest_capture.json` contient les 246 objets complets de Fallen Angels.
- ✅ `data/clan_chest_hook_native.log` affiche `game_core entity is available`, `selected client Lua state ...` et `Lua hook installed successfully`.
- ✅ `data/clan_chest_hook_lua.log` montre le hook installé et 246 objets capturés à l'ouverture du coffre.
- ✅ Le site de filtrage en anglais est terminé ; `web/` est la version de développement et `docs/` la version statique en un seul HTML publiable.
- ✅ Sortie GitHub Pages générée : `docs/index.html`, `docs/fallen-angels.html`, `docs/.nojekyll`.
- ✅ Chrome headless a vérifié le HTML unique ouvert via `file://` : filtres, recherche, tri et chargement différé des données brutes fonctionnent.
- ✅ GitHub Pages : https://fatazity.github.io/regnum-clan-chest/ (dépôt : `fatazity/regnum-clan-chest`).

---

## Voir le résultat

### HTML unique (sans backend)

Ouvrir :

```text
docs/fallen-angels.html
```

Ou après déploiement :

```text
https://fatazity.github.io/regnum-clan-chest/fallen-angels.html
```

`docs/index.html` est l'index des clans et pourra plus tard pointer vers d'autres pages de clan.

### Version de développement (serveur local)

```sh
cd /path/to/regnum-clan-chest
./serve_web.sh
# open http://127.0.0.1:8765/web/
```

La version de développement garde les outils Load JSON / Reload capture / Sample data / Auto reload ; ils sont masqués dans le HTML unique publié.

---

## Refaire une capture (nécessite le jeu)

```sh
cd /path/to/regnum-clan-chest
./run_with_capture.sh
```

Connectez-vous au jeu et **ouvrez le coffre de clan** ; cela remplace :

```text
data/clan_chest_capture.json
```

Tester avec une installation secondaire :

```sh
GAME_DIR=/path/to/regnum2 ./run_with_capture.sh
```

Déroulement :

1. `run_with_capture.sh` ajoute `native/libclanchest.so` à `LD_PRELOAD` (en conservant le `regnum-hideproc.so` existant).
2. La bibliothèque intercepte `glXSwapBuffers` ; après la trame, elle récupère l'entité `game_core` et le `lua_State*` du client de jeu.
3. Elle charge `scripts/clan_chest_hook.lua` via l'API C Lua exportée (`luaL_loadstring` / `lua_pcall`).
4. Le hook Lua enveloppe `ClanChest.update(dds)` : il laisse la mise à jour officielle remplir le global `ClanChestItems`, puis sérialise tout le tableau en JSON.

Les entrées de `ClanChestItems` sont les tables complètes produites par `unpack_inventory_item()` (nom, qualité, matériau, sous-catégorie, modificateurs, classes/niveau/sous-classe requis, poids, durabilité, valeurs, etc.), et pas seulement les icônes affichées par l'interface.

> `run_with_capture.sh` saute volontairement le flux de sauvegarde/promotion de votre `launch.sh` d'origine afin d'isoler le test de capture. Si vous voulez ce flux, intégrez-le séparément.

### Notes de capture

- Il s'agit d'une instrumentation d'exécution injectée dans le processus client ; elle ne modifie pas les fichiers du jeu, mais peut être considérée comme une modification du client par l'anti-triche ou les conditions d'utilisation. Évaluez vous-même le risque pour votre compte et testez d'abord sur `regnum2`.
- La capture dépend des symboles exportés du binaire client actuel et des offsets de `LuaEntity` ; une mise à jour du jeu peut nécessiter de les revérifier.
- Trois objets de la capture ont pour qualité la chaîne de repli du jeu `[err][item_quality][-1]` ; la génération statique la supprime.
- Quelques modificateurs ne figurent pas dans les tables de texte (`2_9`, `14_27`, catégorie 30, etc.). Le site les affiche comme `Normal Protection` et `Armor Set` ; les indicateurs d'objet de catégorie 30 ne sont pas affichés comme statistiques mais restent dans les données brutes.
- Dans la capture actuelle, `meta.language` est une table vide ; la génération statique la supprime.

---

## Générer le site GitHub Pages

### Tout générer

```sh
python3 tools/build_site.py
```

Sortie :

```text
docs/
├── index.html              # index des clans
├── fallen-angels.html      # page unique autonome (CSS + JS + données complètes)
└── .nojekyll
```

- `docs/fallen-angels.html` fait environ 1,0 Mio car les 246 enregistrements d'objets y sont intégrés.
- CSS, JavaScript et données d'objets sont intégrés ; aucun fetch JSON ni serveur requis.
- Fonctionne ouvert via `file://` et déployé sur GitHub Pages.
- Les données brutes de chaque objet sont générées à l'ouverture de son `<details>`, pour que le DOM initial reste petit.

### Ajouter ou mettre à jour un autre clan

1. Faites une capture pour produire `data/clan_chest_capture.json`.
2. Copiez-la dans le fichier du clan :

   ```sh
   cp data/clan_chest_capture.json data/clans/fallen-angels.json
   ```

   D'autres clans peuvent utiliser `data/clans/<slug>.json`.

3. Ajoutez une entrée dans `clans.json` :

   ```json
   {
     "slug": "fallen-angels",
     "name": "Fallen Angels",
     "source": "data/clans/fallen-angels.json"
   }
   ```

   - `slug` devient le nom de fichier, p. ex. `docs/fallen-angels.html`.
   - `name` est le nom du clan affiché sur la page.
   - `source` est relatif à `clans.json`.

4. Régénérez :

   ```sh
   python3 tools/build_site.py
   ```

5. Validez et poussez `docs/`.

Le script de génération vérifie qu'un tableau `items` existe et refuse `meta.sample = true`, afin que des données fictives ne puissent pas être publiées comme clan.

### Configuration de GitHub Pages

1. Poussez ce dépôt sur GitHub.
2. Dépôt → **Settings → Pages**.
3. Build and deployment → Source : **Deploy from a branch**.
4. Sélectionnez la branche `main` (ou votre branche par défaut) et le dossier **`/docs`**.
5. Après enregistrement, l'URL du site est :

   ```text
   https://fatazity.github.io/regnum-clan-chest/
   ```

   La racine sert `docs/index.html` ; la page Fallen Angels est à `docs/fallen-angels.html`.

> Si vous voulez que la racine affiche directement Fallen Angels, copiez `docs/fallen-angels.html` sur `docs/index.html`, ou modifiez l'index selon votre page d'entrée préférée. Par défaut, c'est un index des clans pour pouvoir en ajouter d'autres plus tard.

Note publique : publier sur GitHub Pages public rend les données du coffre de clan publiques. Dans cette capture de Fallen Angels, `mail_sender`, `mail_subject`, `mail_content`, `original_owner` et les champs similaires sont vides ; confirmez tout de même que le clan accepte que ces données soient publiques.

---

## Fonctionnalités du filtre (interface en anglais)

- Recherche : nom, description, statistiques, classe, matériau, ID de modèle/d'instance (plusieurs mots-clés séparés par des espaces ; tous doivent correspondre)
- Catégorie, Qualité, Rareté, Matériau
- Niveau d'objet Min/Max
- Utilisabilité : utilisable par classe, sous-classe, mon niveau (les objets qui ne listent qu'une sous-classe sont rattachés à la classe parente, p. ex. Barbarian → Warrior)
- Statistique + valeur minimale de la statistique
- Tri : nom, niveau d'objet, niveau requis, qualité, rareté, quantité
- Chaque carte : badges de rareté/qualité, prérequis, poids (kg), portée, durabilité, vitesse d'attaque (Ultra fast … Ultra slow), empilable/équipable, modificateurs
- Les données brutes peuvent être dépliées pour voir le JSON complet
- Les pages statiques sont en anglais et utilisent l'heure UTC ; qualité de fabrication et rareté de type sont affichées séparément

Comptages de filtre vérifiés (Fallen Angels, 246 objets) :

| Filtre | Résultat |
|---|---:|
| Rareté = Legendary | 11 |
| Classe = Warrior, Mon niveau = 60 | 117 |
| Statistique = Critical chance, Min = 30 | 18 |
| Rareté = Magical, Catégorie = Hammers | 6 |
| Recherche = staff | 37 |

---

## Source du site de filtrage

- `web/index.html`, `web/app.js`, `web/style.css` : source de développement partagée, aussi le modèle pour la génération statique.
- `tools/build_site.py` : combine `web/` et le JSON de chaque clan en un HTML unique et génère `docs/index.html`.
- `clans.json` : liste des clans.
- `docs/` : sortie de génération pour GitHub Pages.
- `data/clans/fallen-angels.json` : capture brute de Fallen Angels (source de la génération statique).
- `data/clan_chest_capture.json` : dernière capture brute.
- `data/sample_capture.json` : échantillon fictif (10 objets) pour l'interface de développement.
- `data/item_catalog.json` : 5 758 entrées de texte d'objets extraites de `data5.sdb`, utile pour vérifier noms/descriptions/libellés de statistiques.

---

## Extrait du dernier journal de capture en direct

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

## Vérification

- `luajit tests/test_hook.lua` : simule `ClanChest.update` / `ClanChestItems` ; vérifie le JSON, la qualité/matériau/rareté, les noms de modificateurs et le marqueur.
- `tests/fake_game` : symboles synthétiques `EntityManager` / API Lua et faux champs d'entité ; vérifie la résolution des symboles du preload, la sélection du lua_State, le chargement du hook et l'arrêt sur marqueur.
- Jeu en direct : 246 objets de Fallen Angels capturés ; journaux natif et Lua OK.
- `node --check web/app.js` et `python3 -m py_compile tools/build_site.py`.
- Chrome headless a ouvert `docs/fallen-angels.html` via `file://` : titre, Source, heure de capture UTC, 246 objets, comptages de filtre et données brutes différées fonctionnent tous.
- Chrome headless a ouvert `web/` via HTTP et confirmé que le flux de fetch de développement fonctionne toujours.

### Reconstruction / vérifications manuelles

```sh
# Reconstruire le HTML unique
python3 tools/build_site.py

# Ou reconstruire d'abord le preload natif
./build.sh

# Ouvrir la version de développement
./serve_web.sh
# http://127.0.0.1:8765/web/

# Vérifier la capture actuelle
python3 - <<'EOF'
import json
d=json.load(open('data/clan_chest_capture.json'))
print(len(d['items']), 'items', d['meta'])
EOF
```

---

## Structure des fichiers

```text
clan-chest/
├── README.md
├── README.zh-TW.md
├── README.fr.md
├── README.de.md
├── README.es.md
├── clans.json                       # liste des clans (utilisée par la génération statique)
├── build.sh                         # construit native/libclanchest.so
├── run_with_capture.sh              # lance le jeu avec le preload
├── serve_web.sh                     # sert l'interface de filtrage de développement
├── native/
│   ├── clan_chest_hook.cpp          # bibliothèque de capture LD_PRELOAD
│   └── libclanchest.so
├── scripts/
│   ├── clan_chest_hook.lua          # hook dans l'état Lua du client
│   └── extract_item_catalog.py      # extrait le texte des objets de data5.sdb
├── tools/
│   └── build_site.py                # génère docs/ HTML unique + index
├── web/
│   ├── index.html                   # modèle dev/filtre (anglais)
│   ├── app.js
│   └── style.css
├── data/
│   ├── clan_chest_capture.json      # dernière capture
│   ├── clans/
│   │   └── fallen-angels.json       # capture de Fallen Angels
│   ├── sample_capture.json          # échantillon fictif
│   └── item_catalog.json
├── docs/                            # sortie GitHub Pages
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

## Pourquoi pas d'autres méthodes

- **Modifier `scripts.ngz`** : le ResourceManager du client compare les ressources locales à la liste du serveur et retélécharge tout ce qui diffère.
- **OCR + survol** : nécessite de déplacer la souris de case en case, lent et automatisé ; ce projet lit directement l'état Lua du client.
- **Console en jeu** : le jeu a une console intégrée, mais sa touche d'ouverture ne figure pas dans la liste actuelle des réglages assignables ; ce hook n'en dépend pas.

---

## Si une future mise à jour du jeu casse la capture

Vérifiez d'abord deux journaux :

```text
data/clan_chest_hook_native.log
data/clan_chest_hook_lua.log
```

| Symptôme | Piste |
|---|---|
| le journal natif ne contient que le pid du lanceur | `rolauncher` n'a pas transmis `LD_PRELOAD` au vrai processus de jeu |
| pas de `game_core entity is available` | pas encore connecté, ou l'état/nom de l'entité `game_core` a changé |
| `selected client Lua state` mais pas de marqueur d'installation | l'état sélectionné n'a pas `ClanChest`, ou les scripts d'interface ne sont pas encore chargés |
| marqueur présent mais aucune capture | le coffre de clan n'a pas été ouvert, ou `ClanChest.update` n'a pas été déclenché |
| le jeu plante | utilisez d'abord le lanceur d'origine, puis essayez `GAME_DIR=/path/to/regnum2` ; conservez le journal natif |

---

## Risques et limites

- L'instrumentation d'exécution côté client peut être interdite par l'anti-triche ou les conditions d'utilisation ; évaluez le risque vous-même et testez d'abord avec `regnum2`.
- Le hook dépend des symboles exportés du binaire client actuel et des offsets de `LuaEntity` ; il peut devoir être revérifié après une mise à jour du jeu.
- Chaque `ClanChest.update` écrase le même JSON de capture ; il n'y a pas d'historique. Ajoutez des copies versionnées si vous avez besoin d'historique.
- `data/sample_capture.json` est une donnée fictive ; `tools/build_site.py` refuse de publier des données avec `meta.sample = true`.
- Avant de créer un site GitHub Pages public, confirmez que le clan accepte de rendre le contenu du coffre public ; les champs personnels (mail/owner) de cette capture sont vides.
