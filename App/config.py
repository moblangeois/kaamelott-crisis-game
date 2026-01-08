# config.py
import os

# --- Constantes de jeu ---
MAX_TOURS = 3  # Maximum 3 tours par partie
MAX_INDICATORS = 5  # Maximum 5 niveaux par indicateur
TEMPS_DECISION = 120  # 2 minutes par équipe pour décider

# --- Fenêtre et Layout ---
SCREEN_WIDTH = 1920
SCREEN_HEIGHT = 1080
FPS = 60
MAIN_MARGIN = 40
TWEET_LENGTH = 120

# --- Mode Projection pour Fête de la Science ---
PROJECTION_MODE = True  # Activer pour optimiser pour 30 élèves
PROJECTION_FONT_SCALE = 1.4  # Tailles de police agrandies
PROJECTION_HIGH_CONTRAST = False  # Couleurs plus contrastées

# --- Couleurs (style médiéval Kaamelott) ---
COLOR_WHITE = (255, 255, 255)
COLOR_BLACK = (0, 0, 0)
COLOR_TEXT_INPUT_BG = (10, 20, 35)
COLOR_TEXT_INPUT_BORDER = (100, 110, 125)

# Palette médiévale/dorée pour Kaamelott
COLOR_ROYAL_GOLD = (255, 215, 0)         # Or royal pour titres
COLOR_DARK_GOLD = (184, 134, 11)         # Or foncé pour bordures
COLOR_PARCHMENT = (248, 243, 218)        # Parchemin pour texte
COLOR_PARCHMENT_DARK = (218, 213, 188)   # Parchemin foncé
COLOR_BURGUNDY = (128, 0, 32)            # Bordeaux pour éléments importants
COLOR_FOREST_GREEN = (34, 139, 34)       # Vert forêt pour gains
COLOR_CRIMSON = (220, 20, 60)            # Cramoisi pour pertes
COLOR_MEDIEVAL_BLUE = (72, 61, 139)      # Bleu médiéval
COLOR_STONE_GRAY = (112, 128, 144)       # Gris pierre

# Couleurs optimisées pour projection avec thème médiéval
if PROJECTION_HIGH_CONTRAST:
    COLOR_TEXT_PRIMARY = COLOR_PARCHMENT      # Texte principal en parchemin
    COLOR_TEXT_SECONDARY = COLOR_PARCHMENT_DARK    # Texte secondaire
    COLOR_TEXT_HIGHLIGHT = COLOR_ROYAL_GOLD   # Titres en or royal
    COLOR_PANEL_BG = (20, 20, 20, 250)       # Fond sombre pour contraste
else:
    COLOR_TEXT_PRIMARY = COLOR_PARCHMENT
    COLOR_TEXT_SECONDARY = COLOR_STONE_GRAY
    COLOR_TEXT_HIGHLIGHT = COLOR_ROYAL_GOLD
    COLOR_PANEL_BG = (45, 35, 25, 230)       # Brun foncé semi-transparent

# Couleurs d'interface mises à jour
COLOR_BUTTON = COLOR_MEDIEVAL_BLUE
COLOR_BUTTON_HOVER = (102, 91, 169)
COLOR_MENU_BUTTON = (70, 60, 50)         # Brun foncé
COLOR_MENU_BUTTON_HOVER = (100, 90, 80)  # Brun plus clair

# Couleurs spéciales
COLOR_ANIMATOR_INFO = COLOR_FOREST_GREEN  # Vert pour infos animateur

# Couleurs pour les animations d'indicateurs
COLOR_ANIM_GAIN = COLOR_FOREST_GREEN      # Vert pour gains
COLOR_ANIM_LOSS = COLOR_CRIMSON           # Rouge pour pertes

# Couleurs pour les bordures dorées
COLOR_BORDER_GOLD = COLOR_DARK_GOLD
COLOR_BORDER_GOLD_LIGHT = COLOR_ROYAL_GOLD

# Couleurs pour les ombres
COLOR_SHADOW_DARK = (0, 0, 0, 128)       # Ombre foncée semi-transparente
COLOR_SHADOW_GOLD = (184, 134, 11, 100)  # Ombre dorée légère

