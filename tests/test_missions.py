"""
Tests for missions module.
"""

import pytest


class TestMissionRegistry:
    """Test mission registration and retrieval."""

    def test_available_missions_not_empty(self):
        """At least one mission should be available."""
        from missions import AVAILABLE_MISSIONS

        assert len(AVAILABLE_MISSIONS) > 0

    def test_get_mission_returns_valid_mission(self):
        """get_mission should return a valid mission object."""
        from missions import get_mission, BaseMission

        mission = get_mission("dragon_attack")
        assert isinstance(mission, BaseMission)

    def test_get_mission_fallback(self):
        """get_mission should return default for unknown ID."""
        from missions import get_mission, DragonAttackMission

        mission = get_mission("nonexistent_mission")
        assert isinstance(mission, DragonAttackMission)

    def test_all_missions_have_required_attributes(self):
        """All missions should have required attributes."""
        from missions import AVAILABLE_MISSIONS

        required_attrs = ['id', 'name', 'description', 'context', 'initial_indicators']

        for mission_id, mission in AVAILABLE_MISSIONS.items():
            for attr in required_attrs:
                assert hasattr(mission, attr), f"Mission {mission_id} missing {attr}"


class TestDragonAttackMission:
    """Test the tutorial dragon attack mission."""

    def test_dragon_mission_attributes(self):
        """Dragon mission should have correct attributes."""
        from missions import DragonAttackMission

        mission = DragonAttackMission()

        assert mission.id == "dragon_attack"
        assert "dragon" in mission.name.lower() or "dragon" in mission.description.lower()

    def test_dragon_mission_initial_indicators(self):
        """Dragon mission should have balanced initial indicators."""
        from missions import DragonAttackMission

        mission = DragonAttackMission()
        indicators = mission.initial_indicators

        assert 'sante' in indicators
        assert 'argent' in indicators
        assert 'renommee' in indicators

        # Tutorial mission should start balanced
        assert indicators['sante'] == indicators['argent'] == indicators['renommee']

    def test_dragon_mission_prompts_not_empty(self):
        """Dragon mission should have non-empty prompts."""
        from missions import DragonAttackMission

        mission = DragonAttackMission()

        assert len(mission.get_system_prompt_phase_1()) > 100
        assert len(mission.get_system_prompt_phase_2()) > 100
        assert len(mission.get_mirror_system_prompt()) > 100


class TestMissionPrompts:
    """Test mission prompt generation."""

    def test_prompts_contain_json_instructions(self):
        """Prompts should instruct LLM to return JSON."""
        from missions import AVAILABLE_MISSIONS

        for mission_id, mission in AVAILABLE_MISSIONS.items():
            prompt1 = mission.get_system_prompt_phase_1()
            prompt2 = mission.get_system_prompt_phase_2()
            mirror = mission.get_mirror_system_prompt()

            assert "JSON" in prompt1 or "json" in prompt1, f"{mission_id} phase1 missing JSON"
            assert "JSON" in prompt2 or "json" in prompt2, f"{mission_id} phase2 missing JSON"
            assert "JSON" in mirror or "json" in mirror, f"{mission_id} mirror missing JSON"

    def test_prompts_contain_indicator_names(self):
        """Phase prompts should reference all indicators."""
        from missions import AVAILABLE_MISSIONS

        indicators = ['sante', 'argent', 'renommee']

        for mission_id, mission in AVAILABLE_MISSIONS.items():
            prompt1 = mission.get_system_prompt_phase_1().lower()

            for indicator in indicators:
                assert indicator in prompt1, \
                    f"Mission {mission_id} prompt missing indicator {indicator}"

    def test_mirror_prompt_mentions_modes(self):
        """Mirror prompt should mention factual/hallucinatoire modes."""
        from missions import AVAILABLE_MISSIONS

        for mission_id, mission in AVAILABLE_MISSIONS.items():
            mirror = mission.get_mirror_system_prompt().lower()

            assert "factual" in mirror or "factuel" in mirror, \
                f"Mission {mission_id} mirror missing factual mode"
            assert "hallucinatoire" in mirror or "trompeur" in mirror, \
                f"Mission {mission_id} mirror missing hallucinatoire mode"


class TestMissionIndicators:
    """Test mission indicator configurations."""

    def test_all_missions_have_valid_indicators(self):
        """All missions should have indicators between 1 and 5."""
        from missions import AVAILABLE_MISSIONS

        for mission_id, mission in AVAILABLE_MISSIONS.items():
            indicators = mission.initial_indicators

            for key, value in indicators.items():
                assert 1 <= value <= 5, \
                    f"Mission {mission_id} has invalid {key}={value}"

    def test_crisis_missions_have_weakened_indicator(self):
        """Crisis missions (not tutorial) should have one weakened indicator."""
        from missions import AVAILABLE_MISSIONS

        crisis_missions = ['legend_crisis', 'famine_guard', 'scholars_bankruptcy', 'owl_fever']

        for mission_id in crisis_missions:
            if mission_id in AVAILABLE_MISSIONS:
                mission = AVAILABLE_MISSIONS[mission_id]
                indicators = list(mission.initial_indicators.values())

                # At least one indicator should be lower (crisis situation)
                assert min(indicators) < max(indicators), \
                    f"Crisis mission {mission_id} should have asymmetric indicators"
