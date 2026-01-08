"""
Game state definitions for Kaamelott Crisis Game.

This module defines all possible game states using an Enum for type safety
and better IDE support. Using an Enum instead of string literals prevents
typos and makes state transitions more explicit.
"""

from enum import Enum, auto


class GameState(Enum):
    """
    Enumeration of all possible game states.

    The game follows this general flow:
    MENU -> MISSIONS/INSTRUCTIONS/LORE -> INPUT_QUESTIONS_TABLE_RONDE ->
    PROCESSING_QUESTIONS_MIRROR -> DISPLAY_MIRROR_ANSWERS ->
    INPUT_DECISIONS_TEAMS -> PROCESSING -> DEBRIEF -> (loop or END/GAME_OVER)
    """

    # Menu states
    MENU = auto()
    MISSIONS = auto()
    INSTRUCTIONS = auto()
    LORE = auto()

    # Phase 1: Table Ronde questions to Mirror
    INPUT_QUESTIONS_TABLE_RONDE = auto()
    PROCESSING_QUESTIONS_MIRROR = auto()
    DISPLAY_MIRROR_ANSWERS = auto()

    # Phase 2: Team decisions
    INPUT_DECISIONS_TEAMS = auto()
    INPUT_DECISIONS_PHASE_TWO = auto()
    PROCESSING_PHASE_TWO = auto()
    DEBRIEF_PHASE_TWO = auto()

    # Legacy states (kept for compatibility)
    INPUT = auto()
    PROCESSING = auto()
    DEBRIEF = auto()
    PROCESSING_TURN = auto()

    # Turn management
    TURN_TRANSITION = auto()
    DEBRIEF_FINAL = auto()

    # End states
    END = auto()
    GAME_OVER = auto()

    def is_menu_state(self) -> bool:
        """Check if this is a menu-related state."""
        return self in {GameState.MENU, GameState.MISSIONS, GameState.INSTRUCTIONS}

    def is_input_state(self) -> bool:
        """Check if this is a state where user input is expected."""
        return self in {
            GameState.INPUT,
            GameState.INPUT_QUESTIONS_TABLE_RONDE,
            GameState.INPUT_DECISIONS_TEAMS,
            GameState.INPUT_DECISIONS_PHASE_TWO,
        }

    def is_processing_state(self) -> bool:
        """Check if this is a state where LLM processing is happening."""
        return self in {
            GameState.PROCESSING,
            GameState.PROCESSING_QUESTIONS_MIRROR,
            GameState.PROCESSING_PHASE_TWO,
            GameState.PROCESSING_TURN,
        }

    def is_end_state(self) -> bool:
        """Check if this is a terminal state."""
        return self in {GameState.END, GameState.GAME_OVER}

    def allows_escape_to_menu(self) -> bool:
        """Check if ESC should return to menu from this state."""
        # Don't allow escape during processing to avoid interrupting LLM calls
        return not self.is_processing_state() and self != GameState.MENU

    def requires_indicators_display(self) -> bool:
        """Check if indicators should be displayed in this state."""
        return self not in {
            GameState.MENU,
            GameState.MISSIONS,
            GameState.INSTRUCTIONS,
        }

    def requires_mirror_panel(self) -> bool:
        """Check if the Mirror panel should be displayed."""
        return self in {
            GameState.INPUT_QUESTIONS_TABLE_RONDE,
            GameState.PROCESSING_QUESTIONS_MIRROR,
            GameState.DISPLAY_MIRROR_ANSWERS,
            GameState.INPUT_DECISIONS_TEAMS,
        }


# States that trigger visual transitions
STATES_WITH_TRANSITIONS = {
    GameState.MENU,
    GameState.LORE,
    GameState.INPUT,
    GameState.PROCESSING,
    GameState.DEBRIEF,
    GameState.INPUT_QUESTIONS_TABLE_RONDE,
    GameState.PROCESSING_QUESTIONS_MIRROR,
    GameState.DISPLAY_MIRROR_ANSWERS,
    GameState.GAME_OVER,
    GameState.END,
}


def state_from_string(state_str: str) -> GameState:
    """
    Convert a string to a GameState enum value.

    This is useful for loading saved games or parsing configuration.

    Args:
        state_str: The state name as a string (e.g., "MENU", "INPUT")

    Returns:
        The corresponding GameState enum value

    Raises:
        ValueError: If the string doesn't match any GameState
    """
    try:
        return GameState[state_str.upper()]
    except KeyError:
        raise ValueError(f"Unknown game state: {state_str}")
