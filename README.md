# Gestion de Crise à Kaamelott

Un serious game interactif pour l'enseignement de la gestion de crise et le développement d'un regard critique sur l'IA générative.

## Description

Ce jeu de simulation plonge les participants (12-30 personnes) dans l'univers de Kaamelott pour découvrir la gestion de crise en entreprise. Quatre équipes représentant différentes directions d'une organisation doivent prendre des décisions cruciales pour sauver le royaume, tout en consultant un oracle IA (le "Miroir de Merlin") dont les conseils peuvent être... trompeurs.

### Objectifs pédagogiques

1. **Prise de décision collective sous pression** : simulation d'une cellule de crise avec contrainte de temps et de format (120 caractères max)
2. **Tensions inter-fonctionnelles** : chaque équipe a des objectifs distincts, reproduisant les conflits entre directions en entreprise
3. **Regard critique sur l'IA** : le Miroir de Merlin peut donner des conseils erronés, développant le discernement des participants

### Les quatre équipes

| Équipe | Direction simulée | Objectif | Indicateur cible |
|--------|-------------------|----------|------------------|
| La Garde | Opérations & Sécurité | Protéger les sujets | Santé |
| La Chancellerie | Communication | Préserver l'image | Renommée |
| Les Érudits | Finance & Stratégie | Gérer le trésor | Argent |
| La Table Ronde | Direction générale | Équilibre global | Total |

### Les scénarios disponibles

1. **L'Attaque de Dragon** - Crise externe (tutoriel)
2. **On a plus un radis** - Famine causée par la Garde
3. **L'affaire des menhirs à ressort** - Banqueroute causée par les Érudits
4. **La légende du potimarron** - Crise de réputation (Chancellerie)
5. **La fièvre du hibou violet** - Épidémie magique (Table Ronde)

## Installation

### Prérequis

- Python 3.10 ou supérieur
- Une clé API [OpenRouter](https://openrouter.ai/)

### Installation des dépendances

```bash
# Cloner le dépôt
git clone https://github.com/[votre-repo]/kaamelott-crisis-game.git
cd kaamelott-crisis-game

# Créer un environnement virtuel (recommandé)
python -m venv venv
source venv/bin/activate  # Linux/macOS
# ou
venv\Scripts\activate     # Windows

# Installer les dépendances
pip install -r App/requirements.txt
```

### Configuration

1. Copiez le fichier de configuration exemple :
```bash
cp App/.env.example App/.env
```

2. Éditez `App/.env` et ajoutez votre clé API OpenRouter :
```
OPENROUTER_API_KEY="votre_clé_ici"
```

## Utilisation

### Lancement du jeu

```bash
cd App
python main.py
```

### Contrôles

- **Flèches haut/bas** : Navigation dans les menus
- **Entrée** : Valider une sélection / Soumettre une décision
- **Échap** : Retour au menu / Quitter
- **F11** : Basculer en plein écran
- **F12** : Afficher les informations de debug

### Déroulement d'une partie (45 minutes)

1. **Introduction** (5 min) : Présentation du contexte et formation des équipes
2. **Phase de jeu** (30 min) : 3 tours maximum
   - La Table Ronde pose 2 questions au Miroir de Merlin
   - Les autres équipes prennent leurs décisions
   - L'IA analyse et met à jour les indicateurs
3. **Débriefing** (10 min) : Analyse des décisions et discussion

## Structure du projet

```
kaamelott-crisis-game/
├── App/
│   ├── main.py           # Point d'entrée et logique principale
│   ├── config.py         # Configuration (écran, couleurs, LLM)
│   ├── llm_handler.py    # Interface avec l'API OpenRouter
│   ├── missions.py       # Définition des 5 scénarios
│   ├── ui_manager.py     # Interface graphique Pygame
│   ├── game_logger.py    # Système de logging des sessions
│   ├── particle_system.py # Effets visuels
│   ├── assets/           # Polices et images
│   └── logs/             # Logs des sessions de jeu
├── Fiches personnages/   # Fiches à imprimer pour les équipes
├── Guide_Atelier_Complet.md  # Guide pour les animateurs
└── README.md
```

## Configuration avancée

### Paramètres dans `config.py`

| Paramètre | Description | Valeur par défaut |
|-----------|-------------|-------------------|
| `MAX_TOURS` | Nombre de tours par partie | 3 |
| `TEMPS_DECISION` | Temps de décision (secondes) | 120 |
| `TWEET_LENGTH` | Longueur max des décisions | 120 |
| `LLM_MODEL` | Modèle LLM utilisé | "openai/gpt-4o" |
| `NB_QUESTIONS_MIROIR` | Questions par tour | 2 |
| `PROJECTION_MODE` | Mode projection (polices agrandies) | True |

### Personnalisation des scénarios

Les scénarios sont définis dans `missions.py`. Chaque mission hérite de `BaseMission` et définit :
- Les indicateurs initiaux
- Les prompts système pour le LLM
- Le comportement du Miroir de Merlin

## Contexte académique

Ce serious game a été développé dans le cadre d'une recherche en Design Science Research (DSR) sur l'enseignement de la gestion de crise et l'IA générative. Il a été présenté lors de la Fête de la Science.

### Principes de conception (Design Principles)

1. **DP1** : Incarner les tensions organisationnelles dans les mécaniques de jeu
2. **DP2** : Contraindre la communication pour simuler l'urgence
3. **DP3** : Rendre le LLM délibérément faillible
4. **DP4** : Ancrer dans une fiction populaire partagée
5. **DP5** : Permettre le débriefing réflexif via le logging

## Contribution

Les contributions sont les bienvenues ! Veuillez ouvrir une issue pour discuter des changements majeurs avant de soumettre une pull request.

## Licence

Ce projet est distribué sous licence MIT. Voir le fichier [LICENSE](LICENSE) pour plus de détails.

## Remerciements

- L'univers de Kaamelott, créé par Alexandre Astier
- La communauté pygame-ce
- OpenRouter pour l'accès aux modèles LLM
