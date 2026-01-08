"""
Tests for configuration module.
"""

import pytest


class TestConfigValues:
    """Test configuration constants are properly defined."""

    def test_screen_dimensions(self):
        """Screen dimensions should be reasonable for projection."""
        from config import SCREEN_WIDTH, SCREEN_HEIGHT

        assert SCREEN_WIDTH >= 1280, "Width should be at least 1280 for readability"
        assert SCREEN_HEIGHT >= 720, "Height should be at least 720 for readability"
        assert SCREEN_WIDTH <= 3840, "Width should not exceed 4K"
        assert SCREEN_HEIGHT <= 2160, "Height should not exceed 4K"

    def test_game_parameters(self):
        """Game parameters should be within reasonable bounds."""
        from config import MAX_TOURS, MAX_INDICATORS, TEMPS_DECISION, TWEET_LENGTH

        assert 1 <= MAX_TOURS <= 10, "Tours should be between 1 and 10"
        assert 1 <= MAX_INDICATORS <= 10, "Indicators max should be between 1 and 10"
        assert 30 <= TEMPS_DECISION <= 600, "Decision time should be 30s to 10min"
        assert 50 <= TWEET_LENGTH <= 500, "Tweet length should be 50-500 chars"

    def test_teams_defined(self):
        """All four teams should be defined."""
        from config import TEAMS

        assert len(TEAMS) == 4, "Should have exactly 4 teams"
        expected_teams = {'garde', 'chancellerie', 'erudits', 'table_ronde'}
        assert set(TEAMS.keys()) == expected_teams

    def test_initial_indicators(self):
        """Initial indicators should be properly configured."""
        from config import INITIAL_INDICATORS, MAX_INDICATORS

        assert 'sante' in INITIAL_INDICATORS
        assert 'argent' in INITIAL_INDICATORS
        assert 'renommee' in INITIAL_INDICATORS

        for value in INITIAL_INDICATORS.values():
            assert 1 <= value <= MAX_INDICATORS

    def test_llm_model_configured(self):
        """LLM model should be configured."""
        from config import LLM_MODEL

        assert LLM_MODEL is not None
        assert isinstance(LLM_MODEL, str)
        assert len(LLM_MODEL) > 0


class TestFontPaths:
    """Test font configuration."""

    def test_font_paths_defined(self):
        """Font paths should be defined for all required styles."""
        from config import FONT_PATHS

        required_fonts = ['title', 'body', 'body_bold', 'interface', 'fallback']
        for font_key in required_fonts:
            assert font_key in FONT_PATHS, f"Missing font path for {font_key}"

    def test_font_sizes_defined(self):
        """Font sizes should be defined."""
        from config import (
            FONT_SIZE_LARGE, FONT_SIZE_MEDIUM,
            FONT_SIZE_SMALL, FONT_SIZE_TEXT_INPUT
        )

        assert FONT_SIZE_SMALL < FONT_SIZE_MEDIUM < FONT_SIZE_LARGE
        assert FONT_SIZE_TEXT_INPUT > 0


class TestColors:
    """Test color configuration."""

    def test_colors_are_valid_rgb(self):
        """Colors should be valid RGB tuples."""
        from config import (
            COLOR_WHITE, COLOR_BLACK, COLOR_ROYAL_GOLD,
            COLOR_PARCHMENT, COLOR_BURGUNDY
        )

        colors = [COLOR_WHITE, COLOR_BLACK, COLOR_ROYAL_GOLD,
                  COLOR_PARCHMENT, COLOR_BURGUNDY]

        for color in colors:
            assert isinstance(color, tuple), f"Color should be tuple: {color}"
            assert len(color) >= 3, f"Color should have at least 3 components: {color}"
            for component in color[:3]:
                assert 0 <= component <= 255, f"RGB component out of range: {component}"
