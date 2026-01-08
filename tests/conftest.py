"""
Pytest configuration and fixtures for Kaamelott Crisis Game tests.
"""

import sys
from pathlib import Path

import pytest

# Add App directory to path for imports
APP_DIR = Path(__file__).parent.parent / "App"
sys.path.insert(0, str(APP_DIR))


@pytest.fixture
def sample_indicators():
    """Fixture providing sample game indicators."""
    return {'sante': 3, 'argent': 3, 'renommee': 3}


@pytest.fixture
def sample_decisions():
    """Fixture providing sample team decisions."""
    return {
        'garde': "Déployer les archers sur les remparts",
        'chancellerie': "Rassurer le peuple avec un discours",
        'erudits': "Consulter les archives sur les dragons",
    }


@pytest.fixture
def sample_questions():
    """Fixture providing sample Table Ronde questions."""
    return [
        "Comment vaincre le dragon ?",
        "Où se cache-t-il ?"
    ]
