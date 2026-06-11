# Carte des box en location — France

Outil pour cartographier les centres de self-stockage des principales enseignes nationales et repérer les zones potentiellement sous-dotées.

Enseignes intégrées : Homebox, Shurgard, Une Pièce en Plus, Annexx, Locakase, Selfstock, Mondialbox, À Chacun son Box, Stockerseul, Okbox, Locabox, Leaderbox, Zebrabox, Abribox, LebonBox, Stocker Ranger, ContientPlus, + complément OpenStreetMap.

## Installation

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Utilisation

Collecte + analyse + carte :

```bash
python main.py
```

Résultats dans `output/` :
- `centres.json` — données brutes
- `gaps.json` — villes et départements sous-dotés
- `carte.html` — carte interactive (ouvrir dans un navigateur)

Options utiles :

```bash
# Test rapide (10 centres Homebox seulement)
python main.py --brands homebox --limit 10

# Re-générer la carte depuis les données existantes
python main.py --skip-collect

# Changer le seuil de distance (défaut : 30 km)
python main.py --skip-collect --threshold 25
```

## Lecture de la carte

| Symbole | Signification |
|---------|---------------|
| Points colorés | Centres par enseigne |
| Marqueurs orange | Villes >20 000 hab. à plus de 30 km du centre le plus proche |

## Limites

- Données collectées depuis les sites publics des enseignes (pas d'API officielle).
- Resotainer et Lockall ne sont pas intégrés (sites inaccessibles au moment du développement).
- Le marché compte ~2 100 centres au total ; toutes les enseignes ne sont pas encore couvertes.
- L'analyse « zones blanches » se base sur la distance aux centres recensés, pas sur la population fine par commune.

## Ajouter une enseigne

Créer un module dans `collectors/` sur le modèle de `homebox.py`, puis l'appeler dans `main.py`.
