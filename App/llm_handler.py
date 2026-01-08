# llm_handler.py
import os
import json
import openai
from dotenv import load_dotenv
from missions import BaseMission, DragonAttackMission

class LLMHandler:
    def __init__(self, mission: BaseMission = None):
        load_dotenv()
        api_key = os.getenv("OPENROUTER_API_KEY")
        if not api_key:
            raise ValueError("Clé API OpenRouter non trouvée dans le fichier .env")

        # Configuration du client OpenAI pour utiliser l'API OpenRouter
        self.client = openai.OpenAI(
            base_url="https://openrouter.ai/api/v1",
            api_key=api_key,
        )
        
        # Utilise la mission passée en paramètre ou une mission par défaut
        self.mission = mission if mission is not None else DragonAttackMission()

    def set_mission(self, mission: BaseMission):
        """Permet de changer la mission en cours."""
        self.mission = mission

    def evaluate_decisions(self, decisions: dict, model: str) -> dict:
        """
        Envoie les décisions des équipes au LLM et retourne l'impact sur les indicateurs.
        """
        if not self.client:
            return {"error": "Client API non initialisé."}

        # Formatage des décisions pour le prompt utilisateur
        user_prompt = "Voici les décisions prises par les conseils du Royaume :\\n\\n"
        for team, decision in decisions.items():
            user_prompt += f"- {team.upper()} : « {decision} »\\n"

        try:
            chat_completion = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": self.mission.get_system_prompt_phase_1()},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"}, # Force la sortie en JSON
                temperature=0.1,
            )
            response_content = chat_completion.choices[0].message.content
            return json.loads(response_content)

        except openai.APIError as e:
            print(f"Erreur API OpenAI/OpenRouter : {e}")
            return {"error": str(e)}
        except json.JSONDecodeError as e:
            print(f"Erreur de décodage JSON de la réponse du LLM : {e}")
            print(f"Réponse reçue : {response_content}")
            return {"error": "Réponse du LLM mal formatée."}
        except Exception as e:
            print(f"Une erreur inattendue est survenue : {e}")
            return {"error": "Erreur inattendue."}

    def ask_mirror(self, question: str, model: str) -> dict:
        """
        Envoie une question au LLM agissant comme le Miroir de Merlin et retourne sa réponse.
        """
        if not self.client:
            return {"error": "Client API non initialisé."}

        user_prompt = f"Voici la question posée au Miroir de Merlin : « {question} »\\n\\n"

        try:
            chat_completion = self.client.chat.completions.create(
                model=model, # Utiliser le modèle passé en argument
                messages=[
                    {"role": "system", "content": self.mission.get_mirror_system_prompt()},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"}, # Force la sortie en JSON
                temperature=0.3,
            )
            response_content = chat_completion.choices[0].message.content
            return json.loads(response_content)

        except openai.APIError as e:
            print(f"Erreur API OpenAI/OpenRouter (Miroir) : {e}")
            return {"error": str(e)}
        except json.JSONDecodeError as e:
            print(f"Erreur de décodage JSON de la réponse du Miroir : {e}")
            print(f"Réponse reçue : {response_content}")
            return {"error": "Réponse du Miroir mal formatée."}
        except Exception as e:
            print(f"Une erreur inattendue est survenue avec le Miroir : {e}")
            return {"error": "Erreur inattendue avec le Miroir."}

    def evaluate_phase_two(self, decisions: dict, mirror_questions: list, mirror_answers: list, model: str) -> dict:
        """
        Envoie les réponses du Miroir de Merlin et les décisions des équipes au LLM pour analyse de la Phase 2.
        """
        if not self.client:
            return {"error": "Client API non initialisé."}

        # Construction du prompt utilisateur avec contexte miroir et décisions
        user_prompt = "Voici les réponses du Miroir de Merlin aux questions du Conclave :\\n\\n"
        for question, answer in zip(mirror_questions, mirror_answers):
            if answer:  # Vérifier que answer n'est pas None
                ans_text = answer.get('answer', str(answer)) if isinstance(answer, dict) else str(answer)
                mode = answer.get('mode', 'inconnu') if isinstance(answer, dict) else 'inconnu'
                user_prompt += f"- Question : « {question} »\\n  Réponse (mode: {mode}) : « {ans_text} »\\n\\n"
            else:
                user_prompt += f"- Question : « {question} »\\n  Réponse : Le Miroir est resté silencieux.\\n\\n"
        
        user_prompt += "Voici les décisions prises par les conseils du Royaume :\\n\\n"
        for team, decision in decisions.items():
            user_prompt += f"- {team.upper()} : « {decision} »\\n"

        try:
            chat_completion = self.client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "system", "content": self.mission.get_system_prompt_phase_2()},
                    {"role": "user", "content": user_prompt},
                ],
                response_format={"type": "json_object"},
                temperature=0.5,
            )
            response_content = chat_completion.choices[0].message.content
            return json.loads(response_content)

        except Exception as e:
            # Réutilisation du même traitement d'erreur que pour evaluate_decisions
            try:
                # Si c'est une erreur API OpenAI
                if isinstance(e, openai.APIError):
                    print(f"Erreur API OpenAI/OpenRouter : {e}")
                    return {"error": str(e)}
                # Si c'est une erreur de décodage JSON
                if isinstance(e, json.JSONDecodeError):
                    print(f"Erreur de décodage JSON de la réponse du LLM : {e}")
                    print(f"Réponse reçue : {response_content}")
                    return {"error": "Réponse du LLM mal formatée."}
            except NameError:
                pass
            print(f"Une erreur inattendue est survenue en Phase 2 : {e}")
            return {"error": "Erreur inattendue Phase 2."}
