# ui_manager.py
import pygame
import textwrap
import os
from config import *

# Couleurs pour les animations d'indicateurs si non définies dans config.py
COLOR_ANIM_GAIN = (0, 200, 0)  # Vert
COLOR_ANIM_LOSS = (200, 0, 0) # Rouge

class UIManager:
    def __init__(self, screen):
        self.screen = screen
        self.width, self.height = screen.get_size()
        
        # Nouvelle architecture avec bandeau à droite pour le miroir
        self.top_panel_height = 85      # Bandeau haut pour les indicateurs
        self.bottom_panel_height = 160   # Bandeau bas remonté de 120 à 90px
        self.right_panel_width = 400    # Bandeau droit pour les réponses du miroir
        
        # Zone centrale (background de jeu) à gauche
        self.central_zone_y = self.top_panel_height
        self.central_zone_height = self.height - self.top_panel_height - self.bottom_panel_height
        self.central_zone_width = self.width - self.right_panel_width
        
        self._load_assets()

        # Attributs pour les animations de changement d'indicateurs
        self.active_indicator_animations = []
        self.animation_duration = 1500  # en millisecondes
        self.animation_font_key = 's' # Utiliser la petite police pour les animations
        # Pour suivre si previous_indicators a changé d'identité (nouvelle session de débrief)
        self.last_seen_previous_indicators_id = None
        
        # Système d'animations de fade-in
        self.fade_animations = {}  # {element_id: {'start_time': time, 'duration': duration, 'target_alpha': alpha}}
        self.fade_duration = 800  # Durée par défaut des fade-in en millisecondes

        # Cache pour les images de fond
        self.background_cache = {}

    def _load_assets(self):
        """Charge les polices multiples et les images."""
        # Charger les différentes polices selon leur usage
        self.fonts = {}
        
        # Polices pour titres (Cinzel)
        try:
            self.fonts.update({
                'title_xl': pygame.font.Font(FONT_PATHS['title'], FONT_SIZE_EXTRA_LARGE),
                'title_l': pygame.font.Font(FONT_PATHS['title'], FONT_SIZE_LARGE),
                'title_m': pygame.font.Font(FONT_PATHS['title'], FONT_SIZE_MEDIUM),
            })
        except pygame.error:
            print("Erreur chargement Cinzel, utilisation police de secours pour titres")
            self.fonts.update({
                'title_xl': pygame.font.Font(FONT_PATHS['fallback'], FONT_SIZE_EXTRA_LARGE),
                'title_l': pygame.font.Font(FONT_PATHS['fallback'], FONT_SIZE_LARGE),
                'title_m': pygame.font.Font(FONT_PATHS['fallback'], FONT_SIZE_MEDIUM),
            })
        
        # Polices pour texte général (Almendra)
        try:
            self.fonts.update({
                'xl': pygame.font.Font(FONT_PATHS['body'], FONT_SIZE_EXTRA_LARGE),
                'l': pygame.font.Font(FONT_PATHS['body'], FONT_SIZE_LARGE),
                'm': pygame.font.Font(FONT_PATHS['body'], FONT_SIZE_MEDIUM),
                's': pygame.font.Font(FONT_PATHS['body'], FONT_SIZE_SMALL),
                'bold_l': pygame.font.Font(FONT_PATHS['body_bold'], FONT_SIZE_LARGE),
                'bold_m': pygame.font.Font(FONT_PATHS['body_bold'], FONT_SIZE_MEDIUM),
            })
        except pygame.error:
            print("Erreur chargement Almendra, utilisation police de secours pour texte")
            self.fonts.update({
                'xl': pygame.font.Font(FONT_PATHS['fallback'], FONT_SIZE_EXTRA_LARGE),
                'l': pygame.font.Font(FONT_PATHS['fallback'], FONT_SIZE_LARGE),
                'm': pygame.font.Font(FONT_PATHS['fallback'], FONT_SIZE_MEDIUM),
                's': pygame.font.Font(FONT_PATHS['fallback'], FONT_SIZE_SMALL),
                'bold_l': pygame.font.Font(FONT_PATHS['fallback'], FONT_SIZE_LARGE),
                'bold_m': pygame.font.Font(FONT_PATHS['fallback'], FONT_SIZE_MEDIUM),
            })
            
        # Polices pour interface moderne (Exo2)
        try:
            self.fonts.update({
                'interface_l': pygame.font.Font(FONT_PATHS['interface'], FONT_SIZE_LARGE),
                'interface_m': pygame.font.Font(FONT_PATHS['interface'], FONT_SIZE_MEDIUM),
                'interface_s': pygame.font.Font(FONT_PATHS['interface'], FONT_SIZE_SMALL),
                'input': pygame.font.Font(FONT_PATHS['interface'], FONT_SIZE_TEXT_INPUT),
            })
        except pygame.error:
            print("Erreur chargement Exo2, utilisation police de secours pour interface")
            self.fonts.update({
                'interface_l': pygame.font.Font(FONT_PATHS['fallback'], FONT_SIZE_LARGE),
                'interface_m': pygame.font.Font(FONT_PATHS['fallback'], FONT_SIZE_MEDIUM),
                'interface_s': pygame.font.Font(FONT_PATHS['fallback'], FONT_SIZE_SMALL),
                'input': pygame.font.Font(FONT_PATHS['fallback'], FONT_SIZE_TEXT_INPUT),
            })
            
        # Police rétro (Press Start 2P)
        try:
            self.fonts.update({
                'retro_s': pygame.font.Font(FONT_PATHS['retro'], FONT_SIZE_SMALL),
                'retro_m': pygame.font.Font(FONT_PATHS['retro'], FONT_SIZE_MEDIUM),
            })
        except pygame.error:
            print("Erreur chargement Press Start 2P, utilisation police de secours")
            self.fonts.update({
                'retro_s': pygame.font.Font(FONT_PATHS['fallback'], FONT_SIZE_SMALL),
                'retro_m': pygame.font.Font(FONT_PATHS['fallback'], FONT_SIZE_MEDIUM),
            })

        # Plus besoin de charger un background par défaut ici puisqu'on charge dynamiquement
        # try:
        #     self.background_img = pygame.image.load(BACKGROUND_IMG_PATH).convert()
        #     self.background_img = pygame.transform.scale(self.background_img, (self.width, self.height))
        # except pygame.error as e:
        #     print(f"Erreur chargement image de fond: {e}"); self.background_img = None

        self.icons = {}
        for name, path in [('sante', HEART_ICON_PATH), ('argent', COIN_ICON_PATH), ('renommee', TRUMPET_ICON_PATH)]:
            try:
                img = pygame.image.load(path).convert_alpha()
                self.icons[name] = pygame.transform.scale(img, ICON_SIZE)
            except pygame.error as e:
                print(f"Erreur chargement icône '{path}': {e}"); self.icons[name] = None

    def draw_background(self, bg_type="menu", mission_id=None):
        """Dessine le background en préservant le ratio d'aspect des images 2K 16:9."""
        # D'abord, remplir tout l'écran avec une couleur de base sombre
        self.screen.fill((20, 20, 30))  # Bleu très sombre pour l'interface
        
        # Définir la zone centrale pour le background (à gauche maintenant)
        central_rect = self.get_central_zone_rect()
        
        background_image_path = None
        
        if bg_type == "neutral":
            # Fond neutre : couleur unie sombre dans la zone centrale seulement
            pygame.draw.rect(self.screen, (20, 20, 30), central_rect)
            return
        elif bg_type == "menu":
            # Background spécifique pour le menu dans la zone centrale
            background_image_path = os.path.join(ASSET_DIR, "Menu.png")
        elif bg_type == "mission" and mission_id:
            # Background basé sur la mission dans la zone centrale
            background_image_path = self._get_mission_background(mission_id)
        
        if background_image_path:
            try:
                # Vérifier le cache d'abord
                if background_image_path in self.background_cache:
                    background_image = self.background_cache[background_image_path]
                else:
                    background_image = pygame.image.load(background_image_path).convert()
                    self.background_cache[background_image_path] = background_image
                
                # Redimensionner en préservant le ratio d'aspect (images 2K 16:9)
                scaled_image, image_rect = self._scale_image_preserve_aspect(
                    background_image, central_rect
                )
                
                # Remplir la zone avec une couleur de fond avant de blitter l'image
                pygame.draw.rect(self.screen, (25, 25, 35), central_rect)
                
                # Afficher le background redimensionné et centré
                self.screen.blit(scaled_image, image_rect.topleft)
                
                # Effet léger pour "reculer" le background (sauf pour le menu)
                if bg_type != "menu":
                    self._apply_subtle_background_effect_to_zone(central_rect)
                
            except pygame.error as e:
                print(f"Erreur chargement ou affichage image de fond '{background_image_path}': {e}")
                # En cas d'erreur, utiliser une couleur unie dans la zone centrale
                pygame.draw.rect(self.screen, (40, 40, 50), central_rect)
        else:
            # Fallback : couleur unie dans la zone centrale
            pygame.draw.rect(self.screen, (40, 40, 50), central_rect)

    def _get_mission_background(self, mission_id):
        """Retourne le chemin du background basé sur l'ordre/numéro de la mission."""
        # Correspondance entre les missions réelles et les backgrounds
        # Missions dans l'ordre de difficulté/progression :
        # 1. dragon_attack (Tutoriel - crise externe) -> background_1.png
        # 2. legend_crisis (Crise de réputation - Chancellerie) -> background_2.png  
        # 3. famine_guard (Famine - Garde) -> background_3.png
        # 4. scholars_bankruptcy (Banqueroute - Érudits) -> background_4.png
        # 5. owl_fever (Épidémie magique - Table Ronde) -> background_5.png
        
        mission_backgrounds = {
            "dragon_attack": os.path.join(ASSET_DIR, "background_1.png"),            # Mission 1 - Tutoriel
            "legend_crisis": os.path.join(ASSET_DIR, "background_chancellerie.png"), # Mission 2 - Chancellerie
            "famine_guard": os.path.join(ASSET_DIR, "background_gardes.png"),        # Mission 3 - Garde
            "scholars_bankruptcy": os.path.join(ASSET_DIR, "background_erudits.png"), # Mission 4 - Érudits
            "owl_fever": os.path.join(ASSET_DIR, "background_table_ronde.png"),      # Mission 5 - Table Ronde
        }
        
        return mission_backgrounds.get(mission_id, os.path.join(ASSET_DIR, "background_1.png"))

    def _scale_image_preserve_aspect(self, image, target_rect):
        """Redimensionne une image en préservant son ratio d'aspect pour s'adapter à une zone cible."""
        image_width, image_height = image.get_size()
        target_width, target_height = target_rect.size
        
        # Calculer les ratios
        image_ratio = image_width / image_height
        target_ratio = target_width / target_height
        
        if image_ratio > target_ratio:
            # L'image est plus large que la zone cible
            # Ajuster selon la largeur
            new_width = target_width
            new_height = int(target_width / image_ratio)
        else:
            # L'image est plus haute que la zone cible
            # Ajuster selon la hauteur
            new_height = target_height
            new_width = int(target_height * image_ratio)
        
        # Redimensionner l'image
        scaled_image = pygame.transform.scale(image, (new_width, new_height))
        
        # Centrer l'image dans la zone cible
        image_x = target_rect.x + (target_width - new_width) // 2
        image_y = target_rect.y + (target_height - new_height) // 2
        image_rect = pygame.Rect(image_x, image_y, new_width, new_height)
        
        return scaled_image, image_rect

    def _truncate_text_with_ellipsis(self, text, max_chars=200):
        """Tronque le texte avec des ellipses si trop long."""
        if len(text) <= max_chars:
            return text
        # Chercher le dernier espace avant la limite pour ne pas couper un mot
        truncated = text[:max_chars]
        last_space = truncated.rfind(' ')
        if last_space > max_chars * 0.8:  # Si l'espace est proche de la fin
            truncated = truncated[:last_space]
        return truncated + "..."

    def _draw_empty_mirror_panel(self, panel_rect):
        """Dessine le panneau miroir vide."""
        # Titre du panneau
        title_rect = pygame.Rect(panel_rect.left + 10, panel_rect.top + 15, 
                                panel_rect.width - 20, 40)
        self.draw_text("Miroir de Merlin", title_rect, 'title_m', COLOR_TEXT_HIGHLIGHT, 
                      h_align='center')
        
        # Message d'attente avec retours à la ligne appropriés
        content_rect = pygame.Rect(panel_rect.left + 15, panel_rect.top + 60, 
                                  panel_rect.width - 30, panel_rect.height - 80)
        self.draw_text("Le miroir attend\nvos questions...", content_rect, 'm', 
                      COLOR_TEXT_SECONDARY, h_align='center', v_align='center')

    def _draw_mirror_panel_content(self, panel_rect, questions=None, answers=None, current_turn=1):
        """Dessine le contenu du panneau miroir avec questions et réponses."""
        # Titre avec numéro de tour
        title_rect = pygame.Rect(panel_rect.left + 10, panel_rect.top + 15, 
                                panel_rect.width - 20, 40)
        title_text = f"Miroir - Tour {current_turn}"
        self.draw_text(title_text, title_rect, 'title_m', COLOR_TEXT_HIGHLIGHT, 
                      h_align='center')
        
        # Zone de contenu
        content_y = panel_rect.top + 60
        content_height = panel_rect.height - 80
        
        if not questions or not any(questions):
            # Pas encore de questions
            content_rect = pygame.Rect(panel_rect.left + 15, content_y, 
                                      panel_rect.width - 30, content_height)
            self.draw_text("En attente des\\nquestions de la\\nTable Ronde...", 
                          content_rect, 'm', COLOR_TEXT_SECONDARY, 
                          h_align='center', v_align='center')
            return
        
        # Afficher les questions et réponses
        y_offset = content_y + 10
        available_height = content_height - 20
        
        # Calculer l'espace par question
        num_questions = len([q for q in questions if q.strip()]) if questions else 0
        if num_questions == 0:
            return
            
        question_height = available_height // num_questions
        
        for i, question in enumerate(questions):
            if not question.strip():
                continue
                
            # Zone pour cette question/réponse
            q_rect = pygame.Rect(panel_rect.left + 15, y_offset, 
                               panel_rect.width - 30, question_height - 10)
            
            # Question (25% de l'espace)
            q_height = max(30, question_height // 4)
            question_rect = pygame.Rect(q_rect.left, q_rect.top, q_rect.width, q_height)
            self.draw_text(f"Q{i+1}: {question}", question_rect, 's', COLOR_TEXT_SECONDARY, 
                          wrap_width=35, h_align='left')  # Réduit de 45 à 35 pour meilleur wrapping
            
            # Réponse (75% de l'espace)
            answer_rect = pygame.Rect(q_rect.left, question_rect.bottom + 5, 
                                    q_rect.width, q_rect.height - q_height - 5)
            
            answer_text = "..."  # Par défaut
            if answers and i < len(answers) and answers[i]:
                result = answers[i]
                if isinstance(result, dict):
                    raw_answer = result.get('answer', result.get('error', '...'))
                else:
                    raw_answer = str(result)
                # Tronquer le texte si trop long
                answer_text = self._truncate_text_with_ellipsis(raw_answer, 200)
            
            # Suppression du jitter - affichage stable
            self.draw_text(answer_text, answer_rect, 'm', COLOR_TEXT_PRIMARY, 
                          wrap_width=30, h_align='left')  # Réduit de 40 à 30 pour meilleur wrapping
            
            y_offset += question_height

    def _apply_subtle_background_effect_to_zone(self, zone_rect):
        """Applique un effet subtil de profondeur à une zone spécifique."""
        # Créer une surface semi-transparente pour l'assombrissement léger
        overlay = pygame.Surface((zone_rect.width, zone_rect.height))
        overlay.set_alpha(40)  # Transparence très légère (40 sur 255)
        overlay.fill((0, 0, 0))  # Noir
        self.screen.blit(overlay, zone_rect.topleft)
        
        # Ajouter un contour subtil à la zone
        contour_width = 3
        contour_color = (0, 0, 0, 120)
        pygame.draw.rect(self.screen, contour_color, zone_rect, contour_width)

    def _apply_subtle_background_effect(self):
        """Applique un effet subtil de profondeur pour faire reculer le background."""
        # Créer une surface semi-transparente pour l'assombrissement léger
        overlay = pygame.Surface((self.width, self.height))
        overlay.set_alpha(40)  # Transparence très légère (40 sur 255)
        overlay.fill((0, 0, 0))  # Noir
        self.screen.blit(overlay, (0, 0))
        
        # Ajouter un contour subtil
        contour_width = 8
        contour_color = (0, 0, 0, 100)
        pygame.draw.rect(self.screen, contour_color, 
                        (0, 0, self.width, contour_width))  # Haut
        pygame.draw.rect(self.screen, contour_color, 
                        (0, self.height - contour_width, self.width, contour_width))  # Bas
        pygame.draw.rect(self.screen, contour_color, 
                        (0, 0, contour_width, self.height))  # Gauche
        pygame.draw.rect(self.screen, contour_color, 
                        (self.width - contour_width, 0, contour_width, self.height))  # Droite

    def draw_top_panel(self, indicators: dict = None, previous_indicators: dict = None):
        """Dessine le bandeau supérieur avec les indicateurs."""
        # Fond du bandeau haut
        top_rect = pygame.Rect(0, 0, self.width, self.top_panel_height)
        panel_surface = pygame.Surface(top_rect.size, pygame.SRCALPHA)
        
        # Dégradé subtil pour le bandeau
        for i in range(self.top_panel_height):
            alpha = max(180, 255 - i * 2)  # Dégradé de transparence
            color = (30, 30, 40, alpha)
            line_surface = pygame.Surface((self.width, 1), pygame.SRCALPHA)
            line_surface.fill(color)
            panel_surface.blit(line_surface, (0, i))
        
        self.screen.blit(panel_surface, (0, 0))
        
        # Bordure dorée en bas du bandeau
        pygame.draw.line(self.screen, COLOR_BORDER_GOLD, 
                        (0, self.top_panel_height - 2), 
                        (self.width, self.top_panel_height - 2), 2)
        
        # Dessiner les indicateurs si fournis
        if indicators:
            self.draw_indicators_in_top_panel(indicators, previous_indicators)

    def draw_bottom_panel(self):
        """Dessine le bandeau inférieur pour les interactions."""
        # Fond du bandeau bas
        bottom_y = self.height - self.bottom_panel_height
        bottom_rect = pygame.Rect(0, bottom_y, self.width, self.bottom_panel_height)
        panel_surface = pygame.Surface(bottom_rect.size, pygame.SRCALPHA)
        
        # Dégradé subtil pour le bandeau (inversé)
        for i in range(self.bottom_panel_height):
            alpha = max(180, 200 + i)  # Dégradé de transparence inversé
            color = (25, 25, 35, min(255, alpha))
            line_surface = pygame.Surface((self.width, 1), pygame.SRCALPHA)
            line_surface.fill(color)
            panel_surface.blit(line_surface, (0, i))
        
        self.screen.blit(panel_surface, (0, bottom_y))
        
        # Bordure dorée en haut du bandeau
        pygame.draw.line(self.screen, COLOR_BORDER_GOLD, 
                        (0, bottom_y + 2), 
                        (self.width, bottom_y + 2), 2)

    def draw_right_panel(self, content_type="empty", **kwargs):
        """Dessine le bandeau droit pour les réponses du miroir."""
        right_rect = self.get_right_panel_rect()
        panel_surface = pygame.Surface(right_rect.size, pygame.SRCALPHA)
        
        # Dégradé subtil pour le bandeau droit
        for i in range(self.right_panel_width):
            alpha = max(160, 220 - i // 3)  # Dégradé de transparence de gauche à droite
            color = (30, 25, 40, min(255, alpha))
            line_surface = pygame.Surface((1, right_rect.height), pygame.SRCALPHA)
            line_surface.fill(color)
            panel_surface.blit(line_surface, (i, 0))
        
        self.screen.blit(panel_surface, right_rect.topleft)
        
        # Bordure dorée à gauche du bandeau
        pygame.draw.line(self.screen, COLOR_BORDER_GOLD, 
                        (right_rect.left + 2, right_rect.top), 
                        (right_rect.left + 2, right_rect.bottom), 3)
        
        # Dessiner le contenu selon le type
        if content_type == "mirror_questions":
            self._draw_mirror_panel_content(right_rect, **kwargs)
        elif content_type == "empty":
            self._draw_empty_mirror_panel(right_rect)

    def get_bottom_panel_rect(self):
        """Retourne le rectangle du bandeau inférieur pour positionner les éléments."""
        bottom_y = self.height - self.bottom_panel_height
        return pygame.Rect(0, bottom_y, self.width, self.bottom_panel_height)

    def get_central_zone_rect(self):
        """Retourne le rectangle de la zone centrale (à gauche)."""
        return pygame.Rect(0, self.central_zone_y, self.central_zone_width, self.central_zone_height)
    
    def get_right_panel_rect(self):
        """Retourne le rectangle du bandeau droit pour le miroir."""
        return pygame.Rect(self.central_zone_width, self.top_panel_height, 
                          self.right_panel_width, self.central_zone_height)

    def draw_text(self, text, rect, font_key='m', color=COLOR_WHITE, h_align='left', v_align='top', wrap_width=0, shadow_color=None, shadow_offset=(2,2)):
        font = self.fonts[font_key]
        
        # Normaliser les sauts de ligne pour s'assurer que seul \\n est utilisé
        # Cela aide à gérer les cas où le texte pourrait provenir de sources avec \r\n ou \r.
        normalized_text = text.replace('\\r\\n', '\\n').replace('\\r', '\\n')
        original_lines = normalized_text.split('\\n')
        
        processed_lines_for_render = []
        if wrap_width > 0:
            for segment in original_lines:
                if segment == "":
                    # Conserve les sauts de ligne intentionnels (lignes vides)
                    processed_lines_for_render.append("")
                else:
                    # Applique textwrap aux segments non vides.
                    # break_long_words et break_on_hyphens sont True par défaut, mais explicitons-les.
                    wrapped_sub_segments = textwrap.wrap(segment,
                                                         width=wrap_width,
                                                         replace_whitespace=False, # Important pour ne pas modifier les espaces intentionnels
                                                         drop_whitespace=False,    # Important pour préserver les lignes composées uniquement d'espaces (si voulu)
                                                         break_long_words=True,
                                                         break_on_hyphens=True)
                    processed_lines_for_render.extend(wrapped_sub_segments)
        else:
            # Si pas de wrapping, utiliser les segments tels quels (après normalisation et split)
            processed_lines_for_render = original_lines

        y = rect.top
        # Gestion de l'alignement vertical pour le bloc de texte entier
        if v_align == 'center':
            total_text_height = len(processed_lines_for_render) * font.get_linesize()
            y = rect.top + (rect.height - total_text_height) // 2
        elif v_align == 'bottom':
            total_text_height = len(processed_lines_for_render) * font.get_linesize()
            y = rect.bottom - total_text_height
        # Si v_align est 'top' (ou par défaut), y reste rect.top

        for line_text in processed_lines_for_render:
            # Dessiner l'ombre d'abord si spécifié
            if shadow_color:
                shadow_surface = font.render(line_text, True, shadow_color)
                shadow_pos_x = 0
                shadow_pos_y = 0

                # Calcul de la position de l'ombre en fonction de l'alignement horizontal
                if h_align == 'center': 
                    shadow_pos_x = rect.centerx - shadow_surface.get_width() // 2 + shadow_offset[0]
                elif h_align == 'right': 
                    shadow_pos_x = rect.right - shadow_surface.get_width() + shadow_offset[0]
                else: # 'left' ou par défaut
                    shadow_pos_x = rect.left + shadow_offset[0]
                shadow_pos_y = y + shadow_offset[1]
                self.screen.blit(shadow_surface, (shadow_pos_x, shadow_pos_y))

            # Dessiner le texte principal
            text_surface = font.render(line_text, True, color)
            text_render_rect = text_surface.get_rect()
            
            # Alignement horizontal de chaque ligne
            if h_align == 'center': 
                text_render_rect.centerx = rect.centerx
            elif h_align == 'right': 
                text_render_rect.right = rect.right
            else: # 'left' ou par défaut
                text_render_rect.left = rect.left
            
            # Position verticale de la ligne actuelle
            text_render_rect.top = y
            
            self.screen.blit(text_surface, text_render_rect)
            y += font.get_linesize() # Déplacer y pour la prochaine ligne

    def draw_golden_border(self, rect, border_width=3):
        """Dessine une bordure dorée autour d'un rectangle."""
        # Bordure extérieure en or foncé
        pygame.draw.rect(self.screen, COLOR_BORDER_GOLD, rect, border_width)
        # Bordure intérieure en or clair pour l'effet de relief
        inner_rect = rect.inflate(-border_width*2, -border_width*2)
        pygame.draw.rect(self.screen, COLOR_BORDER_GOLD_LIGHT, inner_rect, 1)

    def draw_title_with_shadow(self, text, rect, font_key='title_l', text_color=COLOR_TEXT_HIGHLIGHT, 
                              shadow_color=COLOR_SHADOW_DARK, shadow_offset=(3, 3), h_align='center'):
        """Dessine un titre avec une ombre portée prononcée."""
        font = self.fonts[font_key]
        
        # Dessiner l'ombre
        shadow_surface = font.render(text, True, shadow_color[:3])  # Ignorer alpha pour render
        shadow_rect = shadow_surface.get_rect()
        
        if h_align == 'center':
            shadow_rect.centerx = rect.centerx + shadow_offset[0]
        elif h_align == 'right':
            shadow_rect.right = rect.right + shadow_offset[0]
        else:
            shadow_rect.left = rect.left + shadow_offset[0]
        
        shadow_rect.centery = rect.centery + shadow_offset[1]
        
        # Appliquer la transparence à l'ombre si nécessaire
        if len(shadow_color) > 3:
            shadow_surface.set_alpha(shadow_color[3])
        
        self.screen.blit(shadow_surface, shadow_rect)
        
        # Dessiner le texte principal
        text_surface = font.render(text, True, text_color)
        text_rect = text_surface.get_rect()
        
        if h_align == 'center':
            text_rect.centerx = rect.centerx
        elif h_align == 'right':
            text_rect.right = rect.right
        else:
            text_rect.left = rect.left
        
        text_rect.centery = rect.centery
        self.screen.blit(text_surface, text_rect)

    def create_panel_with_golden_border(self, rect, bg_color=COLOR_PANEL_BG, border_width=3):
        """Crée un panneau avec fond et bordure dorée."""
        # Fond du panneau
        panel_surface = pygame.Surface(rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel_surface, bg_color, panel_surface.get_rect(), border_radius=10)
        self.screen.blit(panel_surface, rect.topleft)
        
        # Bordure dorée
        self.draw_golden_border(rect, border_width)

    def start_fade_in(self, element_id, duration=None):
        """Démarre une animation de fade-in pour un élément."""
        if duration is None:
            duration = self.fade_duration
        
        self.fade_animations[element_id] = {
            'start_time': pygame.time.get_ticks(),
            'duration': duration,
            'target_alpha': 255
        }

    def get_fade_alpha(self, element_id):
        """Calcule l'alpha actuel d'un élément en fade-in."""
        if element_id not in self.fade_animations:
            return 255  # Pas d'animation, alpha complet
        
        anim = self.fade_animations[element_id]
        current_time = pygame.time.get_ticks()
        elapsed = current_time - anim['start_time']
        
        if elapsed >= anim['duration']:
            # Animation terminée
            del self.fade_animations[element_id]
            return anim['target_alpha']
        
        # Calcul de l'interpolation
        progress = elapsed / anim['duration']
        return int(anim['target_alpha'] * progress)

    def draw_text_with_fade(self, text, rect, font_key, color, element_id, h_align='left', v_align='top', **kwargs):
        """Dessine du texte avec effet de fade-in."""
        alpha = self.get_fade_alpha(element_id)
        if alpha < 255:
            # Créer une couleur avec alpha réduit mais garder la fonction draw_text normale
            if len(color) >= 3:
                fade_color = (color[0], color[1], color[2])  # Garder RGB seulement
            else:
                fade_color = color
            
            # Utiliser la fonction draw_text normale mais avec une surface temporaire
            temp_surface = pygame.Surface(rect.size, pygame.SRCALPHA)
            temp_screen = self.screen
            self.screen = temp_surface  # Temporairement rediriger vers la surface
            
            # Ajuster le rect pour la surface temporaire
            temp_rect = pygame.Rect(0, 0, rect.width, rect.height)
            
            try:
                self.draw_text(text, temp_rect, font_key, fade_color, h_align, v_align, **kwargs)
                temp_surface.set_alpha(alpha)
                temp_screen.blit(temp_surface, rect.topleft)
            finally:
                self.screen = temp_screen  # Restaurer l'écran original
        else:
            # Alpha complet, dessiner normalement
            self.draw_text(text, rect, font_key, color, h_align, v_align, **kwargs)

    def draw_indicators_in_top_panel(self, indicators: dict, previous_indicators: dict = None):
        """Dessine les indicateurs dans le bandeau supérieur."""
        panel_height = self.top_panel_height - 10  # Laisser un peu de marge
        
        num_indicators = len(indicators)
        section_width = self.width // num_indicators
        icon_spacing = 5
        label_icon_spacing = 15

        # Déterminer si de nouvelles animations doivent être générées
        can_generate_new_animations_for_this_set = False
        current_previous_indicators_id = id(previous_indicators) if previous_indicators is not None else None

        if previous_indicators is not None:
            if current_previous_indicators_id != self.last_seen_previous_indicators_id:
                self.active_indicator_animations.clear()
                self.last_seen_previous_indicators_id = current_previous_indicators_id
                can_generate_new_animations_for_this_set = True
        else:
            if self.last_seen_previous_indicators_id is not None:
                 self.active_indicator_animations.clear()
            self.last_seen_previous_indicators_id = None

        for i, (name, value) in enumerate(indicators.items()):
            section_x_start = i * section_width
            
            display_name = name.capitalize()
            if name == 'sante': display_name = "Santé"
            elif name == 'renommee': display_name = "Renommée"
            display_name += " :"

            # Police plus petite pour le bandeau
            font_size = 'interface_m'
            
            label_surface = self.fonts[font_size].render(display_name, True, COLOR_TEXT_PRIMARY)
            label_width = label_surface.get_width()
            total_icons_width = (ICON_SIZE[0] * MAX_INDICATORS) + (icon_spacing * (MAX_INDICATORS - 1))
            combined_width = label_width + label_icon_spacing + total_icons_width
            start_x_block = section_x_start + (section_width - combined_width) // 2
            
            label_rect = pygame.Rect(start_x_block, 5, label_width, panel_height)
            self.draw_text(display_name, label_rect, font_size, COLOR_TEXT_PRIMARY, 
                           h_align='left', v_align='center', 
                           shadow_color=(0, 0, 0, 180), shadow_offset=(2, 2))

            icon_start_x = start_x_block + label_width + label_icon_spacing
            icon_y_pos = (panel_height - ICON_SIZE[1]) // 2 + 5

            icon_img_color = self.icons.get(name)
            icon_img_gray = None
            if icon_img_color:
                icon_img_gray = icon_img_color.copy()
                icon_img_gray.fill((100, 100, 100, 200), special_flags=pygame.BLEND_RGBA_MULT)

            if icon_img_color and icon_img_gray:
                for j in range(MAX_INDICATORS):
                    current_icon_x = icon_start_x + j * (ICON_SIZE[0] + icon_spacing)
                    
                    # Dessiner l'icône grise puis colorée si nécessaire
                    self.screen.blit(icon_img_gray, (current_icon_x, icon_y_pos))
                    if j < value:
                        self.screen.blit(icon_img_color, (current_icon_x, icon_y_pos))

                    # Surlignage pour perte/gain avec bordure colorée plus visible
                    if previous_indicators and name in previous_indicators:
                        prev_val = previous_indicators[name]
                        if prev_val > value and j >= value and j < prev_val:
                            # Bordure rouge pour les pertes
                            pygame.draw.rect(self.screen, COLOR_ANIM_LOSS, 
                                           (current_icon_x-2, icon_y_pos-2, ICON_SIZE[0]+4, ICON_SIZE[1]+4), 3)
                        elif prev_val < value and j >= prev_val and j < value:
                            # Bordure verte pour les gains
                            pygame.draw.rect(self.screen, COLOR_ANIM_GAIN, 
                                           (current_icon_x-2, icon_y_pos-2, ICON_SIZE[0]+4, ICON_SIZE[1]+4), 3)
            
            # Créer une animation si applicable
            if previous_indicators and name in previous_indicators and can_generate_new_animations_for_this_set:
                current_value_anim = value
                previous_value_anim = previous_indicators[name]
                if current_value_anim != previous_value_anim:
                    change = current_value_anim - previous_value_anim
                    anim_text_str = f"+{change}" if change > 0 else f"{change}"
                    anim_color = COLOR_ANIM_GAIN if change > 0 else COLOR_ANIM_LOSS
                    
                    anim_center_x = icon_start_x + (total_icons_width / 2)
                    anim_initial_y = icon_y_pos - (ICON_SIZE[1] / 3)

                    new_anim = {
                        "text": anim_text_str,
                        "color": anim_color,
                        "font_key": self.animation_font_key,
                        "start_time": pygame.time.get_ticks(),
                        "current_x": anim_center_x,
                        "initial_y": anim_initial_y,
                        "current_y": anim_initial_y,
                        "alpha": 0,
                        "indicator_name": name 
                    }
                    self.active_indicator_animations.append(new_anim)

        # Mettre à jour et dessiner les animations actives
        current_tick = pygame.time.get_ticks()
        remaining_animations = []
        for anim in self.active_indicator_animations:
            elapsed_time = current_tick - anim["start_time"]
            
            if elapsed_time < self.animation_duration:
                progress = elapsed_time / self.animation_duration
                
                anim["current_y"] = anim["initial_y"] - (progress * ICON_SIZE[1] * 0.75)

                if progress < 0.15:
                    anim["alpha"] = int(255 * (progress / 0.15))
                elif progress > 0.7:
                    anim["alpha"] = int(255 * (1 - ((progress - 0.7) / 0.3)))
                else:
                    anim["alpha"] = 255
                anim["alpha"] = max(0, min(255, anim["alpha"]))

                font_to_use = self.fonts[anim["font_key"]]
                base_color = pygame.Color(anim["color"][0], anim["color"][1], anim["color"][2])
                
                try:
                    text_surface = font_to_use.render(anim["text"], True, base_color)
                    text_surface.set_alpha(int(anim["alpha"]))
                    text_rect = text_surface.get_rect(center=(int(anim["current_x"]), int(anim["current_y"])))
                    self.screen.blit(text_surface, text_rect)
                except Exception as e:
                    print(f"Erreur de rendu animation texte: {e}")
                
                remaining_animations.append(anim)
        self.active_indicator_animations = remaining_animations


    def draw_indicators(self, indicators: dict, previous_indicators: dict = None):
        """Dessine les trois indicateurs dans un panneau d'en-tête.
        Peut afficher les changements si previous_indicators est fourni
        et déclencher des animations textuelles pour les gains/pertes.
        """
        panel_height = 80
        panel_rect = pygame.Rect(0, 0, self.width, panel_height)
        
        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel_surface, COLOR_PANEL_BG, panel_surface.get_rect())
        self.screen.blit(panel_surface, panel_rect.topleft)

        num_indicators = len(indicators)
        section_width = self.width // num_indicators
        icon_spacing = 5
        label_icon_spacing = 15

        # Déterminer si de nouvelles animations doivent être générées
        can_generate_new_animations_for_this_set = False
        current_previous_indicators_id = id(previous_indicators) if previous_indicators is not None else None

        if previous_indicators is not None:
            if current_previous_indicators_id != self.last_seen_previous_indicators_id:
                self.active_indicator_animations.clear() # Effacer les anciennes animations
                self.last_seen_previous_indicators_id = current_previous_indicators_id
                can_generate_new_animations_for_this_set = True
            # else: previous_indicators is the same object, don't regenerate, can_generate_new_animations_for_this_set remains False
        else: # No previous_indicators
            if self.last_seen_previous_indicators_id is not None: # It was just removed
                 self.active_indicator_animations.clear() # Clear animations if previous_indicators becomes None
            self.last_seen_previous_indicators_id = None
            # can_generate_new_animations_for_this_set remains False

        for i, (name, value) in enumerate(indicators.items()):
            section_x_start = i * section_width
            
            display_name = name.capitalize()
            if name == 'sante': display_name = "Santé"
            elif name == 'renommee': display_name = "Renommée"
            display_name += " :"

            # Utiliser la police interface moderne en mode projection
            from config import PROJECTION_MODE
            font_size = 'interface_l' if PROJECTION_MODE else 'interface_s'
            
            label_surface = self.fonts[font_size].render(display_name, True, COLOR_TEXT_PRIMARY)
            label_width = label_surface.get_width()
            total_icons_width = (ICON_SIZE[0] * MAX_INDICATORS) + (icon_spacing * (MAX_INDICATORS - 1))
            combined_width = label_width + label_icon_spacing + total_icons_width
            start_x_block = section_x_start + (section_width - combined_width) // 2
            
            label_rect = pygame.Rect(start_x_block, 0, label_width, panel_height)
            self.draw_text(display_name, label_rect, font_size, COLOR_TEXT_PRIMARY, 
                           h_align='left', v_align='center', 
                           shadow_color=COLOR_BLACK, shadow_offset=(1,1))

            icon_start_x = start_x_block + label_width + label_icon_spacing
            icon_y_pos = (panel_height - ICON_SIZE[1]) // 2

            icon_img_color = self.icons.get(name)
            icon_img_gray = None
            if icon_img_color:
                icon_img_gray = icon_img_color.copy()
                icon_img_gray.fill((100, 100, 100, 200), special_flags=pygame.BLEND_RGBA_MULT)

            if icon_img_color and icon_img_gray:
                for j in range(MAX_INDICATORS):
                    current_icon_x = icon_start_x + j * (ICON_SIZE[0] + icon_spacing)
                    self.screen.blit(icon_img_gray, (current_icon_x, icon_y_pos))
                    if j < value:
                        self.screen.blit(icon_img_color, (current_icon_x, icon_y_pos))

                    # Surlignage pour perte/gain (existant)
                    if previous_indicators and name in previous_indicators:
                        prev_val = previous_indicators[name]
                        if prev_val > value and j >= value and j < prev_val: # Perte
                            loss_indicator_surface = pygame.Surface(ICON_SIZE, pygame.SRCALPHA)
                            loss_indicator_surface.fill((255, 0, 0, 100))
                            self.screen.blit(loss_indicator_surface, (current_icon_x, icon_y_pos))
                        elif prev_val < value and j >= prev_val and j < value: # Gain
                            gain_indicator_surface = pygame.Surface(ICON_SIZE, pygame.SRCALPHA)
                            gain_indicator_surface.fill((0, 255, 0, 100))
                            self.screen.blit(gain_indicator_surface, (current_icon_x, icon_y_pos))
            
            # Créer une animation si applicable et si c'est une nouvelle série de changements
            if previous_indicators and name in previous_indicators and can_generate_new_animations_for_this_set:
                current_value_anim = value
                previous_value_anim = previous_indicators[name]
                if current_value_anim != previous_value_anim:
                    change = current_value_anim - previous_value_anim
                    anim_text_str = f"+{change}" if change > 0 else f"{change}"
                    anim_color = COLOR_ANIM_GAIN if change > 0 else COLOR_ANIM_LOSS
                    
                    # Positionner l'animation au-dessus du centre du groupe d'icônes de cet indicateur
                    anim_center_x = icon_start_x + (total_icons_width / 2)
                    anim_initial_y = icon_y_pos - (ICON_SIZE[1] / 3) # Un peu au-dessus des icônes

                    new_anim = {
                        "text": anim_text_str,
                        "color": anim_color,
                        "font_key": self.animation_font_key,
                        "start_time": pygame.time.get_ticks(),
                        "current_x": anim_center_x,
                        "initial_y": anim_initial_y,
                        "current_y": anim_initial_y,
                        "alpha": 0, # Commencer invisible pour le fade-in
                        "indicator_name": name 
                    }
                    self.active_indicator_animations.append(new_anim)

        # Mettre à jour et dessiner les animations actives
        current_tick = pygame.time.get_ticks()
        remaining_animations = []
        for anim in self.active_indicator_animations:
            elapsed_time = current_tick - anim["start_time"]
            
            if elapsed_time < self.animation_duration:
                progress = elapsed_time / self.animation_duration
                
                # Mouvement vertical ascendant
                anim["current_y"] = anim["initial_y"] - (progress * ICON_SIZE[1] * 0.75) # Flotte vers le haut (0.75 hauteur d'icône)

                # Effet de fondu (fade-in rapide, puis fade-out)
                if progress < 0.15: # Fade-in sur les premiers 15%
                    anim["alpha"] = int(255 * (progress / 0.15))
                elif progress > 0.7: # Fade-out sur les derniers 30%
                    anim["alpha"] = int(255 * (1 - ((progress - 0.7) / 0.3)))
                else: # Pleinement visible
                    anim["alpha"] = 255
                anim["alpha"] = max(0, min(255, anim["alpha"]))

                font_to_use = self.fonts[anim["font_key"]]
                # S'assurer que la couleur de base n'a pas d'alpha pour font.render
                base_color = pygame.Color(anim["color"][0], anim["color"][1], anim["color"][2])
                
                try:
                    text_surface = font_to_use.render(anim["text"], True, base_color)
                    text_surface.set_alpha(int(anim["alpha"])) # Appliquer l'alpha calculé
                    text_rect = text_surface.get_rect(center=(int(anim["current_x"]), int(anim["current_y"])))
                    self.screen.blit(text_surface, text_rect)
                except Exception as e:
                    print(f"Erreur de rendu animation texte: {e}")
                
                remaining_animations.append(anim)
        self.active_indicator_animations = remaining_animations
    

    def draw_input_box(self, text: str, prompt: str, team_name: str, active: bool, cursor_pos: int = None):
        """Dessine la zone de saisie dans le bandeau inférieur."""
        # Utiliser le bandeau inférieur pour la zone de saisie
        bottom_panel = self.get_bottom_panel_rect()
        margin = 12  # Réduit de 15 à 12 pour s'adapter à la hauteur réduite
        box_rect = pygame.Rect(margin, bottom_panel.top + margin, 
                              self.width - 2 * margin, self.bottom_panel_height - 2 * margin)

        # Fond avec bordure dorée si actif, sinon bordure normale
        pygame.draw.rect(self.screen, COLOR_TEXT_INPUT_BG, box_rect, border_radius=5)
        if active:
            self.draw_golden_border(box_rect, 2)
        else:
            pygame.draw.rect(self.screen, COLOR_TEXT_INPUT_BORDER, box_rect, 2, border_radius=5)

        # Prompt et nom de l'équipe avec position ajustée
        team_prompt = f"{team_name} : {prompt}"
        self.draw_text(team_prompt, box_rect.move(12, 10), 'm', COLOR_TEXT_SECONDARY)

        # Texte saisi avec curseur à la bonne position
        if active and int(pygame.time.get_ticks() / 600) % 2 == 0:
            if cursor_pos is not None and cursor_pos <= len(text):
                display_text = text[:cursor_pos] + "|" + text[cursor_pos:]
            else:
                display_text = text + "|"
        else:
            display_text = text
            
        # Zone de texte ajustée pour la nouvelle hauteur
        text_y_offset = 38  # Réduit de 45 à 38
        self.draw_text(display_text, box_rect.move(12, text_y_offset), 'input', COLOR_TEXT_PRIMARY, wrap_width=96)

        # Compteur de caractères ajusté
        char_count = f"{len(text)}/{TWEET_LENGTH}"
        count_rect = pygame.Rect(0, 0, 100, 25)
        count_rect.bottomright = box_rect.bottomright
        self.draw_text(char_count, count_rect.move(-12, -8), 's', COLOR_TEXT_SECONDARY, h_align='right')

    def draw_mirror_question_input(self, question_text: str, question_number: int, total_questions: int, 
                                  current_turn: int, active: bool = True, cursor_pos: int = None):
        """Dessine la zone de saisie pour une question au miroir dans le bandeau inférieur."""
        bottom_panel = self.get_bottom_panel_rect()
        margin = 8
        box_rect = pygame.Rect(margin, bottom_panel.top + margin, 
                              self.width - 2 * margin, self.bottom_panel_height - 2 * margin)

        # Fond avec bordure dorée mystique
        pygame.draw.rect(self.screen, (25, 15, 35), box_rect, border_radius=8)  # Fond plus sombre
        self.draw_golden_border(box_rect, 3)

        # En-tête avec infos sur la question - plus compact
        header_text = f"Tour {current_turn} - Question {question_number}/{total_questions} pour le Miroir de Merlin"
        header_rect = pygame.Rect(box_rect.left + 12, box_rect.top + 5, box_rect.width - 24, 20)
        self.draw_text(header_text, header_rect, 'm', COLOR_TEXT_HIGHLIGHT, h_align='center')

        # Zone de saisie - ajustée pour la nouvelle hauteur
        input_y = header_rect.bottom + 4
        input_height = box_rect.height - (input_y - box_rect.top) - 35  # Plus d'espace pour instructions sur 2 lignes
        input_rect = pygame.Rect(box_rect.left + 12, input_y, box_rect.width - 24, input_height)

        # Prompt plus compact
        prompt_rect = pygame.Rect(input_rect.left, input_rect.top, input_rect.width, 12)
        self.draw_text("Votre question :", prompt_rect, 's', COLOR_TEXT_SECONDARY)

        # Texte avec curseur - zone ajustée
        text_y = prompt_rect.bottom + 2
        text_rect = pygame.Rect(input_rect.left, text_y, input_rect.width, input_rect.height - 14)
        
        display_text = question_text
        if active and int(pygame.time.get_ticks() / 600) % 2 == 0:
            if cursor_pos is not None and cursor_pos <= len(question_text):
                display_text = question_text[:cursor_pos] + "|" + question_text[cursor_pos:]
            else:
                display_text = question_text + "|"

        self.draw_text(display_text, text_rect, 'input', COLOR_TEXT_PRIMARY, wrap_width=80)

        # Instructions en bas - ajustées pour ne pas déborder
        if question_number >= total_questions:
            instructions = "ENTRÉE : Envoyer au Miroir\nÉCHAP : Retour menu"
        else:
            instructions = "ENTRÉE : Question suivante\nÉCHAP : Retour menu"
        
        instr_rect = pygame.Rect(box_rect.left + 10, box_rect.bottom - 32, box_rect.width - 20, 30)
        self.draw_text(instructions, instr_rect, 's', COLOR_TEXT_SECONDARY, h_align='center')

    def draw_message_panel(self, title: str, text: str, fullscreen_center=False):
        """Affiche un panneau de message dans la zone centrale avec bordures dorées et ombres."""
        if fullscreen_center:
            # Centré sur tout l'écran (pour les instructions par exemple)
            screen_rect = self.screen.get_rect()
            panel_rect = pygame.Rect(0, 0, screen_rect.width * 0.6, screen_rect.height * 0.7)
            panel_rect.center = screen_rect.center
        else:
            # Zone centrale habituelle (à gauche)
            central_zone = self.get_central_zone_rect()
            panel_rect = pygame.Rect(0, 0, central_zone.width * 0.9, central_zone.height * 0.8)
            panel_rect.centerx = central_zone.centerx
            panel_rect.centery = central_zone.centery

        # Panneau avec bordure dorée
        self.create_panel_with_golden_border(panel_rect)
        
        # Titre avec ombre portée
        title_rect = panel_rect.inflate(-40, -40).copy()
        title_rect.height = 60  # Hauteur fixe pour le titre
        self.draw_title_with_shadow(title, title_rect, 'title_l', COLOR_TEXT_HIGHLIGHT)
        
        # Texte normal
        text_rect = title_rect.copy()
        text_rect.y = title_rect.bottom + 30
        text_rect.height = panel_rect.bottom - text_rect.y - 40
        self.draw_text(text, text_rect, 'm', COLOR_TEXT_PRIMARY, h_align='center', wrap_width=90)

    def draw_message_panel_with_indicators(self, title: str, text: str, current_indicators: dict, previous_indicators: dict = None):
        """Affiche un panneau de message avec les changements d'indicateurs intégrés."""
        # Zone centrale habituelle (à gauche)
        central_zone = self.get_central_zone_rect()
        panel_rect = pygame.Rect(0, 0, central_zone.width * 0.9, central_zone.height * 0.8)
        panel_rect.centerx = central_zone.centerx
        panel_rect.centery = central_zone.centery

        # Panneau avec bordure dorée
        self.create_panel_with_golden_border(panel_rect)
        
        # Titre avec ombre portée
        title_rect = panel_rect.inflate(-40, -40).copy()
        title_rect.height = 60  # Hauteur fixe pour le titre
        self.draw_title_with_shadow(title, title_rect, 'title_l', COLOR_TEXT_HIGHLIGHT)
        
        # Texte normal
        text_rect = title_rect.copy()
        text_rect.y = title_rect.bottom + 20
        text_rect.height = 120  # Réserver de l'espace pour les indicateurs
        self.draw_text(text, text_rect, 'm', COLOR_TEXT_PRIMARY, h_align='center', wrap_width=90)
        
        # Section des changements d'indicateurs
        if previous_indicators:
            indicator_rect = text_rect.copy()
            indicator_rect.y = text_rect.bottom + 20
            indicator_rect.height = panel_rect.bottom - indicator_rect.y - 40
            
            # Titre de la section des changements
            changes_title_rect = indicator_rect.copy()
            changes_title_rect.height = 25
            self.draw_text("Changements d'indicateurs :", changes_title_rect, 'bold_m', COLOR_TEXT_HIGHLIGHT, h_align='center')
            
            # Afficher les changements
            changes_rect = changes_title_rect.copy()
            changes_rect.y = changes_title_rect.bottom + 10
            changes_rect.height = indicator_rect.bottom - changes_rect.y
            
            # Dessiner les changements ligne par ligne avec les bonnes couleurs
            y_offset = 0
            line_height = 25
            has_changes = False
            
            for key, current_value in current_indicators.items():
                if key in previous_indicators:
                    previous_value = previous_indicators[key]
                    change = current_value - previous_value
                    if change != 0:
                        has_changes = True
                        symbol = "+" if change > 0 else ""
                        change_color = (0, 255, 0) if change > 0 else (255, 0, 0)  # Vert ou rouge
                        
                        # Dessiner le nom de l'indicateur
                        name_rect = pygame.Rect(changes_rect.left, changes_rect.top + y_offset, 
                                              changes_rect.width // 2, line_height)
                        self.draw_text(f"{key}:", name_rect, 's', COLOR_TEXT_PRIMARY, h_align='left')
                        
                        # Dessiner le changement coloré
                        change_rect = pygame.Rect(changes_rect.left + changes_rect.width // 2, 
                                                changes_rect.top + y_offset, 
                                                changes_rect.width // 2, line_height)
                        self.draw_text(f"{symbol}{change}", change_rect, 's', change_color, h_align='center')
                        
                        y_offset += line_height
            
            if not has_changes:
                self.draw_text("Aucun changement d'indicateurs", changes_rect, 'm', COLOR_TEXT_SECONDARY, h_align='center')

    def draw_message_panel_two_columns(self, title: str, left_text: str, right_text: str):
        """Affiche un panneau central en deux colonnes avec bordures dorées."""
        # Taille et position du panneau
        panel_rect = pygame.Rect(0, 0, self.width * 0.8, self.height * 0.6)
        panel_rect.center = self.screen.get_rect().center

        # Panneau avec bordure dorée
        self.create_panel_with_golden_border(panel_rect)

        # Titre avec ombre portée
        title_rect = pygame.Rect(
            panel_rect.left + 20,
            panel_rect.top + 20,
            panel_rect.width - 40,
            60
        )
        self.draw_title_with_shadow(title, title_rect, 'title_l', COLOR_TEXT_HIGHLIGHT)

        # Zone de contenu en dessous du titre
        content_top = title_rect.bottom + 10
        content_height = panel_rect.bottom - content_top - 20
        content_rect = pygame.Rect(
            panel_rect.left + 20,
            content_top,
            panel_rect.width - 40,
            content_height
        )

        # Deux colonnes côte à côte
        gap = 20
        column_width = (content_rect.width - gap) / 2
        left_rect = pygame.Rect(content_rect.left, content_rect.top, column_width, content_rect.height)
        right_rect = pygame.Rect(
            content_rect.left + column_width + gap,
            content_rect.top,
            column_width,
            content_rect.height
        )

        # Système de wrapping simplifié et robuste
        import textwrap
        import re
        
        def clean_text_encoding(text):
            """Nettoie le texte des problèmes d'encodage."""
            if not isinstance(text, str):
                text = str(text)
            # Supprime les caractères problématiques
            text = text.replace('\ufffd', '?')  # Remplace par ?
            text = text.replace('\x00', ' ')    # Caractère null
            text = text.replace('\r\n', '\n')   # Normalise les retours à la ligne
            text = text.replace('\r', '\n')     
            # Normalise les espaces multiples
            text = re.sub(r' +', ' ', text)
            return text.strip()
        
        # Nettoyage préalable des textes
        left_text = clean_text_encoding(left_text)
        right_text = clean_text_encoding(right_text)
        
        # Largeur conservative en caractères (beaucoup plus sûr)
        left_wrap_width = 80   # Largeur fixe conservative pour colonne gauche
        right_wrap_width = 80  # Largeur fixe conservative pour colonne droite
        
        # Wrapping ligne par ligne en préservant les sauts de ligne intentionnels
        def wrap_preserving_newlines(text, width):
            lines = []
            for paragraph in text.split('\n'):
                if paragraph.strip() == '':
                    lines.append('')
                else:
                    wrapped = textwrap.wrap(
                        paragraph, 
                        width=width,
                        break_long_words=True,
                        break_on_hyphens=True,
                        expand_tabs=False
                    )
                    if wrapped:
                        lines.extend(wrapped)
                    else:
                        lines.append('')
            return lines
        
        # Application du wrapping
        left_lines = wrap_preserving_newlines(left_text, left_wrap_width)
        right_lines = wrap_preserving_newlines(right_text, right_wrap_width)
        
        rendered_left = '\n'.join(left_lines)
        rendered_right = '\n'.join(right_lines)

        # Dessin du texte déjà pré-wrappé dans chaque colonne sans wrapping supplémentaire
        self.draw_text(rendered_left, left_rect, 'm', COLOR_TEXT_PRIMARY, wrap_width=0, h_align='left', v_align='top')
        self.draw_text(rendered_right, right_rect, 'm', COLOR_TEXT_PRIMARY, wrap_width=0, h_align='left', v_align='top')

    def draw_conclave_question_box(self, questions: list[str], current_question_idx: int, active_input: bool):
        """Dessine les boîtes de saisie pour les questions du Conclave."""
        box_width = self.width * 0.8
        box_height_total = 320
        
        start_x = (self.width - box_width) / 2
        # Centrer verticalement le bloc de questions, un peu plus haut que le centre de l'écran
        start_y = self.height * 0.5 - box_height_total / 1.8 # Ajustement pour le centrage avec la nouvelle hauteur

        panel_rect = pygame.Rect(start_x, start_y, box_width, box_height_total)
        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel_surface, COLOR_PANEL_BG, panel_surface.get_rect(), border_radius=10)
        self.screen.blit(panel_surface, panel_rect.topleft)

        title_rect = panel_rect.inflate(-40, -box_height_total + 60) # Réduire la hauteur pour le titre
        self.draw_text("Le Miroir de Merlin attend vos questions, Érudits...", title_rect, 'm', COLOR_TEXT_HIGHLIGHT, h_align='center')

        input_area_height = 90 # Augmenté de 70 à 80
        spacing = 20
        input_field_width = box_width * 0.9
        input_field_start_x_offset = (box_width - input_field_width) / 2

        for i in range(1): # Une seule question
            question_text = questions[i]
            is_active_field = (i == current_question_idx and active_input)
            
            # Position de chaque champ de saisie de question
            field_y_offset = title_rect.height + 20 + i * (input_area_height + spacing)
            input_rect = pygame.Rect(panel_rect.left + input_field_start_x_offset, 
                                    panel_rect.top + field_y_offset, 
                                    input_field_width, 
                                    input_area_height)

            # Fond et bordure du champ de saisie
            pygame.draw.rect(self.screen, COLOR_TEXT_INPUT_BG, input_rect, border_radius=5)
            border_color = COLOR_TEXT_HIGHLIGHT if is_active_field else COLOR_TEXT_INPUT_BORDER
            pygame.draw.rect(self.screen, border_color, input_rect, 2, border_radius=5)

            # Label de la question
            label_text = f"Question au Miroir:"
            self.draw_text(label_text, input_rect.move(15, 10), 's', COLOR_TEXT_SECONDARY)

            # Texte saisi et curseur
            cursor = ""            
            if is_active_field and int(pygame.time.get_ticks() / 600) % 2 == 0:
                cursor = "|"
            
            # wrap_width doit être calculé en fonction de la largeur du champ de texte
            # La police 'input' a une taille FONT_SIZE_TEXT_INPUT. Une estimation grossière est largeur_pixels / (taille_police * 0.6)
            # Par exemple, si FONT_SIZE_TEXT_INPUT est 20, un caractère fait environ 12 pixels de large.
            # wrap_width pour draw_text est en nombre de caractères.
            # Estimons la largeur d'un caractère pour la police 'input'
            char_width_approx = self.fonts['input'].size("X")[0] 
            if char_width_approx == 0: char_width_approx = FONT_SIZE_TEXT_INPUT * 0.6 # Fallback
            
            text_render_area_width = input_field_width - 30 # 15px de marge de chaque côté
            wrap_chars = int(text_render_area_width / char_width_approx) if char_width_approx > 0 else 50

            self.draw_text(question_text + cursor, input_rect.move(15, 35), 'input', COLOR_TEXT_PRIMARY, wrap_width=wrap_chars)

        # Aide contextuelle en bas du panneau
        help_text_y = panel_rect.top + title_rect.height + 1 * (input_area_height + spacing) + 10
        help_rect = pygame.Rect(panel_rect.left, help_text_y, panel_rect.width, 30)

        help_message = ""
        if not active_input:
            help_message = "Appuyez sur ENTRÉE pour écrire la question au Miroir."
        elif active_input:
            help_message = "Écrivez votre question. ENTRÉE pour soumettre au Miroir."
        
        if help_message:
            self.draw_text(help_message, help_rect, 's', COLOR_TEXT_SECONDARY, h_align='center')

    def draw_table_ronde_question_box(self, questions: list[str], current_question_idx: int, active_input: bool, current_turn: int):
        """Dessine les boîtes de saisie pour les questions de la Table Ronde."""
        box_width = self.width * 0.8
        # Ajuster la hauteur selon le nombre de questions configuré
        box_height_total = 200 + NB_QUESTIONS_MIROIR * 110  # Base + espace par question
        
        start_x = (self.width - box_width) / 2
        start_y = self.height * 0.5 - box_height_total / 1.8

        panel_rect = pygame.Rect(start_x, start_y, box_width, box_height_total)
        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel_surface, COLOR_PANEL_BG, panel_surface.get_rect(), border_radius=10)
        self.screen.blit(panel_surface, panel_rect.topleft)

        title_text = f"Tour {current_turn} - Le Miroir de Merlin attend vos questions, Table Ronde..."
        title_rect = pygame.Rect(panel_rect.left + 20, panel_rect.top + 15, panel_rect.width - 40, 40)
        self.draw_text(title_text, title_rect, 'm', COLOR_TEXT_HIGHLIGHT, h_align='center')

        input_area_height = 90
        spacing = 20
        input_field_width = box_width * 0.9
        input_field_start_x_offset = (box_width - input_field_width) / 2

        for i in range(NB_QUESTIONS_MIROIR):  # Afficher le nombre de questions configuré
            question_text = questions[i] if i < len(questions) else ""
            is_active_field = (i == current_question_idx and active_input)
            
            field_y_offset = title_rect.height + 20 + i * (input_area_height + spacing)
            input_rect = pygame.Rect(panel_rect.left + input_field_start_x_offset, 
                                    panel_rect.top + field_y_offset, 
                                    input_field_width, 
                                    input_area_height)

            # Fond et bordure du champ de saisie
            pygame.draw.rect(self.screen, COLOR_TEXT_INPUT_BG, input_rect, border_radius=5)
            border_color = COLOR_TEXT_HIGHLIGHT if is_active_field else COLOR_TEXT_INPUT_BORDER
            pygame.draw.rect(self.screen, border_color, input_rect, 2, border_radius=5)

            # Label de la question
            label_text = f"Question {i+1} au Miroir:"
            self.draw_text(label_text, input_rect.move(15, 10), 's', COLOR_TEXT_SECONDARY)

            # Texte saisi et curseur
            cursor = ""            
            if is_active_field and int(pygame.time.get_ticks() / 600) % 2 == 0:
                cursor = "|"
            
            char_width_approx = self.fonts['input'].size("X")[0] 
            if char_width_approx == 0: char_width_approx = FONT_SIZE_TEXT_INPUT * 0.6
            
            text_render_area_width = input_field_width - 30
            wrap_chars = int(text_render_area_width / char_width_approx) if char_width_approx > 0 else 50

            self.draw_text(question_text + cursor, input_rect.move(15, 35), 'input', COLOR_TEXT_PRIMARY, wrap_width=wrap_chars)

        # Aide contextuelle
        help_text_y = panel_rect.top + title_rect.height + NB_QUESTIONS_MIROIR * (input_area_height + spacing) + 10
        help_rect = pygame.Rect(panel_rect.left, help_text_y, panel_rect.width, 30)

        help_message = ""
        if not active_input:
            help_message = "Appuyez sur ENTRÉE pour écrire la question au Miroir. TAB pour changer de question."
        elif active_input:
            help_message = f"Écrivez la question {current_question_idx + 1}. ENTRÉE pour soumettre, TAB pour question suivante."
        
        if help_message:
            self.draw_text(help_message, help_rect, 's', COLOR_TEXT_SECONDARY, h_align='center')

    # Anciennes méthodes draw_mirror_answers_panel et draw_mirror_answers_sidebar supprimées
    # Elles ont été remplacées par le nouveau système de panneau droit intégré
        panel_width = self.width * 0.85
        panel_height = self.height * 0.7
        panel_rect = pygame.Rect(0, 0, panel_width, panel_height)
        panel_rect.center = self.screen.get_rect().center

        # Panneau avec bordure dorée mystique
        self.create_panel_with_golden_border(panel_rect, border_width=4)

        # Titre mystique avec ombre dorée
        title_rect = pygame.Rect(panel_rect.left + 20, panel_rect.top + 20, panel_rect.width - 40, 60)
        self.draw_title_with_shadow(title, title_rect, 'title_l', COLOR_TEXT_HIGHLIGHT, 
                                   COLOR_SHADOW_GOLD, (2, 2))

        # Zone pour les colonnes (sous le titre)
        columns_area_top = panel_rect.top + 80
        columns_area_height = panel_rect.height - 100 # Espace pour titre et marge en bas
        
        # Calcul dynamique de la largeur des colonnes selon le nombre de questions
        nb_questions = NB_QUESTIONS_MIROIR
        column_spacing = 20
        total_spacing = (nb_questions - 1) * column_spacing + 40  # Espaces entre colonnes + marges
        column_width = (panel_rect.width - total_spacing) / nb_questions

        for i in range(NB_QUESTIONS_MIROIR):
            col_x = panel_rect.left + 20 + i * (column_width + column_spacing)
            col_rect = pygame.Rect(col_x, columns_area_top, column_width, columns_area_height)

            # Dessiner une bordure légère pour visualiser la colonne (optionnel)
            # pygame.draw.rect(self.screen, (50,50,50), col_rect, 1)

            # Vérification de sécurité pour éviter l'erreur d'index
            if i < len(questions) and questions[i]:
                question_text = f"Q{i+1}: {questions[i]}"
            else:
                question_text = f"Q{i+1}: (Pas de question)"
                
            answer_text = "Le Miroir est resté muet..."

            if i < len(answers) and answers[i]:
                result = answers[i]
                if isinstance(result, dict):
                    if "answer" in result:
                        answer_content = result['answer']
                        if isinstance(answer_content, str):
                            processed_answer_lines = []
                            for line in answer_content.splitlines():
                                processed_answer_lines.append(line.rstrip('\\'))
                            answer_text = '\n'.join(processed_answer_lines)
                    elif "error" in result:
                        answer_text = f"Erreur du Miroir: {result['error']}"
                else:
                    # Si ce n'est pas un dict, utiliser directement la valeur
                    answer_text = str(result)

            # Calculer l'espace disponible dynamiquement
            # Réserver 25% de l'espace pour les questions, 75% pour les réponses
            question_height = int(col_rect.height * 0.25)
            answer_start_y = col_rect.top + 10 + question_height + 20  # +20 pour espacement
            answer_height = col_rect.height - question_height - 40  # -40 pour marges totales
            
            # Afficher la question
            q_rect = pygame.Rect(col_rect.left + 10, col_rect.top + 10, col_rect.width - 20, question_height)
            self.draw_text(question_text, q_rect, 's', COLOR_TEXT_SECONDARY, wrap_width=int(col_rect.width / (self.fonts['s'].size("X")[0] or 10)), h_align='left')

            # Afficher la réponse
            ans_rect = pygame.Rect(col_rect.left + 10, answer_start_y, col_rect.width - 20, answer_height)
            # Effet d’instabilité subtile : léger jitter de position et de couleur
            jitter_x = random.randint(-1, 0)
            jitter_y = random.randint(-1, 0)
            # Variation de couleur autour de la couleur primaire du texte
            jitter_color = (
                min(255, max(0, COLOR_TEXT_PRIMARY[0] + random.randint(-15, 15))),
                min(255, max(0, COLOR_TEXT_PRIMARY[1] + random.randint(-15, 15))),
                min(255, max(0, COLOR_TEXT_PRIMARY[2] + random.randint(-15, 15)))
            )
            self.draw_text(answer_text,
                           ans_rect.move(jitter_x, jitter_y),
                           'm', jitter_color,
                           wrap_width=int(col_rect.width / (self.fonts['m'].size("X")[0] or 12)),
                           h_align='left')

        # Instruction en bas
        instruction_text = "Appuyez sur ENTRÉE pour que les autres Conseils délibèrent."
        instruction_rect = pygame.Rect(panel_rect.left, panel_rect.bottom - 40, panel_rect.width, 30)
        self.draw_text(instruction_text, instruction_rect, 's', COLOR_TEXT_SECONDARY, h_align='center')

    def draw_mirror_answers_sidebar(self, answers: list, questions: list[str]):
        """Affiche un panneau latéral compact avec les réponses du Miroir pour consultation rapide."""
        # Positionner sous la barre d'indicateurs
        indicator_panel_h = 80  # hauteur fixe de draw_indicators
        margin = 20
        sidebar_width = int(self.width * 0.28)
        sidebar_height = int(self.height * 0.65)  # Augmenté de 0.5 à 0.65 pour plus d'espace
        panel_x = self.width - sidebar_width - margin
        panel_y = indicator_panel_h + margin
        panel_rect = pygame.Rect(panel_x, panel_y, sidebar_width, sidebar_height)

        # Fond du panneau
        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel_surface, COLOR_PANEL_BG, panel_surface.get_rect(), border_radius=10)
        self.screen.blit(panel_surface, panel_rect.topleft)

        # Titre agrandi
        title_rect = pygame.Rect(panel_rect.left + 10, panel_rect.top + 10, panel_rect.width - 20, 50)
        self.draw_text("Réponses du Miroir", title_rect, 'title_l', COLOR_TEXT_HIGHLIGHT, h_align='center')

        # Affichage des questions et réponses avec wrapping adapté
        y_offset = title_rect.bottom + 15  # Augmenté de 10 à 15
        # Hauteur disponible pour Q/A
        legend_height = self.fonts['s'].get_linesize()
        spacing_between_blocks = 25  # Augmenté de 15 à 25 pour plus d'espacement
        available_h = panel_rect.height - (title_rect.height + 25) - (legend_height + 15) - spacing_between_blocks
        block_h = available_h // 2
        for i in range(2):
            question = questions[i] if i < len(questions) else ""
            result = answers[i] if i < len(answers) and answers[i] else {}
            answer = result.get('answer') or (result.get('error') and f"Erreur : {result['error']}") or "Le Miroir est resté muet..."

            # Calcul du wrapping
            wrap_q = max(20, (panel_rect.width - 30) // (self.fonts['s'].size("X")[0] or FONT_SIZE_SMALL))
            wrap_a = max(30, (panel_rect.width - 30) // (self.fonts['m'].size("X")[0] or FONT_SIZE_MEDIUM))

            # Bloc délimité
            block_rect = pygame.Rect(panel_rect.left + 15, y_offset, panel_rect.width - 30, block_h)
            # Question: 1/4 du bloc au lieu de 1/3 pour donner plus de place à la réponse
            q_h = block_h // 4
            q_rect = pygame.Rect(block_rect.left, block_rect.top, block_rect.width, q_h)
            self.draw_text(f"Q{i+1}: {question}", q_rect, 's', COLOR_TEXT_SECONDARY, wrap_width=wrap_q)
            # Réponse: reste du bloc avec plus d'espace
            ans_rect = pygame.Rect(block_rect.left, block_rect.top + q_h + 8, block_rect.width, block_h - q_h - 8)
            self.draw_text(answer, ans_rect, 'm', COLOR_TEXT_PRIMARY, wrap_width=wrap_a)
            y_offset += block_h + spacing_between_blocks



    def draw_main_menu(self, selected_button=0, current_mission=None):
        """Dessine le menu principal avec boutons navigables."""
        # Adaptation à la zone centrale disponible
        central_zone = self.get_central_zone_rect()
        
        # Panneau adapté à la zone centrale avec marges
        panel_width = min(1000, central_zone.width - 100)  # Max 1000px ou largeur disponible - marges
        panel_height = min(700, central_zone.height - 50)   # Max 700px ou hauteur disponible - marges (augmenté de 100px)
        panel_x = central_zone.x + (central_zone.width - panel_width) // 2
        panel_y = central_zone.y + (central_zone.height - panel_height) // 2  # Remonté de 50px
        panel_rect = pygame.Rect(panel_x, panel_y, panel_width, panel_height)
        
        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel_surface, COLOR_PANEL_BG, panel_surface.get_rect(), border_radius=15)
        self.screen.blit(panel_surface, panel_rect.topleft)

        # Titre principal
        from config import PROJECTION_MODE
        title_font = 'xl' if PROJECTION_MODE else 'l'
        
        title_rect = pygame.Rect(panel_rect.left + 20, panel_rect.top + 30, panel_rect.width - 40, 80)
        self.draw_text("Cellule de Crise - Kaamelott", title_rect, title_font, COLOR_TEXT_HIGHLIGHT, h_align='center')

        # Sous-titre descriptif
        subtitle_rect = pygame.Rect(panel_rect.left + 20, title_rect.bottom + 10, panel_rect.width - 40, 120)
        subtitle_text = ("Un atelier de simulation pour découvrir la prise de décision collective.\\n"
                        "Incarnez différents services d'une organisation et collaborez\\n"
                        "pour résoudre une situation d'urgence au royaume de Kaamelott.")
        self.draw_text(subtitle_text, subtitle_rect, 'm', COLOR_TEXT_PRIMARY, h_align='center')

        # Affichage de la mission sélectionnée
        mission_info_rect = pygame.Rect(panel_rect.left + 20, subtitle_rect.bottom + 20, panel_rect.width - 40, 60)
        if current_mission:
            mission_text = f"Mission actuelle : {current_mission.name}"
            self.draw_text(mission_text, mission_info_rect, 'bold_m', COLOR_TEXT_HIGHLIGHT, h_align='center')
        else:
            self.draw_text("Aucune mission sélectionnée", mission_info_rect, 'm', COLOR_TEXT_SECONDARY, h_align='center')

        # Boutons du menu
        buttons = [
            "Lancer la simulation",
            "Choisir une mission", 
            "Instructions",
            "Quitter"
        ]
        
        button_width = min(400, panel_rect.width - 80)  # S'adapter à la largeur du panneau
        button_height = 60
        button_spacing = 20
        buttons_start_y = mission_info_rect.bottom + 30
        
        for i, button_text in enumerate(buttons):
            # Centrer les boutons dans le panneau, pas dans l'écran
            button_x = panel_rect.left + (panel_rect.width - button_width) // 2
            button_y = buttons_start_y + i * (button_height + button_spacing)
            button_rect = pygame.Rect(button_x, button_y, button_width, button_height)
            
            # Couleur du bouton selon sélection - Utiliser les couleurs grises
            if i == selected_button:
                button_color = COLOR_MENU_BUTTON_HOVER
                text_color = COLOR_TEXT_HIGHLIGHT
            else:
                button_color = COLOR_MENU_BUTTON
                text_color = COLOR_TEXT_PRIMARY
            
            # Dessiner le bouton
            pygame.draw.rect(self.screen, button_color, button_rect, border_radius=8)
            pygame.draw.rect(self.screen, COLOR_TEXT_INPUT_BORDER, button_rect, 3, border_radius=8)
            
            # Texte du bouton
            self.draw_text(button_text, button_rect, 'm', text_color, h_align='center', v_align='center')

        # Instructions de navigation supprimées pour un design plus épuré

    def draw_debrief_panel(self, title: str, content: str, turns_completed: int):
        """Affiche le panneau de débriefing final avec mise en forme spéciale."""
        panel_width = self.width * 0.9
        panel_height = self.height * 0.85
        panel_rect = pygame.Rect(0, 0, panel_width, panel_height)
        panel_rect.center = self.screen.get_rect().center

        # Fond du panneau
        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel_surface, COLOR_PANEL_BG, panel_surface.get_rect(), border_radius=10)
        self.screen.blit(panel_surface, panel_rect.topleft)

        # Titre avec le nombre de tours
        title_rect = pygame.Rect(panel_rect.left + 20, panel_rect.top + 20, panel_rect.width - 40, 60)
        full_title = f"{title} ({turns_completed} tours complétés)"
        self.draw_text(full_title, title_rect, 'title_l', COLOR_TEXT_HIGHLIGHT, h_align='center')

        # Zone de contenu avec scroll si nécessaire
        content_rect = pygame.Rect(panel_rect.left + 30, panel_rect.top + 90, 
                                 panel_rect.width - 60, panel_rect.height - 130)
        
        # Dessiner le contenu avec wrapping
        self.draw_text(content, content_rect, 'm', COLOR_TEXT_PRIMARY, 
                      wrap_width=80, h_align='left', v_align='top')

        # Bordure du panneau
        pygame.draw.rect(self.screen, COLOR_TEXT_HIGHLIGHT, panel_rect, 3, border_radius=10)

    def draw_mission_selection_menu(self, selected_index: int):
        """Affiche le menu de sélection des missions."""
        from missions import AVAILABLE_MISSIONS
        
        # Titre principal
        title_rect = pygame.Rect(0, 50, self.width, 80)
        self.draw_text("SÉLECTION DE MISSION", title_rect, 'xl', COLOR_TEXT_HIGHLIGHT, h_align='center')
        
        # Instructions
        instruction_rect = pygame.Rect(0, 140, self.width, 40)
        self.draw_text("Utilisez les flèches HAUT/BAS pour naviguer, ENTRÉE pour valider, ÉCHAP pour revenir au menu", 
                      instruction_rect, 's', COLOR_TEXT_SECONDARY, h_align='center')
        
        # Liste des missions
        start_y = 200
        mission_height = 135
        
        missions = list(AVAILABLE_MISSIONS.items())
        
        for i, (mission_id, mission) in enumerate(missions):
            y_pos = start_y + i * mission_height
            
            # Rectangle de fond pour la mission
            mission_rect = pygame.Rect(50, y_pos, self.width - 100, mission_height - 10)
            
            # Couleur selon sélection
            if i == selected_index:
                pygame.draw.rect(self.screen, COLOR_TEXT_HIGHLIGHT, mission_rect, border_radius=5)
                text_color = COLOR_PANEL_BG
                title_color = COLOR_PANEL_BG
            else:
                pygame.draw.rect(self.screen, COLOR_PANEL_BG, mission_rect, border_radius=5)
                pygame.draw.rect(self.screen, COLOR_TEXT_SECONDARY, mission_rect, 2, border_radius=5)
                text_color = COLOR_TEXT_PRIMARY
                title_color = COLOR_TEXT_HIGHLIGHT
            
            # Titre de la mission
            title_rect = pygame.Rect(mission_rect.left + 15, mission_rect.top + 5, mission_rect.width - 30, 35)
            mission_title = mission.name
            
            # Ajouter l'équipe responsable si elle existe
            if hasattr(mission, 'responsible_team'):
                mission_title += f" - Causée par : {mission.responsible_team}"
            
            self.draw_text(mission_title, title_rect, 'l', title_color, h_align='left')
            
            # Description
            desc_rect = pygame.Rect(mission_rect.left + 15, mission_rect.top + 45, mission_rect.width - 30, 60)
            self.draw_text(mission.description, desc_rect, 'm', text_color, h_align='left', wrap_width=150)
        
        # Navigation en bas
        nav_rect = pygame.Rect(0, self.height - 50, self.width, 30)
        nav_text = "Navigation: ↑↓ pour sélectionner, ENTRÉE pour jouer, ÉCHAP pour revenir"
        self.draw_text(nav_text, nav_rect, 's', COLOR_TEXT_SECONDARY, h_align='center')

    def draw_animator_info_panel(self, game_state: str, current_team: str = "", time_remaining: int = 0, extra_info: str = ""):
        """Affiche un panneau d'informations pour l'animateur en mode projection."""
        from config import ANIMATOR_MODE, COLOR_ANIMATOR_INFO, COLOR_CRIMSON
        
        if not ANIMATOR_MODE:
            return
        
        # Panneau en haut à droite
        panel_width = 350
        panel_height = 120
        panel_rect = pygame.Rect(self.width - panel_width - 10, 10, panel_width, panel_height)
        
        # Fond semi-transparent
        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel_surface, (0, 0, 0, 180), panel_surface.get_rect(), border_radius=5)
        self.screen.blit(panel_surface, panel_rect.topleft)
        
        # Titre animateur
        title_rect = pygame.Rect(panel_rect.left + 10, panel_rect.top + 5, panel_rect.width - 20, 20)
        self.draw_text("ANIMATEUR", title_rect, 's', COLOR_ANIMATOR_INFO, h_align='center')
        
        # État du jeu
        state_rect = pygame.Rect(panel_rect.left + 10, panel_rect.top + 25, panel_rect.width - 20, 15)
        self.draw_text(f"État: {game_state}", state_rect, 's', COLOR_TEXT_PRIMARY, h_align='left')
        
        # Équipe active
        if current_team:
            team_rect = pygame.Rect(panel_rect.left + 10, panel_rect.top + 40, panel_rect.width - 20, 15)
            self.draw_text(f"Équipe: {current_team}", team_rect, 's', COLOR_TEXT_PRIMARY, h_align='left')
        
        # Timer si disponible
        if time_remaining > 0:
            timer_rect = pygame.Rect(panel_rect.left + 10, panel_rect.top + 55, panel_rect.width - 20, 15)
            timer_color = COLOR_CRIMSON if time_remaining < 30 else COLOR_TEXT_PRIMARY
            minutes = time_remaining // 60
            seconds = time_remaining % 60
            self.draw_text(f"Temps: {minutes:02d}:{seconds:02d}", timer_rect, 's', timer_color, h_align='left')
        
        # Info supplémentaire
        if extra_info:
            info_rect = pygame.Rect(panel_rect.left + 10, panel_rect.top + 70, panel_rect.width - 20, 30)
            self.draw_text(extra_info, info_rect, 's', COLOR_TEXT_SECONDARY, h_align='left', wrap_width=30)
        
        # Bordure
        pygame.draw.rect(self.screen, COLOR_ANIMATOR_INFO, panel_rect, 2, border_radius=5)


    
    def draw_menu_top_panel(self):
        """Dessine le bandeau supérieur pour le menu principal."""
        panel_rect = pygame.Rect(0, 0, self.width, self.top_panel_height)
        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel_surface, COLOR_PANEL_BG, panel_surface.get_rect(), border_radius=10)
        self.screen.blit(panel_surface, panel_rect.topleft)
        
        # Bordure dorée
        self.draw_golden_border(panel_rect)
        
        # Titre et informations
        title_rect = pygame.Rect(20, 15, self.width - 40, 30)
        self.draw_text("Fête de la Science 2025 - Gestion de Crise à Kaamelott", 
                      title_rect, 'l', COLOR_TEXT_HIGHLIGHT, h_align='center')
        
        # Sous-titre informatif
        info_rect = pygame.Rect(20, 50, self.width - 40, 25)
        self.draw_text("Atelier de simulation collaborative • Développé pour l'enseignement scientifique", 
                      info_rect, 's', COLOR_TEXT_SECONDARY, h_align='center')
    
    def draw_menu_bottom_panel(self):
        """Dessine le bandeau inférieur pour le menu principal."""
        panel_rect = self.get_bottom_panel_rect()
        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel_surface, COLOR_PANEL_BG, panel_surface.get_rect(), border_radius=10)
        self.screen.blit(panel_surface, panel_rect.topleft)
        
        # Bordure dorée
        self.draw_golden_border(panel_rect)
        
        # Informations de navigation et crédits
        left_rect = pygame.Rect(panel_rect.left + 20, panel_rect.top + 8, panel_rect.width // 2 - 30, panel_rect.height - 16)
        right_rect = pygame.Rect(panel_rect.left + panel_rect.width // 2 + 10, panel_rect.top + 8, panel_rect.width // 2 - 30, panel_rect.height - 16)
        
        # Navigation à gauche
        self.draw_text("Navigation: ↑↓ sélectionner • ENTRÉE valider • ÉCHAP quitter", 
                      left_rect, 's', COLOR_TEXT_SECONDARY, h_align='left')
        
        # Crédits à droite  
        self.draw_text("Un projet éducatif utilisant l'IA pour l'apprentissage collaboratif", 
                      right_rect, 's', COLOR_TEXT_SECONDARY, h_align='right')

    def draw_menu_right_panel(self):
        """Dessine le bandeau droit pour le menu principal avec informations sur le projet."""
        # Rectangle du panneau droit
        panel_rect = pygame.Rect(self.width - self.right_panel_width, self.top_panel_height, 
                                self.right_panel_width, self.height - self.top_panel_height - self.bottom_panel_height)
        
        # Fond du panneau
        panel_surface = pygame.Surface(panel_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(panel_surface, COLOR_PANEL_BG, panel_surface.get_rect(), border_radius=10)
        self.screen.blit(panel_surface, panel_rect.topleft)
        
        # Bordure dorée
        self.draw_golden_border(panel_rect)
        
        # Marges intérieures
        content_rect = pygame.Rect(panel_rect.left + 15, panel_rect.top + 15, 
                                  panel_rect.width - 30, panel_rect.height - 30)
        
        # Titre du panneau
        title_rect = pygame.Rect(content_rect.left, content_rect.top, content_rect.width, 40)
        self.draw_text("À propos du projet", title_rect, 'bold_m', COLOR_TEXT_HIGHLIGHT, h_align='center')
        
        # Informations sur le projet
        y_offset = title_rect.bottom + 20
        line_height = 25
        
        # Thème de l'année
        theme_rect = pygame.Rect(content_rect.left, y_offset, content_rect.width, line_height)
        self.draw_text("Fête de la Science 2025", theme_rect, 'm', COLOR_TEXT_PRIMARY, h_align='center')
        y_offset += line_height + 5
        
        theme_detail_rect = pygame.Rect(content_rect.left, y_offset, content_rect.width, line_height)
        self.draw_text("Thème : Intelligence(s)", theme_detail_rect, 's', COLOR_TEXT_SECONDARY, h_align='center')
        y_offset += line_height + 25
        
        # Séparateur visuel
        separator_y = y_offset
        pygame.draw.line(self.screen, COLOR_BORDER_GOLD, 
                        (content_rect.left + 20, separator_y), 
                        (content_rect.right - 20, separator_y), 2)
        y_offset += 25
        
        # Objectif pédagogique
        objective_title_rect = pygame.Rect(content_rect.left, y_offset, content_rect.width, line_height)
        self.draw_text("Objectif :\\n", objective_title_rect, 'm', COLOR_TEXT_PRIMARY, h_align='left')
        y_offset += line_height + 5
        
        objective_text_rect = pygame.Rect(content_rect.left, y_offset, content_rect.width, line_height * 4)
        objective_text = ("Découvrir la prise de\\ndécision collective et\\nla gestion de crise\\npar la simulation")
        self.draw_text(objective_text, objective_text_rect, 's', COLOR_TEXT_SECONDARY, h_align='left')
        y_offset += line_height * 4 + 25
        
        # Note sur l'IA en bas
        ai_note_rect = pygame.Rect(content_rect.left, content_rect.bottom - 60, content_rect.width, 60)
        ai_text = ("Utilise l'intelligence\\nartificielle pour générer\\ndes scénarios dynamiques")
        self.draw_text(ai_text, ai_note_rect, 's', COLOR_TEXT_SECONDARY, h_align='center', v_align='bottom')

    def draw_message_box(self, message_text, font_key='title_l', text_color=(255, 215, 0), bg_color=COLOR_PANEL_BG, border_color=COLOR_TEXT_INPUT_BORDER):
        """Dessine un message dans un encadré centré sur la zone centrale."""
        central_zone = self.get_central_zone_rect()
        
        # Calculer les dimensions du message
        message_width = central_zone.width * 0.7
        message_height = 250
        
        # Centrer l'encadré
        message_rect = pygame.Rect(0, 0, message_width, message_height)
        message_rect.center = central_zone.center
        
        # Dessiner l'encadré avec fond et bordure
        message_surface = pygame.Surface(message_rect.size, pygame.SRCALPHA)
        pygame.draw.rect(message_surface, bg_color, message_surface.get_rect(), border_radius=15)
        pygame.draw.rect(message_surface, border_color, message_surface.get_rect(), 3, border_radius=15)
        self.screen.blit(message_surface, message_rect.topleft)
        
        # Zone de texte avec marges intérieures
        text_rect = pygame.Rect(message_rect.left + 20, message_rect.top + 20, 
                               message_rect.width - 40, message_rect.height - 40)
        
        # Dessiner le texte dans l'encadré
        self.draw_text(message_text, text_rect, font_key, text_color, h_align='center', v_align='center')