# --- Polices ---
# Configuration des polices multiples pour différents usages
FONT_PATHS = {
    'title': os.path.join("assets", "Cinzel-VariableFont_wght.ttf"),        # Titres principaux (royal)
    'body': os.path.join("assets", "Almendra-Regular.ttf"),                # Texte général (médiéval)
    'body_bold': os.path.join("assets", "Almendra-Bold.ttf"),              # Texte important
    'interface': os.path.join("assets", "Exo2-VariableFont_wght.ttf"),     # Interface moderne
    'retro': os.path.join("assets", "PressStart2P-Regular.ttf"),           # Éléments rétro/gaming
    'fallback': os.path.join("assets", "Jersey10-Regular.ttf")             # Police de secours
}

# Police principale (pour compatibilité avec le code existant)
FONT_PATH = FONT_PATHS['body']

# Tailles de police adaptées pour projection (réduites de 30%)
if PROJECTION_MODE:
    FONT_SIZE_LARGE = int(36 * PROJECTION_FONT_SCALE * 0.7)      # ~35px (était ~50px)
    FONT_SIZE_MEDIUM = int(30 * PROJECTION_FONT_SCALE * 0.7)     # ~29px (était ~42px)
    FONT_SIZE_TEXT_INPUT = int(48 * PROJECTION_FONT_SCALE * 0.7) # ~47px (était ~67px)
    FONT_SIZE_SMALL = int(24 * PROJECTION_FONT_SCALE * 0.7)      # ~24px (était ~34px)
    FONT_SIZE_EXTRA_LARGE = int(48 * PROJECTION_FONT_SCALE * 0.7)  # ~47px (était ~67px)
else:
    FONT_SIZE_LARGE = int(36 * 0.7)        # 25px (était 36px)
    FONT_SIZE_MEDIUM = int(30 * 0.7)       # 21px (était 30px)
    FONT_SIZE_TEXT_INPUT = int(48 * 0.7)   # 34px (était 48px)
    FONT_SIZE_SMALL = int(24 * 0.7)        # 17px (était 24px)
    FONT_SIZE_EXTRA_LARGE = int(48 * 0.7)  # 34px (était 48px)

# --- Assets ---
ASSET_DIR = "assets"
BACKGROUND_IMG_1_PATH = os.path.join(ASSET_DIR, "background_1.png")  # Indice 1
BACKGROUND_IMG_2_PATH = os.path.join(ASSET_DIR, "background_2.png")  # Indice 2
BACKGROUND_IMG_3_PATH = os.path.join(ASSET_DIR, "background_3.png")  # Indice 3  
BACKGROUND_IMG_4_PATH = os.path.join(ASSET_DIR, "background_4.png")  # Indice 4
BACKGROUND_IMG_5_PATH = os.path.join(ASSET_DIR, "background_5.png")  # Indice 5
HEART_ICON_PATH = os.path.join(ASSET_DIR, "heart.png")
COIN_ICON_PATH = os.path.join(ASSET_DIR, "coin.png")
TRUMPET_ICON_PATH = os.path.join(ASSET_DIR, "fame.png")
ICON_SIZE = (60, 60)

# --- IA & LLM ---
# Modèle suggéré pour sa rapidité et sa capacité à gérer le JSON
LLM_MODEL = "openai/gpt-4o"

# --- Mode Animateur ---
ANIMATOR_MODE = True  # Afficher les informations supplémentaires pour l'animateur
SHOW_INTERNAL_STATE = True   # Afficher les détails techniques (debug)

# Modèle pour la Table Ronde, optimisé pour l'équilibre
LLM_MODEL_TABLE_RONDE = "openai/gpt-4o"

# --- Logique du jeu ---
INITIAL_INDICATORS = {'sante': 3, 'argent': 3, 'renommee': 3}

# --- Configuration du Miroir de Merlin ---
NB_QUESTIONS_MIROIR = 2  # Nombre de questions que la Table Ronde peut poser au Miroir par tour

TEAMS = {
    'garde': "La garde de Kaamelott (opérations & sécurité)",
    'chancellerie': "La chancellerie (communication & affaires publiques)", 
    'erudits': "Le conclave des érudits (stratégie économique)",
    'table_ronde': "La Table Ronde (direction générale & Miroir de Merlin)"
}