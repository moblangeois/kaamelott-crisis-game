# main.py
"""
Kaamelott Crisis Game - Main game module.

A serious game for crisis management education using generative AI.
This module contains the main game class and game loop.
"""

import pygame
import sys
import threading
import queue
from typing import Dict, List, Optional, Any

from config import *
from game_states import GameState, STATES_WITH_TRANSITIONS
from ui_manager import UIManager
from llm_handler import LLMHandler
from missions import get_mission, AVAILABLE_MISSIONS
from game_logger import game_logger
from particle_system import particle_system

class KaamelottCrisisGame:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Gestion de crise à Kaamelott")
        self.clock = pygame.time.Clock()
        self.running = True
        
        # Activer la répétition des touches pour une meilleure réactivité
        pygame.key.set_repeat(200, 50)  # 200ms délai initial, puis 50ms entre répétitions

        # Initialisation des gestionnaires
        self.ui = UIManager(self.screen)
        
        # Mission actuelle (par défaut : attaque de dragon)
        self.current_mission = get_mission("dragon_attack")
        self.current_mission_id = "dragon_attack"  # ID de la mission pour le background
        
        try:
            self.llm = LLMHandler(self.current_mission)
        except ValueError as e:
            print(f"ERREUR CRITIQUE: {e}")
            self.running = False

        # État du jeu - utilise l'enum GameState pour la sécurité de type
        self.game_state: GameState = GameState.MENU
        self.indicators = self.current_mission.initial_indicators.copy()
        self.previous_indicators = None # Ajout pour suivre les changements
        self.lost_indicator = None # Pour savoir quel indicateur a causé la défaite
        
        # Système de tours
        self.current_turn = 1
        self.max_turns = MAX_TOURS  # 3 tours maximum
        self.turn_history = []  # Historique des décisions et résultats par tour
        
        # Système de timing
        self.decision_start_time = None  # Timestamp du début de décision
        self.time_limit = TEMPS_DECISION  # 2 minutes en secondes
        self.time_remaining = self.time_limit
        
        # Menu principal
        self.menu_selected_button = 0
        self.menu_buttons = ["start", "missions", "instructions", "quit"]
        
        # Menu de sélection de scénarios
        self.selected_mission_index = 0  # Index de la mission sélectionnée
        
        # Logique de saisie
        self.team_keys = list(TEAMS.keys())
        self.current_team_index = 0
        self.decisions = {}
        self.input_text = ""
        self.text_cursor_pos = 0  # Position du curseur dans le texte
        self.pending_accent = None  # Pour gérer les accents circonflexes

        # Logique de saisie Phase Questions Table Ronde - Miroir de Merlin
        self.table_ronde_questions = ["" for _ in range(NB_QUESTIONS_MIROIR)]
        self.current_question_index = 0
        self.question_cursor_positions = [0 for _ in range(NB_QUESTIONS_MIROIR)]  # Position du curseur pour chaque question
        
        # Logique de traitement simple (sans threading complexe)
        self.processing_queue = queue.Queue()
        self.mirror_queue = queue.Queue()  # Queue séparée pour le Miroir
        self.llm_thread = None
        self.llm_result = None
        
        # Gestion optimisée des threads LLM (simplifiée)
        self.active_threads = []
        self.max_concurrent_threads = 5
        self.thread_cleanup_interval = 5000
        self.last_cleanup_time = 0
        
        # Protection contre les réponses tardives
        self.mirror_timeout_occurred = False
        self.processing_timeout_occurred = False
        
        # Réponses du Miroir (simple)
        self.mirror_answers = []

        # Résultat final du jeu (pour le nouveau système de scoring)
        self.final_game_result = None
        
        # Système d'animations de transitions
        self.transition_active = False
        self.transition_start_time = 0
        self.transition_duration = 500  # millisecondes
        self.transition_from_state: Optional[GameState] = None
        self.transition_to_state: Optional[GameState] = None
        self.transition_alpha = 0

        # États qui déclenchent des transitions (défini dans game_states.py)
        # STATES_WITH_TRANSITIONS est importé depuis game_states

    def is_state(self, *states) -> bool:
        """
        Check if current game state matches any of the given states.

        Supports both GameState enum and string values for backward compatibility.

        Args:
            *states: One or more states to check (GameState or str)

        Returns:
            True if current state matches any of the given states

        Example:
            if self.is_state(GameState.MENU, GameState.INSTRUCTIONS):
                ...
            # Or with strings (backward compatibility):
            if self.is_state("MENU", "INSTRUCTIONS"):
                ...
        """
        for state in states:
            if isinstance(state, str):
                if self.game_state.name == state:
                    return True
            elif self.game_state == state:
                return True
        return False

    def set_mission(self, mission_id: str):
        """Change la mission actuelle et réinitialise le jeu."""
        self.current_mission = get_mission(mission_id)
        self.current_mission_id = mission_id  # Mettre à jour l'ID de la mission
        self.llm.set_mission(self.current_mission)
        self.indicators = self.current_mission.initial_indicators.copy()
        self.previous_indicators = None

    def return_to_menu(self):
        """Retourne au menu principal et réinitialise l'état du jeu."""
        print("Retour au menu principal")
        
        # Finaliser les logs si une session est active
        if game_logger.current_session:
            final_result = {
                "reason": "return_to_menu",
                "final_indicators": self.indicators.copy(),
                "turn_reached": self.current_turn
            }
            game_logger.end_session(final_result)
        
        # Nettoyage complet des threads et particules
        self.cleanup_all_resources()

        self.game_state = GameState.MENU
        
        # Réinitialiser l'état du jeu
        self.current_turn = 1
        self.indicators = self.current_mission.initial_indicators.copy()
        self.previous_indicators = None
        self.lost_indicator = None
        self.turn_history = []
        
        # Réinitialiser les saisies
        self.decisions = {}
        self.input_text = ""
        self.text_cursor_pos = 0
        self.pending_accent = None
        
        # Réinitialiser la Table Ronde
        self.table_ronde_questions = ["" for _ in range(NB_QUESTIONS_MIROIR)]
        self.current_question_index = 0
        self.question_cursor_positions = [0 for _ in range(NB_QUESTIONS_MIROIR)]
        
        # Arrêter les threads en cours si nécessaire
        if self.llm_thread and self.llm_thread.is_alive():
            # Ne pas interrompre brutalement, laisser finir
            pass
        
        # Réinitialiser les résultats LLM
        self.llm_result = None
        self.llm_question_results = [None for _ in range(NB_QUESTIONS_MIROIR)]
        
        # Réinitialiser le résultat final
        self.final_game_result = None
        
        # Réinitialiser les transitions
        self.transition_active = False

    def start_transition(self, from_state: GameState, to_state: GameState):
        """Démarre une transition animée entre deux états."""
        if from_state in STATES_WITH_TRANSITIONS and to_state in STATES_WITH_TRANSITIONS:
            self.transition_active = True
            self.transition_start_time = pygame.time.get_ticks()
            self.transition_from_state = from_state
            self.transition_to_state = to_state
            self.transition_alpha = 0
            
            # Logger la transition (convertir enum en string pour le log)
            game_logger.log_game_state_change(from_state.name, to_state.name, self.current_turn)
    
    def update_transition(self):
        """Met à jour l'animation de transition."""
        if not self.transition_active:
            return
        
        current_time = pygame.time.get_ticks()
        elapsed = current_time - self.transition_start_time
        
        if elapsed >= self.transition_duration:
            # Transition terminée
            self.transition_active = False
            self.game_state = self.transition_to_state
        else:
            # Calculer l'alpha pour le fade
            progress = elapsed / self.transition_duration
            if progress < 0.5:
                # Fade out de l'ancien état
                self.transition_alpha = int(255 * (progress * 2))
                self.game_state = self.transition_from_state
            else:
                # Fade in du nouvel état
                self.transition_alpha = int(255 * (2 - progress * 2))
                self.game_state = self.transition_to_state
    
    def change_game_state(self, new_state):
        """
        Change l'état du jeu avec transition si applicable.

        Args:
            new_state: Either a GameState enum or a string (for backward compatibility)
        """
        # Convertir string en enum si nécessaire (compatibilité)
        if isinstance(new_state, str):
            try:
                new_state = GameState[new_state]
            except KeyError:
                print(f"Warning: Unknown state '{new_state}', keeping current state")
                return

        old_state = self.game_state

        if old_state != new_state and old_state in STATES_WITH_TRANSITIONS and new_state in STATES_WITH_TRANSITIONS:
            self.start_transition(old_state, new_state)
        else:
            self.game_state = new_state
            if old_state != new_state:
                game_logger.log_game_state_change(old_state.name, new_state.name, self.current_turn)
    
    def cleanup_dead_threads(self):
        """Nettoie les threads terminés pour optimiser la mémoire."""
        current_time = pygame.time.get_ticks()
        
        # Nettoyage périodique
        if current_time - self.last_cleanup_time > self.thread_cleanup_interval:
            # Nettoyer la liste des threads actifs
            self.active_threads = [t for t in self.active_threads if t.is_alive()]
            
            # Nettoyer le thread principal LLM
            if self.llm_thread and not self.llm_thread.is_alive():
                self.llm_thread = None
            
            self.last_cleanup_time = current_time
            
            # Log du nettoyage si nécessaire
            if len(self.active_threads) > 0:
                print(f"[THREAD CLEANUP] {len(self.active_threads)} threads actifs restants")
    
    def can_start_new_thread(self) -> bool:
        """Vérifie si on peut démarrer un nouveau thread sans dépasser la limite."""
        self.cleanup_dead_threads()
        active_count = len([t for t in self.active_threads if t.is_alive()])
        
        # Compter aussi le thread LLM principal
        if self.llm_thread and self.llm_thread.is_alive():
            active_count += 1
        
        return active_count < self.max_concurrent_threads
    
    def register_thread(self, thread: threading.Thread):
        """Enregistre un thread pour le suivi et nettoyage."""
        self.active_threads.append(thread)
        
        # Forcer un nettoyage si on approche de la limite
        if len(self.active_threads) >= self.max_concurrent_threads - 1:
            self.cleanup_dead_threads()
    

    
    def cleanup_all_resources(self):
        """Nettoie toutes les ressources (threads, particules, etc.) lors du retour au menu."""
        print("[CLEANUP] Nettoyage de toutes les ressources...")
        
        # Marquer tous les threads comme devant se terminer rapidement
        # (Note: les threads démons se termineront automatiquement)
        
        # Forcer le nettoyage des threads
        self.cleanup_dead_threads()
        
        # Nettoyer les particules
        particle_system.clear_all()
        
        # Réinitialiser les variables simples
        self.active_threads.clear()
        self.llm_thread = None
        self.llm_result = None
        self.mirror_answers = []
        
        # Réinitialiser les flags de timeout
        self.mirror_timeout_occurred = False
        self.processing_timeout_occurred = False
        
        # Vider les queues de traitement
        while not self.processing_queue.empty():
            try:
                self.processing_queue.get_nowait()
            except:
                break
        
        while not self.mirror_queue.empty():
            try:
                self.mirror_queue.get_nowait()
            except:
                break
        
        print("[CLEANUP] Nettoyage terminé")

    def run(self):
        """Boucle principale du jeu."""
        while self.running:
            self.handle_events()
            self.update()
            self.draw()
            self.clock.tick(FPS)
        pygame.quit()
        sys.exit()

    def handle_events(self):
        """Gère les entrées utilisateur (clavier)."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                
            elif event.type == pygame.KEYDOWN:
                # Raccourcis globaux (disponibles dans tous les états)
                if event.key == pygame.K_F11:
                    # Basculer le mode plein écran (si supporté)
                    pygame.display.toggle_fullscreen()
                elif event.key == pygame.K_F12:
                    # Debug: afficher l'état actuel
                    print(f"État actuel: {self.game_state}, Tour: {self.current_turn}, Équipe: {self.current_team_index}")
                    print(f"Indicateurs: {self.indicators}")
                
                if event.key == pygame.K_ESCAPE:
                    # Retour au menu au lieu de quitter complètement
                    # MAIS pas pendant les traitements LLM pour éviter d'interrompre
                    if not self.game_state.is_processing_state():
                        if self.game_state != GameState.MENU:
                            self.return_to_menu()
                        else:
                            self.running = False  # Quitter seulement si on est déjà au menu

                # Touche de débogage pour GAME OVER
                if event.key == pygame.K_DOLLAR:
                    if self.is_state("INPUT", "DEBRIEF", "END", "INPUT_QUESTIONS_TABLE_RONDE",
                                     "PROCESSING_QUESTIONS_MIRROR", "DISPLAY_MIRROR_ANSWERS",
                                     "INPUT_DECISIONS_PHASE_TWO", "DEBRIEF_PHASE_TWO"):
                        self.game_state = GameState.GAME_OVER
                        self.lost_indicator = "manual_trigger"
                        print("GAME OVER déclenché manuellement.")
                        return

                elif self.game_state == GameState.MENU:
                    if event.key == pygame.K_UP:
                        self.menu_selected_button = (self.menu_selected_button - 1) % len(self.menu_buttons)
                    elif event.key == pygame.K_DOWN:
                        self.menu_selected_button = (self.menu_selected_button + 1) % len(self.menu_buttons)
                    elif event.key == pygame.K_TAB:
                        # Navigation rapide avec Tab
                        if pygame.key.get_pressed()[pygame.K_LSHIFT] or pygame.key.get_pressed()[pygame.K_RSHIFT]:
                            self.menu_selected_button = (self.menu_selected_button - 1) % len(self.menu_buttons)
                        else:
                            self.menu_selected_button = (self.menu_selected_button + 1) % len(self.menu_buttons)
                    elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                        self.handle_menu_selection()
                    # Navigation directe par numéros
                    elif event.key >= pygame.K_1 and event.key <= pygame.K_4:
                        index = event.key - pygame.K_1
                        if index < len(self.menu_buttons):
                            self.menu_selected_button = index
                            self.handle_menu_selection()
                    # Raccourcis directs
                    elif event.key == pygame.K_s:  # Start
                        self.menu_selected_button = 0
                        self.handle_menu_selection()
                    elif event.key == pygame.K_m:  # Missions
                        self.menu_selected_button = 1
                        self.handle_menu_selection()
                    elif event.key == pygame.K_i:  # Instructions
                        self.menu_selected_button = 2
                        self.handle_menu_selection()
                    elif event.key == pygame.K_q:  # Quit
                        self.menu_selected_button = 3
                        self.handle_menu_selection()

                elif self.game_state == GameState.INPUT:
                    if event.key == pygame.K_RETURN:
                        self.submit_decision()
                    elif event.key == pygame.K_TAB:
                        # Validation rapide avec Tab (équivalent à Entrée)
                        self.submit_decision()
                    elif event.key == pygame.K_F5:
                        # Raccourci pour effacer le texte actuel
                        self.input_text = ""
                        self.text_cursor_pos = 0
                    else:
                        self.input_text = self.handle_text_input(event, self.input_text)

                elif self.game_state == GameState.DEBRIEF:
                    if event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                        if any(value <= 0 for value in self.indicators.values()):
                            self.game_state = GameState.GAME_OVER
                        else:
                            # Transition directe vers les questions de la Table Ronde
                            self.start_table_ronde_questions()
                    elif event.key == pygame.K_n:  # Next
                        # Raccourci pour continuer rapidement
                        if any(value <= 0 for value in self.indicators.values()):
                            self.game_state = GameState.GAME_OVER
                        else:
                            self.start_table_ronde_questions()

                elif self.game_state == GameState.INPUT_QUESTIONS_TABLE_RONDE:
                    if event.key == pygame.K_RETURN:
                        self.submit_table_ronde_question()
                    elif event.key == pygame.K_TAB:
                        # Navigation rapide entre les questions avec Tab
                        if self.current_question_index < NB_QUESTIONS_MIROIR - 1:
                            self.current_question_index += 1
                            self.question_cursor_positions[self.current_question_index] = len(self.table_ronde_questions[self.current_question_index])
                        else:
                            # Si on est à la dernière question, soumettre
                            self.submit_table_ronde_question()
                    elif event.key == pygame.K_F1:
                        # Raccourci pour aller à la question 1
                        self.current_question_index = 0
                        self.question_cursor_positions[0] = len(self.table_ronde_questions[0])
                    elif event.key == pygame.K_F2 and NB_QUESTIONS_MIROIR > 1:
                        # Raccourci pour aller à la question 2
                        self.current_question_index = 1
                        self.question_cursor_positions[1] = len(self.table_ronde_questions[1])
                    else:
                        # Gestion de la saisie de texte pour la question actuelle
                        self.table_ronde_questions[self.current_question_index] = self.handle_text_input(
                            event, 
                            self.table_ronde_questions[self.current_question_index], 
                            TWEET_LENGTH * 2,  # Questions plus longues
                            "question"
                        )
                
                elif self.game_state == GameState.DISPLAY_MIRROR_ANSWERS:
                    if event.key == pygame.K_RETURN:
                        self.start_team_decisions()

                elif self.game_state == GameState.INPUT_DECISIONS_PHASE_TWO:
                    # Même logique que INPUT mais pour la phase 2
                    # Assurez-vous que current_team_index est correctement initialisé pour cette phase
                    if event.key == pygame.K_RETURN:
                        self.submit_decision() # La même fonction peut être réutilisée
                    else:
                        self.input_text = self.handle_text_input(event, self.input_text)

                elif self.game_state == GameState.DEBRIEF_PHASE_TWO:
                    if event.key == pygame.K_RETURN:
                        if any(value <= 0 for value in self.indicators.values()):
                            self.game_state = GameState.GAME_OVER
                        else:
                            self.game_state = GameState.END


                # Gestion des nouveaux états du système de tours
                elif self.game_state == GameState.TURN_TRANSITION:
                    if event.key == pygame.K_RETURN:
                        self.start_new_turn()

                elif self.game_state == GameState.DISPLAY_MIRROR_ANSWERS:
                    if event.key == pygame.K_RETURN:
                        self.start_team_decisions()

                elif self.game_state == GameState.INPUT_DECISIONS_TEAMS:
                    # Saisie des décisions des équipes (après les réponses du Miroir)
                    if event.key == pygame.K_RETURN:
                        self.submit_team_decision()
                    else:
                        self.input_text = self.handle_text_input(event, self.input_text)

                elif self.game_state == GameState.DEBRIEF_FINAL:
                    # Débriefing final du jeu
                    if event.key == pygame.K_RETURN:
                        self.game_state = GameState.END

                elif self.game_state == GameState.MISSIONS:
                    if event.key == pygame.K_ESCAPE:
                        self.game_state = GameState.MENU
                    elif event.key == pygame.K_UP:
                        # Naviguer vers le haut
                        self.selected_mission_index = (self.selected_mission_index - 1) % len(AVAILABLE_MISSIONS)
                    elif event.key == pygame.K_DOWN:
                        # Naviguer vers le bas
                        self.selected_mission_index = (self.selected_mission_index + 1) % len(AVAILABLE_MISSIONS)
                    elif event.key == pygame.K_TAB:
                        # Navigation rapide avec Tab
                        if pygame.key.get_pressed()[pygame.K_LSHIFT] or pygame.key.get_pressed()[pygame.K_RSHIFT]:
                            self.selected_mission_index = (self.selected_mission_index - 1) % len(AVAILABLE_MISSIONS)
                        else:
                            self.selected_mission_index = (self.selected_mission_index + 1) % len(AVAILABLE_MISSIONS)
                    elif event.key == pygame.K_RETURN or event.key == pygame.K_SPACE:
                        # Sélectionner la mission choisie et retourner au menu
                        mission_ids = list(AVAILABLE_MISSIONS.keys())
                        selected_mission_id = mission_ids[self.selected_mission_index]
                        self.set_mission(selected_mission_id)
                        self.game_state = GameState.MENU
                    # Navigation directe par numéros
                    elif event.key >= pygame.K_1 and event.key <= pygame.K_5:
                        index = event.key - pygame.K_1
                        if index < len(AVAILABLE_MISSIONS):
                            mission_ids = list(AVAILABLE_MISSIONS.keys())
                            selected_mission_id = mission_ids[index]
                            self.set_mission(selected_mission_id)
                            self.game_state = GameState.MENU

                elif self.game_state == GameState.LORE:
                    if event.key == pygame.K_ESCAPE:
                        self.game_state = GameState.MENU
                    elif event.key == pygame.K_RETURN:
                        self.start_new_game()

                elif self.game_state == GameState.INSTRUCTIONS:
                    if event.key == pygame.K_ESCAPE or event.key == pygame.K_RETURN:
                        self.game_state = GameState.MENU

                elif self.game_state == GameState.GAME_OVER or self.game_state == GameState.END:
                    if event.key == pygame.K_RETURN or event.key == pygame.K_ESCAPE:
                        self.running = False


    # Timer désactivé dans cette version


    def update(self):
        """Met à jour la logique du jeu."""
        # Mettre à jour les transitions
        self.update_transition()
        
        # Mettre à jour le système de particules
        dt = self.clock.get_time() / 1000.0  # Convertir en secondes
        particle_system.update(dt)
        
        # Nettoyage optimisé des threads
        self.cleanup_dead_threads()
        
        # Pas de timer dans cette version simplifiée
        
        if self.game_state == GameState.INPUT or self.game_state == GameState.DEBRIEF or \
              self.game_state == GameState.INPUT_QUESTIONS_TABLE_RONDE or \
                self.game_state == GameState.DISPLAY_MIRROR_ANSWERS or self.game_state == GameState.INPUT_DECISIONS_TEAMS or \
                self.game_state == GameState.PROCESSING_TURN or self.game_state == GameState.DEBRIEF_FINAL:
            pass  # Placeholder pour les états actifs
            
        elif self.game_state == GameState.PROCESSING_QUESTIONS_MIRROR:
            # Gestion du traitement des questions du Miroir
            if self.llm_thread and not self.llm_thread.is_alive():
                print(f"DEBUG: Thread Miroir terminé, timeout flag = {self.mirror_timeout_occurred}")
                
                # Réinitialiser le timer dès qu'on détecte que le thread est terminé
                if hasattr(self, 'processing_mirror_start_time'):
                    del self.processing_mirror_start_time
                
                try:
                    result = self.mirror_queue.get_nowait()
                    # Ignorer les résultats si un timeout a déjà eu lieu
                    if self.mirror_timeout_occurred:
                        print("Réponse tardive du Miroir ignorée (timeout déjà survenu)")
                        # Passer au traitement normal sans bloquer
                        pass
                    else:
                        if result.get("success", False):
                            # Récupérer les réponses du Miroir
                            self.mirror_answers = result["answers"]
                            self.llm_question_results = result["answers"].copy()  # Dupliquer pour l'affichage
                            print("Réponses du Miroir reçues avec succès")
                            print(f"DEBUG: Changement d'état vers DISPLAY_MIRROR_ANSWERS")
                            self.game_state = GameState.DISPLAY_MIRROR_ANSWERS
                        else:
                            # Gérer l'erreur
                            print(f"Erreur dans le traitement Miroir: {result.get('error', 'Erreur inconnue')}")
                            self.mirror_answers = result.get("answers", [])
                            self.llm_question_results = self.mirror_answers.copy()
                            print(f"DEBUG: Changement d'état vers DISPLAY_MIRROR_ANSWERS (erreur)")
                            self.game_state = GameState.DISPLAY_MIRROR_ANSWERS
                except queue.Empty:
                    pass
            elif self.llm_thread and self.llm_thread.is_alive():
                # Vérifier si le thread prend trop de temps
                if not hasattr(self, 'processing_mirror_start_time'):
                    self.processing_mirror_start_time = pygame.time.get_ticks()
                elif pygame.time.get_ticks() - self.processing_mirror_start_time > 60000:  # 60 secondes timeout
                    print("TIMEOUT: Le Miroir prend trop de temps à répondre")
                    # Marquer qu'un timeout a eu lieu
                    self.mirror_timeout_occurred = True
                    
                    # Nettoyer le timer AVANT de forcer la continuation
                    if hasattr(self, 'processing_mirror_start_time'):
                        del self.processing_mirror_start_time
                    
                    # Forcer l'arrêt du thread si possible
                    self.llm_thread = None
                    
                    # Forcer des réponses d'erreur
                    self.mirror_answers = [{"answer": "Le Miroir reste silencieux... (Timeout)"} for _ in self.table_ronde_questions]
                    self.llm_question_results = self.mirror_answers.copy()
                    self.game_state = GameState.DISPLAY_MIRROR_ANSWERS
            else:
                # Réinitialiser le timer si pas de thread actif
                if hasattr(self, 'processing_mirror_start_time'):
                    del self.processing_mirror_start_time

        elif self.game_state == GameState.PROCESSING:
            if self.llm_thread and not self.llm_thread.is_alive():
                # Réinitialiser le timer dès qu'on détecte que le thread est terminé
                if hasattr(self, 'processing_start_time'):
                    del self.processing_start_time
                    
                try:
                    result = self.processing_queue.get_nowait()
                    # Ignorer les résultats si un timeout a déjà eu lieu
                    if self.processing_timeout_occurred:
                        print("Résultat tardif de processing ignoré (timeout déjà survenu)")
                        pass
                    else:
                        self.llm_result = result
                        
                        # Logger le traitement LLM
                        game_logger.log_llm_processing(self.current_turn, "DECISIONS", result)
                        
                        if "error" not in result:
                            # Sauvegarder les indicateurs précédents
                            previous_indicators = self.indicators.copy()
                            
                            self.indicators['sante'] = max(0, min(MAX_INDICATORS, self.indicators['sante'] + result.get('sante_change', 0)))
                            self.indicators['argent'] = max(0, min(MAX_INDICATORS, self.indicators['argent'] + result.get('argent_change', 0)))
                            self.indicators['renommee'] = max(0, min(MAX_INDICATORS, self.indicators['renommee'] + result.get('renommee_change', 0)))
                            
                            # Logger les changements d'indicateurs
                            game_logger.log_indicators_change(self.current_turn, previous_indicators, self.indicators)
                        
                        for indicator, value in self.indicators.items():
                            if value <= 0:
                                self.change_game_state(GameState.GAME_OVER)
                                self.lost_indicator = indicator
                                game_logger.log_game_over(f"Indicateur {indicator} à zéro", indicator, self.current_turn)
                                particle_system.start_defeat_ashes()
                                break 
                        if self.game_state != GameState.GAME_OVER:
                            self.change_game_state(GameState.DEBRIEF)
                except queue.Empty:
                    pass
            elif self.llm_thread and self.llm_thread.is_alive():
                # Vérifier si le thread prend trop de temps
                if not hasattr(self, 'processing_start_time'):
                    self.processing_start_time = pygame.time.get_ticks()
                elif pygame.time.get_ticks() - self.processing_start_time > 60000:  # 60 secondes timeout
                    print("TIMEOUT: Le thread LLM prend trop de temps, on force la continuation")
                    # Marquer qu'un timeout a eu lieu
                    self.processing_timeout_occurred = True
                    
                    # Nettoyer le timer AVANT de forcer la continuation
                    if hasattr(self, 'processing_start_time'):
                        del self.processing_start_time
                    
                    # Forcer l'arrêt du thread si possible
                    self.llm_thread = None
                    
                    # Forcer un résultat d'erreur
                    self.llm_result = {"error": "Timeout", "justification": "Le Miroir met trop de temps à répondre...", "sante_change": 0, "argent_change": 0, "renommee_change": 0}
                    
                    # Logger le traitement forcé
                    game_logger.log_llm_processing(self.current_turn, "DECISIONS", self.llm_result)
                    
                    self.change_game_state(GameState.DEBRIEF)
            else:
                # Réinitialiser le timer si pas de thread actif
                if hasattr(self, 'processing_start_time'):
                    del self.processing_start_time
        
        # Section PROCESSING_QUESTIONS_MIRROR supprimée - traitement direct maintenant

        # Gestion du traitement des tours
        elif self.game_state == GameState.PROCESSING_TURN:
            try:
                self.llm_result = self.processing_queue.get_nowait()
                if "error" not in self.llm_result:
                    # Appliquer les changements d'indicateurs
                    for indicator in ['sante', 'argent', 'renommee']:
                        change = self.llm_result.get(indicator, 0)
                        self.indicators[indicator] = max(0, min(MAX_INDICATORS, self.indicators[indicator] + change))
                    
                    # Vérifier game over après chaque tour
                    if self.check_game_over():
                        return
                    
                    # Terminer le tour
                    self.complete_turn()
                else:
                    print(f"Erreur LLM dans traitement du tour: {self.llm_result['error']}")
                    # En cas d'erreur, continuer quand même
                    self.complete_turn()
            except queue.Empty:
                pass



        # Ancienne section PROCESSING_PHASE_TWO supprimée - utiliser la nouvelle version

    def draw(self):
        """Dessine tous les éléments à l'écran avec la nouvelle structure en bandeaux."""
        # 1. Dessiner le background dans la zone centrale
        if self.game_state == GameState.MENU:
            self.ui.draw_background("menu")
        elif self.game_state == GameState.MISSIONS:
            # Fond neutre pour le menu de sélection de missions
            self.ui.draw_background("neutral")
        elif self.game_state == GameState.INSTRUCTIONS:
            # Fond neutre pour les instructions
            self.ui.draw_background("neutral")
        elif self.game_state == GameState.LORE:
            self.ui.draw_background("mission", mission_id=self.current_mission_id)
        elif self.game_state.requires_indicators_display() or self.is_state(
            "INPUT", "PROCESSING", "DEBRIEF", "INPUT_QUESTIONS_TABLE_RONDE",
            "PROCESSING_QUESTIONS_MIRROR", "DISPLAY_MIRROR_ANSWERS",
            "INPUT_DECISIONS_TEAMS", "INPUT_DECISIONS_PHASE_TWO",
            "PROCESSING_PHASE_TWO", "DEBRIEF_PHASE_TWO"):
            self.ui.draw_background("mission", mission_id=self.current_mission_id)
        else:
            self.ui.draw_background("menu")

        # 2. Dessiner les bandeaux selon l'état du jeu
        if self.game_state.requires_indicators_display():
            # États de jeu actifs : dessiner les bandeaux haut, bas et droit
            previous_indicators = self.previous_indicators if hasattr(self, 'previous_indicators') else None
            self.ui.draw_top_panel(self.indicators, previous_indicators)
            self.ui.draw_bottom_panel()

            # Bandeau droit selon l'état
            if self.game_state.requires_mirror_panel():
                # Afficher les questions/réponses du miroir
                self.ui.draw_right_panel("mirror_questions",
                                       questions=getattr(self, 'table_ronde_questions', []),
                                       answers=getattr(self, 'mirror_answers', []),
                                       current_turn=self.current_turn)
            else:
                # Panneau miroir vide
                self.ui.draw_right_panel("empty")
        elif self.game_state == GameState.MENU:
            # Menu principal : dessiner des bandeaux informatifs
            self.ui.draw_menu_top_panel()
            self.ui.draw_menu_bottom_panel()
            self.ui.draw_menu_right_panel()
        
        # 3. Dessiner le contenu spécifique à chaque état
        if self.game_state == GameState.MENU:
            self.ui.draw_main_menu(self.menu_selected_button, self.current_mission)
        elif self.game_state == GameState.MISSIONS:
            self.ui.draw_mission_selection_menu(self.selected_mission_index)
        elif self.game_state == GameState.INSTRUCTIONS:
            instructions_text = (
                "OBJECTIF : Maintenez santé, argent et renommée > 0\\n\\n"
                "DÉROULEMENT :\\n"
                "1. Table Ronde → interroge le Miroir de Merlin\\n"
                "2. Autres équipes → prennent leurs décisions\\n"
                "3. Maximum 3 tours par mission\\n\\n"
                "ÉQUIPES :\\n"
                "• Garde : sécurité • Chancellerie : communication\\n"
                "• Érudits : économie • Table Ronde : direction\\n\\n"
                "ÉCHAP pour revenir au menu"
            )
            self.ui.draw_message_panel("Instructions", instructions_text, fullscreen_center=True)
        elif self.game_state == GameState.LORE:
            lore_title = f"Mission : {self.current_mission.name}"
            lore_text = (
                f"{self.current_mission.description}\\n\\n"
                f"CONTEXTE :\\n"
                f"Vous êtes {self.current_mission.context}.\\n\\n"
                f"SITUATION INITIALE :\\n"
                f"Santé du royaume : {self.current_mission.initial_indicators['sante']}/5\\n"
                f"Richesse : {self.current_mission.initial_indicators['argent']}/5\\n"
                f"Renommée : {self.current_mission.initial_indicators['renommee']}/5\\n\\n"
                f"Appuyez sur ENTRÉE pour commencer l'aventure.\\n"
                f"Appuyez sur ÉCHAP pour retourner au menu."
            )
            self.ui.draw_message_panel(lore_title, lore_text)
        elif self.game_state == GameState.INPUT:
            # Les indicateurs sont déjà dans le bandeau haut
            team_key = self.team_keys[self.current_team_index]
            team_name = TEAMS[team_key]
            self.ui.draw_input_box(
                self.input_text,
                "Que décidez-vous ?",
                team_name,
                active=True,
                cursor_pos=self.text_cursor_pos
            )
        elif self.game_state == GameState.PROCESSING:
            # Les indicateurs sont déjà dans le bandeau haut
            # Afficher le message dans la zone centrale
            self.ui.draw_message_box("Le scénario évolue face aux décisions...")
        
        elif self.game_state == GameState.PROCESSING_QUESTIONS_MIRROR:
            # Affichage pendant le traitement des questions du Miroir
            self.ui.draw_message_box("Le Miroir de Merlin réfléchit aux questions...")
        
        elif self.game_state == GameState.DEBRIEF:
            # Les indicateurs avec changements sont déjà dans le bandeau haut
            justification = "Analyse terminée."
            if self.llm_result:
                if "error" in self.llm_result:
                    justification = f"Le Miroir est confus... Erreur: {self.llm_result['error']}"
                else:
                    justification = self.llm_result.get('justification', "Le sort est jeté.")
            
            # Nettoyer la justification des caractères problématiques mais garder les espaces pour wrapping
            justification = justification.replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
            
            # Afficher la justification avec les changements d'indicateurs intégrés
            self.ui.draw_message_panel_with_indicators(
                "Bilan de la phase 1",
                justification,
                self.indicators,
                self.previous_indicators
            )
        elif self.game_state == GameState.END:
            # Les indicateurs finaux sont dans le bandeau haut
            self.ui.draw_message_panel("Fin de la simulation", "Merci d'avoir joué ! Vous pouvez maintenant lancer la discussion finale.")
        elif self.game_state == GameState.GAME_OVER:
            # Utiliser la justification fournie par le LLM si disponible
            death_justification = "Le royaume est tombé..."
            if self.llm_result:
                if "error" in self.llm_result:
                    death_justification = f"Le Miroir est confus... Erreur: {self.llm_result['error']}"
                else:
                    death_justification = self.llm_result.get('justification', "Le sort fatal est jeté.")
            else:
                # Fallback si pas de résultat LLM (ex: déclenchement manuel)
                if self.lost_indicator == "manual_trigger":
                    death_justification = "Défaite déclenchée manuellement par l'opérateur du Miroir."
                elif self.lost_indicator in self.indicators:
                    indicator_display_names = {
                        'sante': "Santé",
                        'argent': "Argent", 
                        'renommee': "Renommée"
                    }
                    indicator_name = indicator_display_names.get(self.lost_indicator, self.lost_indicator.capitalize())
                    death_justification = f"L'indicateur '{indicator_name}' est tombé à zéro. Le royaume ne peut plus survivre."
                else:
                    death_justification = "Un indicateur vital a atteint zéro. La fin est proche."

            self.ui.draw_message_panel(
                "GAME OVER",
                f"{death_justification}\\n\\n"
                "=== DEFAITE ===\\n\\n"
                "Appuyez sur ENTRÉE pour quitter et méditer sur vos choix..."
            )
        
        # --- États du nouveau système de tours ---
        elif self.game_state == GameState.TURN_TRANSITION:
            # Les indicateurs avec changements sont dans le bandeau haut
            self.ui.draw_message_panel(
                f"Fin du Tour {self.current_turn - 1}",
                f"Les indicateurs ont évolué...\\n\\n"
                f"Prêt pour le Tour {self.current_turn} ?\\n\\n"
                "Appuyez sur ENTRÉE pour continuer."
            )
            
        elif self.game_state == GameState.INPUT_QUESTIONS_TABLE_RONDE:
            # Nouvelle interface : saisie une question à la fois dans le bandeau du bas
            self.ui.draw_mirror_question_input(
                self.table_ronde_questions[self.current_question_index],
                self.current_question_index + 1,
                NB_QUESTIONS_MIROIR,
                self.current_turn,
                active=True,
                cursor_pos=self.question_cursor_positions[self.current_question_index]
            )

        elif self.game_state == GameState.DISPLAY_MIRROR_ANSWERS:
            # Les réponses du miroir sont maintenant affichées dans le panneau droit
            # Afficher un message central pour indiquer qu'il faut continuer
            self.ui.draw_message_box("Consultez les réponses du Miroir\\ndans le panneau de droite.\\n\\nAppuyez sur ENTRÉE pour que\\nles autres Conseils délibèrent.")

        elif self.game_state == GameState.INPUT_DECISIONS_TEAMS:
            # Les indicateurs sont dans le bandeau haut
            if self.current_team_index < len(self.team_keys):
                team_key = self.team_keys[self.current_team_index]
                team_name = TEAMS[team_key]
                self.ui.draw_input_box(
                    self.input_text,
                    team_name,
                    self.current_team_index + 1,
                    len(self.team_keys),
                    self.text_cursor_pos
                )
            
            # Les réponses du Miroir sont maintenant affichées automatiquement dans le panneau droit

        elif self.game_state == GameState.PROCESSING_TURN:
            # Les indicateurs sont dans le bandeau haut
            self.ui.draw_message_panel(
                f"Analyse du Tour {self.current_turn}",
                "L'IA analyse les décisions et les réponses du Miroir...\\n\\nVeuillez patienter."
            )

        elif self.game_state == GameState.DEBRIEF_FINAL:
            # Les indicateurs finaux avec changements sont dans le bandeau haut
            
            # Utiliser le nouveau système de scoring
            if hasattr(self, 'final_game_result'):
                result = self.final_game_result
                main_title = result["title"]
                main_description = result["description"]
                score_info = f"Score final: {result['score']}/15 - Rang: {result['rating']}"
            else:
                # Fallback si pas de résultat calculé
                main_title = "FIN DE SIMULATION"
                main_description = "Les 3 tours sont terminés."
                score_info = f"Score final: {sum(self.indicators.values())}/15"
            
            # Calculer les victoires par équipe
            victory_text = self.calculate_team_victories()
            
            # Générer le résumé de l'historique
            history_summary = self.generate_turn_summary()
            
            # Créer le texte complet du débriefing avec le nouveau scoring
            debrief_text = f"{main_description}\\n\\n{score_info}\\n\\n{victory_text}\\n\\n{history_summary}\\n\\nAppuyez sur ENTRÉE pour terminer ou ÉCHAP pour revenir au menu."
            
            self.ui.draw_debrief_panel(
                main_title,
                debrief_text,
                self.current_turn - 1  # -1 car on a déjà incrémenté le tour
            )
        
        elif self.game_state == GameState.PROCESSING_PHASE_TWO:
            # Traitement des décisions de la phase 2
            if self.llm_thread and not self.llm_thread.is_alive():
                try:
                    result = self.processing_queue.get_nowait()
                    self.llm_result = result
                    
                    # Logger le traitement LLM
                    game_logger.log_llm_processing(self.current_turn, "PHASE_TWO_DECISIONS", result)
                    
                    if "error" not in result:
                        # Sauvegarder les indicateurs précédents
                        previous_indicators = self.indicators.copy()
                        
                        self.indicators['sante'] = max(0, min(MAX_INDICATORS, self.indicators['sante'] + result.get('sante_change', 0)))
                        self.indicators['argent'] = max(0, min(MAX_INDICATORS, self.indicators['argent'] + result.get('argent_change', 0)))
                        self.indicators['renommee'] = max(0, min(MAX_INDICATORS, self.indicators['renommee'] + result.get('renommee_change', 0)))
                        
                        # Logger les changements d'indicateurs
                        game_logger.log_indicators_change(self.current_turn, previous_indicators, self.indicators)
                    
                    for indicator, value in self.indicators.items():
                        if value <= 0:
                            self.change_game_state(GameState.GAME_OVER)
                            self.lost_indicator = indicator
                            game_logger.log_game_over(f"Indicateur {indicator} à zéro", indicator, self.current_turn)
                            particle_system.start_defeat_ashes()
                            break 
                    if self.game_state != GameState.GAME_OVER:
                        self.change_game_state(GameState.DEBRIEF_PHASE_TWO)
                except queue.Empty:
                    pass
            elif self.llm_thread and self.llm_thread.is_alive():
                # Vérifier si le thread prend trop de temps
                if not hasattr(self, 'processing_phase_two_start_time'):
                    self.processing_phase_two_start_time = pygame.time.get_ticks()
                elif pygame.time.get_ticks() - self.processing_phase_two_start_time > 30000:  # 30 secondes timeout
                    print("TIMEOUT: Le thread LLM Phase 2 prend trop de temps, on force la continuation")
                    # Forcer un résultat d'erreur
                    self.llm_result = {"error": "Timeout Phase 2", "justification": "Le Miroir met trop de temps à analyser les décisions de Phase 2...", "sante_change": 0, "argent_change": 0, "renommee_change": 0}
                    self.change_game_state(GameState.DEBRIEF_PHASE_TWO)
            else:
                # Réinitialiser le timer si pas de thread actif
                if hasattr(self, 'processing_phase_two_start_time'):
                    del self.processing_phase_two_start_time
        
        elif self.game_state == GameState.DISPLAY_MIRROR_ANSWERS:
            # Les réponses du miroir sont maintenant affichées dans le panneau droit
            # Afficher un message central pour indiquer qu'il faut continuer
            self.ui.draw_message_box("Le Miroir a parlé !\\n\\nConsultez ses réponses\\ndans le panneau de droite.\\n\\nAppuyez sur ENTRÉE pour continuer.")

        elif self.game_state == GameState.INPUT_DECISIONS_PHASE_TWO:
            # Les réponses du Miroir sont maintenant affichées automatiquement dans le panneau droit
            # Afficher l'interface de saisie pour l'équipe actuelle
            if self.current_team_index < len(self.team_keys):
                team_key = self.team_keys[self.current_team_index]
                team_name = TEAMS[team_key]
                self.ui.draw_input_box(
                    self.input_text,
                    "Phase 2 : Que décidez-vous ?",
                    team_name,
                    active=True,
                    cursor_pos=self.text_cursor_pos
                )
            else:
                # Toutes les équipes ont joué, afficher un message d'attente
                self.ui.draw_message_panel("Traitement en cours...", "Toutes les équipes ont pris leurs décisions.")
                # Déclencher le traitement si pas encore fait
                if self.game_state == GameState.INPUT_DECISIONS_PHASE_TWO:
                    self.process_team_decisions_phase_two()


        elif self.game_state == GameState.PROCESSING_PHASE_TWO:
            # Les indicateurs sont dans le bandeau haut
            self.ui.draw_message_panel("Le Miroir réfléchit...", "Et les conseils délibèrent... Veuillez patienter.")
        
        elif self.game_state == GameState.PROCESSING_PHASE_TWO:
            # Les indicateurs sont dans le bandeau haut
            self.ui.draw_message_panel("Analyse en cours...", "L'IA analyse les décisions des équipes en tenant compte des réponses du Miroir... Veuillez patienter.")

        elif self.game_state == GameState.DEBRIEF_PHASE_TWO:
            # Les indicateurs avec changements sont dans le bandeau haut
            
            decision_justification = "Analyse des décisions de la phase 2 terminée."
            if self.llm_result: # llm_result contient l'analyse des décisions des équipes
                if "error" in self.llm_result:
                    decision_justification = f"Les conseils sont confus... Erreur: {self.llm_result['error']}"
                else:
                    decision_justification = self.llm_result.get('justification', "Le sort de cette phase est jeté.")
            
            # Nettoyer la justification des caractères problématiques mais garder les espaces pour wrapping
            decision_justification = decision_justification.replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
            
            # Afficher seulement la justification de l'IA, sans les décisions détaillées
            self.ui.draw_message_panel(
                "Bilan de la Phase 2",
                decision_justification
            )

        # Panneaux d'information pour l'animateur (mode projection)
        # self.render_animator_panels()  # Désactivé

        # Appliquer l'effet de transition si actif
        if self.transition_active:
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT))
            overlay.fill((0, 0, 0))
            overlay.set_alpha(self.transition_alpha)
            self.screen.blit(overlay, (0, 0))
        
        # Dessiner les particules par-dessus tout
        particle_system.draw(self.screen)

        pygame.display.flip()

    def render_animator_panels(self):
        """Affiche les panneaux d'information pour l'animateur."""
        return  # Désactivé complètement
        
        from config import ANIMATOR_MODE, TEAMS
        
        if not ANIMATOR_MODE:
            return
        
        # Déterminer l'équipe active selon l'état
        current_team = ""
        if hasattr(self, 'current_team_index') and hasattr(self, 'team_list'):
            if 0 <= self.current_team_index < len(self.team_list):
                team_key = self.team_list[self.current_team_index]
                current_team = TEAMS.get(team_key, team_key)
        elif self.game_state == GameState.INPUT_QUESTIONS_TABLE_RONDE:
            current_team = "Table Ronde"
        
        # Calculer le temps restant
        time_remaining = int(self.time_remaining) if hasattr(self, 'time_remaining') else 0
        
        # Info supplémentaire selon l'état
        extra_info = ""
        if self.game_state == GameState.INPUT_QUESTIONS_TABLE_RONDE:
            extra_info = f"Question unique"
        elif self.game_state == GameState.DISPLAY_MIRROR_ANSWERS:
            extra_info = "Lisez les réponses à voix haute"
        elif self.game_state == GameState.INPUT_DECISIONS_TEAMS:
            extra_info = "Recueillez les décisions"
        elif self.game_state == GameState.TURN_TRANSITION:
            extra_info = f"Tour {self.current_turn - 1} terminé"
        elif self.game_state == GameState.DEBRIEF_FINAL:
            extra_info = "Débriefing et résultats"
        
        # Afficher le panneau principal d'infos animateur
        self.ui.draw_animator_info_panel(
            self.game_state,
            current_team,
            time_remaining,
            extra_info
        )

    # --- Logique de jeu ---
    def start_new_turn(self):
        """Démarre un nouveau tour de jeu."""
        if self.current_turn >= self.max_turns:
            self.end_game_max_turns()
            return
        
        # Réinitialiser les flags de timeout pour le nouveau tour
        self.mirror_timeout_occurred = False
        self.processing_timeout_occurred = False
        
        # Logger le début du tour
        game_logger.log_turn_start(self.current_turn, self.indicators)
        
        print(f"=== DÉBUT DU TOUR {self.current_turn} ===")
        
        # Utiliser la nouvelle fonction pour démarrer les questions de la Table Ronde
        # Ne pas incrémenter le tour car on est déjà au bon tour
        self.start_table_ronde_questions(is_new_turn=False)

    def check_game_over(self):
        """Vérifie si un indicateur est tombé à 0 (game over)."""
        for indicator, value in self.indicators.items():
            if value <= 0:
                self.lost_indicator = indicator
                self.game_state = GameState.GAME_OVER
                print(f"GAME OVER: L'indicateur {indicator} est tombé à {value}")
                return True
        return False

    def complete_turn(self):
        """Termine le tour actuel et prépare le suivant."""
        # Sauvegarder l'historique du tour
        turn_data = {
            'turn': self.current_turn,
            'table_ronde_questions': self.table_ronde_questions.copy(),
            'mirror_answers': self.llm_question_results.copy(),
            'team_decisions': self.decisions.copy(),
            'indicators_before': self.previous_indicators.copy(),
            'indicators_after': self.indicators.copy(),
            'llm_analysis': self.llm_result
        }
        self.turn_history.append(turn_data)
        
        print(f"=== FIN DU TOUR {self.current_turn} ===")
        print(f"Indicateurs: {self.indicators}")
        
        # Vérifier game over
        if self.check_game_over():
            return
            
        # Passer au tour suivant ou terminer
        self.current_turn += 1
        if self.current_turn > self.max_turns:
            self.end_game_max_turns()
        else:
            # Afficher un écran de transition entre les tours
            self.game_state = GameState.TURN_TRANSITION

    def generate_turn_summary(self):
        """Génère un résumé de l'historique des tours."""
        if not self.turn_history:
            return "Aucun tour complété."
        
        summary = []
        summary.append("=== CHRONIQUE DU ROYAUME ===\\n")
        
        for i, turn_data in enumerate(self.turn_history, 1):
            summary.append(f"TOUR {i}:")
            
            # Questions de la Table Ronde (si disponibles)
            if 'table_ronde_questions' in turn_data:
                questions = turn_data['table_ronde_questions']
                if any(questions):
                    summary.append(f"• La Table Ronde a consulté le Miroir")
                    for j, q in enumerate(questions, 1):
                        if q.strip():
                            summary.append(f"  Question {j}: {q[:50]}...")
            
            # Evolution des indicateurs
            if 'indicators_before' in turn_data and 'indicators_after' in turn_data:
                before = turn_data['indicators_before']
                after = turn_data['indicators_after']
                
                changes = []
                for indicator in ['sante', 'argent', 'renommee']:
                    change = after[indicator] - before[indicator]
                    if change > 0:
                        changes.append(f"{indicator} +{change}")
                    elif change < 0:
                        changes.append(f"{indicator} {change}")
                
                if changes:
                    summary.append(f"• Évolution: {', '.join(changes)}")
                else:
                    summary.append("• Situation stable")
            
            summary.append("")  # Ligne vide
        
        # État final
        final_total = sum(self.indicators.values())
        summary.append(f"BILAN FINAL: {final_total} points au total")
        summary.append(f"Santé: {self.indicators['sante']}, Argent: {self.indicators['argent']}, Renommée: {self.indicators['renommee']}")
        
        return "\\n".join(summary)

    def calculate_team_victories(self):
        """Calcule les victoires selon les objectifs de chaque équipe."""
        results = []
        
        # Garde : santé > autres
        if self.indicators['sante'] > self.indicators['argent'] and self.indicators['sante'] > self.indicators['renommee']:
            results.append("GARDE : VICTOIRE (Santé protégée)")
        else:
            results.append("Garde : Échec")
            
        # Chancellerie : renommée > autres  
        if self.indicators['renommee'] > self.indicators['sante'] and self.indicators['renommee'] > self.indicators['argent']:
            results.append("CHANCELLERIE : VICTOIRE (Renommée préservée)")
        else:
            results.append("Chancellerie : Échec")
            
        # Érudits : argent > autres
        if self.indicators['argent'] > self.indicators['sante'] and self.indicators['argent'] > self.indicators['renommee']:
            results.append("ÉRUDITS : VICTOIRE (Trésor protégé)")
        else:
            results.append("Érudits : Échec")
            
        # Table Ronde : somme totale maximale
        total_score = sum(self.indicators.values())
        results.append(f"TABLE RONDE : Score total = {total_score}")
        if total_score >= 12:  # Score élevé sur 15 max
            results.append("TABLE RONDE : VICTOIRE (Prospérité générale)")
        else:
            results.append("Table Ronde : Échec")
            
        return "\\n".join(results)

    def end_game_max_turns(self):
        """Termine le jeu après avoir atteint le maximum de tours."""
        print(f"Fin du jeu: {self.max_turns} tours complétés")
        
        # Vérifier l'état final du royaume
        final_result = self.evaluate_final_kingdom_state()
        self.final_game_result = final_result
        
        self.game_state = GameState.DEBRIEF_FINAL

    def evaluate_final_kingdom_state(self):
        """Évalue l'état final du royaume et détermine le type de victoire/défaite."""
        total_points = sum(self.indicators.values())
        min_indicator = min(self.indicators.values())
        
        # Vérifier si le royaume a survécu (aucun indicateur à 0)
        if min_indicator <= 0:
            return {
                "type": "defeat",
                "title": "DÉFAITE",
                "description": "Le royaume de Kaamelott s'effondre...",
                "score": total_points,
                "rating": "Échec critique"
            }
        
        # Évaluer le niveau de succès
        if total_points >= 13:  # Excellent (moyenne > 4.3)
            return {
                "type": "excellent_victory",
                "title": "VICTOIRE ÉCLATANTE !",
                "description": "Kaamelott prospère sous votre leadership exemplaire !",
                "score": total_points,
                "rating": "Légende"
            }
        elif total_points >= 11:  # Bon (moyenne > 3.7)
            return {
                "type": "good_victory", 
                "title": "VICTOIRE HÉROÏQUE",
                "description": "Le royaume survit et se renforce grâce à vos décisions !",
                "score": total_points,
                "rating": "Héros"
            }
        elif total_points >= 9:  # Moyen (moyenne = 3)
            return {
                "type": "survival",
                "title": "SURVIE HONORABLE",
                "description": "Kaamelott tient bon malgré les épreuves.",
                "score": total_points,
                "rating": "Survivant"
            }
        else:  # Difficile mais vivant
            return {
                "type": "difficult_survival",
                "title": "SURVIE DE JUSTESSE",
                "description": "Le royaume chancelle mais résiste encore...",
                "score": total_points,
                "rating": "Résistant"
            }

    def submit_team_decision(self):
        """Soumet la décision de l'équipe actuelle et passe à la suivante."""
        if self.current_team_index < len(self.team_keys):
            team_key = self.team_keys[self.current_team_index]
            
            # Si pas de texte, utiliser un texte vide
            decision = self.input_text.strip() if self.input_text.strip() else ""
            self.decisions[team_key] = decision
            
            print(f"Décision de {team_key}: {decision}")
            
            # Passer à l'équipe suivante
            self.current_team_index += 1
            self.input_text = ""
            self.text_cursor_pos = 0
            self.pending_accent = None
            
            # Si toutes les équipes ont décidé, traiter le tour
            if self.current_team_index >= len(self.team_keys):
                self.process_turn_decisions()
            
    def process_turn_decisions(self):
        """Traite les décisions de toutes les équipes avec l'IA."""
        print(f"Traitement des décisions du tour {self.current_turn}")
        
        # S'assurer qu'aucun autre thread de décision n'est actif
        if self.llm_thread and self.llm_thread.is_alive():
            print("AVERTISSEMENT: Thread de décision déjà actif, on l'ignore")
            return
        
        # Vider la queue de processing avant de commencer
        while not self.processing_queue.empty():
            try:
                self.processing_queue.get_nowait()
            except:
                break
        
        # Réinitialiser le flag de timeout pour ce nouveau tour
        self.processing_timeout_occurred = False
        
        self.game_state = GameState.PROCESSING
        
        def safe_llm_turn_call(queue, decisions, questions, answers, model):
            """Appel sécurisé au LLM pour le traitement d'un tour complet."""
            try:
                result = self.llm.evaluate_phase_two(decisions, questions, answers, model)
                print(f"Résultat LLM Tour complet reçu: {result}")
                queue.put(result)
            except Exception as e:
                print(f"Erreur dans le thread LLM Tour complet: {e}")
                queue.put({"error": str(e), "sante_change": 0, "argent_change": 0, "renommee_change": 0})
        
        # Lancer le thread LLM pour analyser les décisions + réponses du Miroir
        self.llm_thread = threading.Thread(
            target=safe_llm_turn_call,
            args=(
                self.processing_queue, 
                self.decisions, 
                self.table_ronde_questions, 
                self.mirror_answers,  # Utiliser la nouvelle structure simple
                LLM_MODEL
            )
        )
        self.llm_thread.start()
        
        # Démarrer le timer uniquement maintenant
        self.processing_start_time = pygame.time.get_ticks()

    def start_new_game(self):
        """Démarre une nouvelle partie avec le scénario sélectionné."""
        # Démarrer le logging de session
        game_logger.start_session(self.current_mission_id, self.current_mission.name)
        
        # Réinitialiser les indicateurs selon la mission
        self.indicators = self.current_mission.initial_indicators.copy()
        self.previous_indicators = None
        self.lost_indicator = None
        
        # Logger l'état initial
        game_logger.log_event("GAME_START", {
            "mission_id": self.current_mission_id,
            "initial_indicators": self.indicators.copy()
        })
        
        # Réinitialiser le système de tours
        self.current_turn = 1
        self.turn_history = []
        
        # Réinitialiser les variables de jeu
        self.table_ronde_questions = [""]
        self.current_question_index = 0
        self.active_question_input = True
        self.current_team_index = 0
        self.team_decisions = {}
        self.llm_question_results = None
        
        # Démarrer le premier tour
        self.start_new_turn()

    def start_table_ronde_questions(self, is_new_turn=True):
        """Démarre la phase de questions de la Table Ronde au Miroir de Merlin."""
        # Préparer le prochain tour seulement si c'est vraiment un nouveau tour
        if is_new_turn:
            self.current_turn += 1
            # Vérifier si on a dépassé le maximum de tours
            if self.current_turn > self.max_turns:
                self.end_game_max_turns()
                return
            # Sauvegarder les indicateurs pour le débriefing
            self.previous_indicators = self.indicators.copy()
            
            # Réinitialiser les réponses du miroir pour le nouveau tour
            self.mirror_answers = []
            
        print(f"=== DÉBUT DU TOUR {self.current_turn} ===")
        print(f"Tour {self.current_turn}: En attente des questions de la Table Ronde...")
        
        self.game_state = GameState.INPUT_QUESTIONS_TABLE_RONDE
        
        # L'accès au Miroir se fait au début de chaque tour
        self.current_question_index = 0
        
        # S'assurer qu'il y a le bon nombre d'emplacements pour les questions
        self.table_ronde_questions = ["" for _ in range(NB_QUESTIONS_MIROIR)]
        self.question_cursor_positions = [0 for _ in range(NB_QUESTIONS_MIROIR)]
        self.llm_question_results = [None for _ in range(NB_QUESTIONS_MIROIR)]
        self.llm_question_threads = [None for _ in range(NB_QUESTIONS_MIROIR)]
        
        self.pending_accent = None  # Réinitialiser l'accent en attente
        # S'assurer que le dragon reste ou réapparaît si nécessaire
        self.dragon_target_alpha = 255 

    def start_team_decisions(self):
        """Démarre la phase de décision des équipes (après les réponses du Miroir)."""
        print("Début des décisions d'équipes pour ce tour")
        
        # Préparer les décisions des équipes (sans la Table Ronde qui a déjà consulté le Miroir)
        self.team_keys = [key for key in TEAMS.keys() if key != 'table_ronde']
        self.current_team_index = 0
        self.decisions = {}  # Réinitialiser pour ne garder que les décisions d'équipes
        self.input_text = ""
        self.text_cursor_pos = 0
        self.pending_accent = None
        
        self.game_state = GameState.INPUT_DECISIONS_TEAMS
        
        # Si toutes les équipes sont les érudits (cas improbable), traiter directement
        if self.current_team_index >= len(self.team_keys):
            self.process_team_decisions_phase_two()


    def submit_decision(self): # Utilisé pour Phase 1 et Phase 2 (décisions des équipes)
        if self.game_state == GameState.INPUT: # Phase 1
            team_key = self.team_keys[self.current_team_index]
            team_name = TEAMS[team_key]
            decision = self.input_text.strip()
            
            # Logger la décision
            game_logger.log_team_decision(self.current_turn, team_name, decision)
            
            # Effet de particules pour la soumission de décision
            particle_system.decision_submission_effect(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 2)
            
            self.decisions[team_key] = decision
            self.input_text = ""
            self.text_cursor_pos = 0  # Réinitialiser le curseur
            self.pending_accent = None  # Réinitialiser l'accent en attente

            if self.current_team_index < len(self.team_keys) - 1:
                self.current_team_index += 1
            else:
                self.process_phase_one_decisions()
        
        elif self.game_state == GameState.INPUT_DECISIONS_PHASE_TWO:
            # Enregistrer la décision de l'équipe actuelle
            team_key = self.team_keys[self.current_team_index]
            team_name = TEAMS[team_key]
            decision = self.input_text.strip()
            
            # Logger la décision
            game_logger.log_team_decision(self.current_turn, team_name, decision)
            
            self.decisions[team_key] = decision
            self.input_text = ""
            self.text_cursor_pos = 0  # Réinitialiser le curseur
            self.pending_accent = None  # Réinitialiser l'accent en attente

            # Chercher la prochaine équipe valide (qui n'est pas les érudits)
            next_team_found = False
            temp_index = self.current_team_index + 1
            while temp_index < len(self.team_keys):
                if self.team_keys[temp_index].lower() != "erudits":
                    self.current_team_index = temp_index
                    next_team_found = True
                    break
                temp_index += 1
            
            if not next_team_found: # Si aucune autre équipe valide n'est trouvée
                # Toutes les équipes valides ont joué, lancer le traitement
                self.process_team_decisions_phase_two()

    def submit_table_ronde_question(self):
        """Valide la question actuelle et passe à la suivante ou soumet toutes les questions."""
        # Valider la question actuelle (même si vide)
        current_question = self.table_ronde_questions[self.current_question_index].strip()
        
        # Passer à la question suivante
        if self.current_question_index < NB_QUESTIONS_MIROIR - 1:
            self.current_question_index += 1
            # Réinitialiser la position du curseur pour la nouvelle question
            self.question_cursor_positions[self.current_question_index] = len(self.table_ronde_questions[self.current_question_index])
        else:
            # Toutes les questions ont été saisies, les envoyer au miroir
            self.process_table_ronde_questions()
    
    def process_phase_one_decisions(self):
        self.game_state = GameState.PROCESSING
        print("Décisions (Phase 1) envoyées à l'IA pour analyse:", self.decisions)

        def safe_llm_call(queue, decisions, questions, answers, model):
            """Appel sécurisé au LLM avec gestion d'erreur - utilise evaluate_phase_two qui fonctionne."""
            try:
                # Utiliser evaluate_phase_two au lieu de evaluate_decisions car ça fonctionne mieux
                result = self.llm.evaluate_phase_two(decisions, questions, answers, model)
                print(f"Résultat LLM reçu: {result}")
                queue.put(result)
            except Exception as e:
                print(f"Erreur dans le thread LLM: {e}")
                queue.put({"error": str(e), "sante_change": 0, "argent_change": 0, "renommee_change": 0})

        # Utiliser les questions et réponses du Miroir s'il y en a, sinon listes vides
        questions = getattr(self, 'table_ronde_questions', [])
        answers = getattr(self, 'mirror_answers', [])

        self.llm_thread = threading.Thread(
            target=safe_llm_call,
            args=(self.processing_queue, self.decisions, questions, answers, LLM_MODEL)
        )
        self.llm_thread.start()
        
        # Démarrer le timer uniquement maintenant
        self.processing_start_time = pygame.time.get_ticks()

    def process_table_ronde_questions(self):
        """Lance le traitement des questions de la Table Ronde - VERSION ASYNCHRONE."""
        print("Questions de la Table Ronde envoyées au Miroir:", self.table_ronde_questions)
        
        # Logger les questions
        game_logger.log_table_ronde_questions(self.current_turn, self.table_ronde_questions)
        
        # Effet de particules pour l'activation du Miroir
        particle_system.mirror_activation_effect(SCREEN_WIDTH // 2, SCREEN_HEIGHT // 3)
        
        # Passer en mode traitement asynchrone
        self.game_state = GameState.PROCESSING_QUESTIONS_MIRROR
        
        def safe_llm_mirror_call(queue, questions, model, llm_handler):
            """Appel sécurisé au LLM Miroir avec gestion d'erreur."""
            try:
                print("Thread Miroir démarré")
                mirror_answers = []
                for question in questions:
                    if question.strip():
                        answer = llm_handler.ask_mirror(question, model)
                        mirror_answers.append(answer)
                        print(f"Réponse du Miroir: {answer}")
                    else:
                        mirror_answers.append({"answer": "Aucune question posée."})
                
                queue.put({"success": True, "answers": mirror_answers})
                print("Thread Miroir terminé avec succès")
            except Exception as e:
                print(f"Erreur dans le thread Miroir: {e}")
                # En cas d'erreur, créer des réponses d'erreur
                error_answers = []
                for question in questions:
                    error_answers.append({"answer": f"Le Miroir est troublé... (Erreur: {str(e)})"})
                queue.put({"success": False, "answers": error_answers, "error": str(e)})
        
        # S'assurer qu'aucun autre thread Miroir n'est actif
        if self.llm_thread and self.llm_thread.is_alive():
            print("AVERTISSEMENT: Thread Miroir déjà actif, on l'ignore")
            return
        
        # Vider la queue du miroir avant de commencer
        while not self.mirror_queue.empty():
            try:
                self.mirror_queue.get_nowait()
            except:
                break
        
        # Réinitialiser le flag de timeout pour ce nouveau tour
        self.mirror_timeout_occurred = False
        
        # Lancer le thread LLM pour le Miroir
        self.llm_thread = threading.Thread(
            target=safe_llm_mirror_call,
            args=(self.mirror_queue, self.table_ronde_questions, LLM_MODEL, self.llm)
        )
        self.llm_thread.start()
        
        # Démarrer le timer uniquement maintenant
        self.processing_mirror_start_time = pygame.time.get_ticks()

    def process_team_decisions_phase_two(self):
        """Lance le traitement des décisions des équipes pour la Phase 2."""
        self.game_state = GameState.PROCESSING_PHASE_TWO
        print("Décisions des équipes (Phase 2) envoyées à l'IA pour analyse:", self.decisions)

        def safe_llm_phase_two_call(queue, decisions, questions, answers, model):
            """Appel sécurisé au LLM pour la phase 2 avec gestion d'erreur."""
            try:
                result = self.llm.evaluate_phase_two(decisions, questions, answers, model)
                print(f"Résultat LLM Phase 2 reçu: {result}")
                queue.put(result)
            except Exception as e:
                print(f"Erreur dans le thread LLM Phase 2: {e}")
                queue.put({"error": str(e), "sante_change": 0, "argent_change": 0, "renommee_change": 0})

        # Filtrer les décisions hors Table Ronde (qui a déjà interrogé le Miroir)
        phase_two_team_decisions = {team: dec for team, dec in self.decisions.items() if team.lower() != "table_ronde"}
        
        self.llm_thread = threading.Thread(
            target=safe_llm_phase_two_call,
            args=(self.processing_queue, phase_two_team_decisions, self.table_ronde_questions, self.mirror_answers, LLM_MODEL)
        )
        self.llm_thread.start()
        
        # Démarrer le timer uniquement maintenant
        self.processing_start_time = pygame.time.get_ticks()  

    def handle_text_input(self, event, text_buffer, max_length=TWEET_LENGTH, cursor_type="normal"):
        """Gère la saisie de texte avec curseur et navigation."""
        # Déterminer quelle position de curseur utiliser
        if cursor_type == "question":
            cursor_pos = self.question_cursor_positions[self.current_question_index]
        else:
            cursor_pos = self.text_cursor_pos
            
        if event.key == pygame.K_BACKSPACE:
            # Si on avait un accent en attente, l'annuler d'abord
            if self.pending_accent:
                self.pending_accent = None
                return text_buffer
            # Sinon, supprimer le caractère avant le curseur
            elif cursor_pos > 0:
                new_text = text_buffer[:cursor_pos-1] + text_buffer[cursor_pos:]
                new_cursor_pos = cursor_pos - 1
                # Mettre à jour la position du curseur appropriée
                if cursor_type == "question":
                    self.question_cursor_positions[self.current_question_index] = new_cursor_pos
                else:
                    self.text_cursor_pos = new_cursor_pos
                return new_text
        elif event.key == pygame.K_DELETE:
            # Annuler tout accent en attente
            if self.pending_accent:
                self.pending_accent = None
            # Supprimer le caractère après le curseur
            if cursor_pos < len(text_buffer):
                new_text = text_buffer[:cursor_pos] + text_buffer[cursor_pos+1:]
                return new_text
        elif event.key == pygame.K_LEFT:
            # Annuler tout accent en attente
            if self.pending_accent:
                self.pending_accent = None
            # Déplacer le curseur vers la gauche
            if cursor_pos > 0:
                if cursor_type == "question":
                    self.question_cursor_positions[self.current_question_index] -= 1
                else:
                    self.text_cursor_pos -= 1
        elif event.key == pygame.K_RIGHT:
            # Annuler tout accent en attente
            if self.pending_accent:
                self.pending_accent = None
            # Déplacer le curseur vers la droite
            if cursor_pos < len(text_buffer):
                if cursor_type == "question":
                    self.question_cursor_positions[self.current_question_index] += 1
                else:
                    self.text_cursor_pos += 1
        elif event.key == pygame.K_HOME:
            # Annuler tout accent en attente
            if self.pending_accent:
                self.pending_accent = None
            # Aller au début du texte
            if cursor_type == "question":
                self.question_cursor_positions[self.current_question_index] = 0
            else:
                self.text_cursor_pos = 0
        elif event.key == pygame.K_END:
            # Annuler tout accent en attente
            if self.pending_accent:
                self.pending_accent = None
            # Aller à la fin du texte
            if cursor_type == "question":
                self.question_cursor_positions[self.current_question_index] = len(text_buffer)
            else:
                self.text_cursor_pos = len(text_buffer)
        elif event.unicode.isprintable() and len(text_buffer) < max_length:
            # Gestion spéciale des accents circonflexes
            if event.unicode == '^':
                # Stocker l'accent en attente au lieu de l'ajouter directement
                self.pending_accent = '^'
                return text_buffer
            elif self.pending_accent == '^':
                # Si on a un accent en attente, vérifier si le caractère reçu est déjà accentué
                if event.unicode in 'âêîôûÂÊÎÔÛ':
                    # Le caractère est déjà accentué, l'utiliser directement (ignorer l'accent en attente)
                    self.pending_accent = None  # Reset l'accent en attente
                    new_text = text_buffer[:cursor_pos] + event.unicode + text_buffer[cursor_pos:]
                    new_cursor_pos = cursor_pos + 1
                    if cursor_type == "question":
                        self.question_cursor_positions[self.current_question_index] = new_cursor_pos
                    else:
                        self.text_cursor_pos = new_cursor_pos
                    return new_text
                elif event.unicode.lower() in 'aeiou':
                    # Combiner l'accent avec la voyelle de base (au cas où pygame n'aurait pas fait la combinaison)
                    accent_map = {
                        'a': 'â', 'e': 'ê', 'i': 'î', 'o': 'ô', 'u': 'û',
                        'A': 'Â', 'E': 'Ê', 'I': 'Î', 'O': 'Ô', 'U': 'Û'
                    }
                    combined_char = accent_map.get(event.unicode, event.unicode)
                    self.pending_accent = None  # Reset l'accent en attente
                    
                    # Insérer le caractère combiné à la position du curseur
                    new_text = text_buffer[:cursor_pos] + combined_char + text_buffer[cursor_pos:]
                    new_cursor_pos = cursor_pos + 1
                    if cursor_type == "question":
                        self.question_cursor_positions[self.current_question_index] = new_cursor_pos
                    else:
                        self.text_cursor_pos = new_cursor_pos
                    return new_text
                else:
                    # Le caractère ne peut pas être combiné, ajouter l'accent puis le caractère
                    text_with_accent = text_buffer[:cursor_pos] + self.pending_accent + text_buffer[cursor_pos:]
                    cursor_pos += 1
                    self.pending_accent = None
                    # Puis ajouter le caractère actuel
                    new_text = text_with_accent[:cursor_pos] + event.unicode + text_with_accent[cursor_pos:]
                    new_cursor_pos = cursor_pos + 1
                    if cursor_type == "question":
                        self.question_cursor_positions[self.current_question_index] = new_cursor_pos
                    else:
                        self.text_cursor_pos = new_cursor_pos
                    return new_text
            else:
                # Pas d'accent en attente, insérer le caractère normalement à la position du curseur
                new_text = text_buffer[:cursor_pos] + event.unicode + text_buffer[cursor_pos:]
                new_cursor_pos = cursor_pos + 1
                
                if cursor_type == "question":
                    self.question_cursor_positions[self.current_question_index] = new_cursor_pos
                else:
                    self.text_cursor_pos = new_cursor_pos
                return new_text
        
        return text_buffer

    def handle_menu_selection(self):
        """Gère la sélection des boutons du menu principal."""
        selected = self.menu_buttons[self.menu_selected_button]
        
        if selected == "start":
            self.game_state = GameState.LORE  # Afficher le lore avant de commencer
        elif selected == "missions":
            self.game_state = GameState.MISSIONS
        elif selected == "instructions":
            self.game_state = GameState.INSTRUCTIONS
        elif selected == "quit":
            self.running = False
            
if __name__ == "__main__":
    game = KaamelottCrisisGame()
    if game.running:
        game.run()