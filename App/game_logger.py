"""
Système de logs détaillés pour le jeu Kaamelott Crisis Game.
Enregistre toutes les actions, décisions et événements de la partie.
"""

import json
import time
import os
from datetime import datetime
from typing import Dict, List, Any, Optional

class GameLogger:
    """Gestionnaire de logs détaillés pour les parties."""
    
    def __init__(self, logs_dir: str = "logs"):
        """Initialise le système de logs."""
        self.logs_dir = logs_dir
        self.current_session = None
        self.session_data = {}
        
        # Créer le dossier de logs s'il n'existe pas
        if not os.path.exists(logs_dir):
            os.makedirs(logs_dir)
    
    def start_session(self, mission_id: str, mission_name: str) -> str:
        """Démarre une nouvelle session de jeu."""
        timestamp = datetime.now()
        session_id = f"session_{timestamp.strftime('%Y%m%d_%H%M%S')}"
        
        self.current_session = session_id
        self.session_data = {
            "session_id": session_id,
            "start_time": timestamp.isoformat(),
            "mission": {
                "id": mission_id,
                "name": mission_name
            },
            "events": [],
            "turns": [],
            "final_result": None,
            "end_time": None
        }
        
        self.log_event("SESSION_START", {
            "mission_id": mission_id,
            "mission_name": mission_name
        })
        
        return session_id
    
    def log_event(self, event_type: str, data: Dict[str, Any], turn: int = None):
        """Enregistre un événement avec timestamp."""
        if not self.current_session:
            return
        
        event = {
            "timestamp": datetime.now().isoformat(),
            "type": event_type,
            "turn": turn,
            "data": data
        }
        
        self.session_data["events"].append(event)
        
        # Log console optionnel pour debug
        print(f"[LOG] {event_type}: {data}")
    
    def log_turn_start(self, turn_number: int, indicators: Dict[str, int]):
        """Enregistre le début d'un tour."""
        self.log_event("TURN_START", {
            "turn_number": turn_number,
            "indicators": indicators.copy()
        }, turn_number)
    
    def log_team_decision(self, turn: int, team: str, decision: str):
        """Enregistre la décision d'une équipe."""
        self.log_event("TEAM_DECISION", {
            "team": team,
            "decision": decision
        }, turn)
    
    def log_table_ronde_questions(self, turn: int, questions: List[str]):
        """Enregistre les questions de la Table Ronde."""
        self.log_event("TABLE_RONDE_QUESTIONS", {
            "questions": questions
        }, turn)
    
    def log_mirror_answers(self, turn: int, answers: List[str]):
        """Enregistre les réponses du Miroir de Merlin."""
        self.log_event("MIRROR_ANSWERS", {
            "answers": answers
        }, turn)
    
    def log_llm_processing(self, turn: int, processing_type: str, result: Dict[str, Any]):
        """Enregistre le traitement LLM et ses résultats."""
        self.log_event("LLM_PROCESSING", {
            "processing_type": processing_type,
            "result": result
        }, turn)
    
    def log_indicators_change(self, turn: int, previous: Dict[str, int], current: Dict[str, int]):
        """Enregistre les changements d'indicateurs."""
        changes = {}
        for key in current:
            if key in previous:
                change = current[key] - previous[key]
                if change != 0:
                    changes[key] = {
                        "previous": previous[key],
                        "current": current[key],
                        "change": change
                    }
        
        if changes:
            self.log_event("INDICATORS_CHANGE", {
                "changes": changes,
                "total_indicators": current.copy()
            }, turn)
    
    def log_game_state_change(self, from_state: str, to_state: str, turn: int = None):
        """Enregistre les changements d'état du jeu."""
        self.log_event("STATE_CHANGE", {
            "from": from_state,
            "to": to_state
        }, turn)
    
    def log_game_over(self, reason: str, lost_indicator: str = None, turn: int = None):
        """Enregistre une défaite."""
        self.log_event("GAME_OVER", {
            "reason": reason,
            "lost_indicator": lost_indicator,
            "final_turn": turn
        }, turn)
    
    def log_game_victory(self, final_score: Dict[str, Any], turn: int = None):
        """Enregistre une victoire."""
        self.log_event("GAME_VICTORY", {
            "final_score": final_score,
            "completed_turns": turn
        }, turn)
    
    def complete_turn(self, turn_number: int, turn_data: Dict[str, Any]):
        """Termine un tour et enregistre le récapitulatif."""
        turn_summary = {
            "turn_number": turn_number,
            "start_time": None,
            "end_time": datetime.now().isoformat(),
            "data": turn_data
        }
        
        # Retrouver l'heure de début du tour
        for event in reversed(self.session_data["events"]):
            if event.get("type") == "TURN_START" and event.get("turn") == turn_number:
                turn_summary["start_time"] = event["timestamp"]
                break
        
        self.session_data["turns"].append(turn_summary)
        
        self.log_event("TURN_COMPLETE", {
            "turn_number": turn_number,
            "summary": turn_data
        }, turn_number)
    
    def end_session(self, final_result: Dict[str, Any] = None):
        """Termine la session et sauvegarde les logs."""
        if not self.current_session:
            return
        
        self.session_data["end_time"] = datetime.now().isoformat()
        self.session_data["final_result"] = final_result
        
        self.log_event("SESSION_END", {
            "final_result": final_result
        })
        
        # Sauvegarder dans un fichier JSON
        filename = f"{self.current_session}.json"
        filepath = os.path.join(self.logs_dir, filename)
        
        try:
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(self.session_data, f, indent=2, ensure_ascii=False)
            
            print(f"[LOG] Session sauvegardée: {filepath}")
        except Exception as e:
            print(f"[LOG ERROR] Impossible de sauvegarder: {e}")
        
        # Générer un résumé texte lisible
        self._generate_readable_summary()
        
        self.current_session = None
        self.session_data = {}
    
    def _generate_readable_summary(self):
        """Génère un résumé texte lisible de la session."""
        if not self.current_session:
            return
        
        summary_lines = []
        summary_lines.append("=" * 60)
        summary_lines.append(f"RAPPORT DE PARTIE - {self.session_data['mission']['name']}")
        summary_lines.append("=" * 60)
        summary_lines.append("")
        
        summary_lines.append(f"Session: {self.current_session}")
        summary_lines.append(f"Début: {self.session_data['start_time']}")
        summary_lines.append(f"Fin: {self.session_data['end_time']}")
        summary_lines.append("")
        
        # Résumé par tour
        for turn in self.session_data["turns"]:
            summary_lines.append(f"--- TOUR {turn['turn_number']} ---")
            
            # Trouver les événements de ce tour
            turn_events = [e for e in self.session_data["events"] if e.get("turn") == turn['turn_number']]
            
            for event in turn_events:
                if event["type"] == "TEAM_DECISION":
                    summary_lines.append(f"  {event['data']['team']}: {event['data']['decision']}")
                elif event["type"] == "TABLE_RONDE_QUESTIONS":
                    summary_lines.append(f"  Questions Table Ronde:")
                    for i, q in enumerate(event['data']['questions'], 1):
                        summary_lines.append(f"    {i}. {q}")
                elif event["type"] == "MIRROR_ANSWERS":
                    summary_lines.append(f"  Réponses du Miroir:")
                    for i, a in enumerate(event['data']['answers'], 1):
                        summary_lines.append(f"    {i}. {a}")
                elif event["type"] == "INDICATORS_CHANGE":
                    summary_lines.append(f"  Changements d'indicateurs:")
                    for indicator, change in event['data']['changes'].items():
                        summary_lines.append(f"    {indicator}: {change['previous']} → {change['current']} ({change['change']:+d})")
            
            summary_lines.append("")
        
        # Résultat final
        if self.session_data["final_result"]:
            summary_lines.append("--- RÉSULTAT FINAL ---")
            result = self.session_data["final_result"]
            for key, value in result.items():
                summary_lines.append(f"{key}: {value}")
        
        # Sauvegarder le résumé
        summary_filename = f"{self.current_session}_summary.txt"
        summary_filepath = os.path.join(self.logs_dir, summary_filename)
        
        try:
            with open(summary_filepath, 'w', encoding='utf-8') as f:
                f.write('\n'.join(summary_lines))
            
            print(f"[LOG] Résumé sauvegardé: {summary_filepath}")
        except Exception as e:
            print(f"[LOG ERROR] Impossible de sauvegarder le résumé: {e}")
    
    def get_session_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques de la session actuelle."""
        if not self.current_session:
            return {}
        
        return {
            "session_id": self.current_session,
            "events_count": len(self.session_data["events"]),
            "turns_count": len(self.session_data["turns"]),
            "mission": self.session_data["mission"],
            "duration": self._calculate_duration()
        }
    
    def _calculate_duration(self) -> str:
        """Calcule la durée de la session."""
        if not self.session_data.get("start_time"):
            return "0"

        start = datetime.fromisoformat(self.session_data["start_time"])
        end_time = self.session_data.get("end_time")
        if end_time:
            end = datetime.fromisoformat(end_time)
        else:
            end = datetime.now()

        duration = end - start
        return str(duration).split('.')[0]  # Enlever les microsecondes

# Instance globale
game_logger = GameLogger()
