"""
Système de particules visuelles pour le jeu Kaamelott Crisis Game.
Crée des effets visuels immersifs pour améliorer l'expérience.
"""

import pygame
import random
import math
from typing import List, Tuple

class Particle:
    """Représente une particule individuelle."""
    
    def __init__(self, x: float, y: float, vel_x: float, vel_y: float, 
                 color: Tuple[int, int, int], life: float, size: float = 2.0):
        self.x = x
        self.y = y
        self.vel_x = vel_x
        self.vel_y = vel_y
        self.color = color
        self.life = life
        self.max_life = life
        self.size = size
        self.gravity = 0.1
        self.alpha = 255
    
    def update(self, dt: float):
        """Met à jour la particule."""
        self.x += self.vel_x * dt
        self.y += self.vel_y * dt
        self.vel_y += self.gravity * dt
        
        self.life -= dt
        
        # Calculer l'alpha en fonction de la vie restante
        life_ratio = max(0, self.life / self.max_life)
        self.alpha = int(255 * life_ratio)
        
        return self.life > 0
    
    def draw(self, screen: pygame.Surface):
        """Dessine la particule."""
        if self.alpha > 0:
            # Créer une surface avec alpha pour la particule
            particle_surface = pygame.Surface((self.size * 2, self.size * 2), pygame.SRCALPHA)
            color_with_alpha = (*self.color, self.alpha)
            pygame.draw.circle(particle_surface, color_with_alpha, 
                             (int(self.size), int(self.size)), int(self.size))
            screen.blit(particle_surface, (int(self.x - self.size), int(self.y - self.size)))

class ParticleEmitter:
    """Émetteur de particules."""
    
    def __init__(self, x: float, y: float):
        self.x = x
        self.y = y
        self.particles: List[Particle] = []
        self.active = True
        self.emission_rate = 10  # particules par seconde
        self.emission_timer = 0
    
    def emit_burst(self, count: int, color: Tuple[int, int, int], 
                   speed_range: Tuple[float, float] = (50, 150),
                   angle_range: Tuple[float, float] = (0, 360),
                   life_range: Tuple[float, float] = (1.0, 3.0),
                   size_range: Tuple[float, float] = (1.0, 4.0)):
        """Émet un burst de particules."""
        for _ in range(count):
            angle = math.radians(random.uniform(*angle_range))
            speed = random.uniform(*speed_range)
            vel_x = math.cos(angle) * speed
            vel_y = math.sin(angle) * speed
            life = random.uniform(*life_range)
            size = random.uniform(*size_range)
            
            particle = Particle(self.x, self.y, vel_x, vel_y, color, life, size)
            self.particles.append(particle)
    
    def emit_continuous(self, dt: float, color: Tuple[int, int, int],
                       speed_range: Tuple[float, float] = (30, 80),
                       angle_range: Tuple[float, float] = (-20, 20)):
        """Émet des particules en continu."""
        if not self.active:
            return
        
        self.emission_timer += dt
        
        while self.emission_timer >= 1.0 / self.emission_rate:
            self.emission_timer -= 1.0 / self.emission_rate
            
            angle = math.radians(random.uniform(*angle_range) - 90)  # -90 pour aller vers le haut
            speed = random.uniform(*speed_range)
            vel_x = math.cos(angle) * speed
            vel_y = math.sin(angle) * speed
            life = random.uniform(2.0, 4.0)
            size = random.uniform(1.0, 3.0)
            
            particle = Particle(self.x, self.y, vel_x, vel_y, color, life, size)
            self.particles.append(particle)
    
    def update(self, dt: float):
        """Met à jour toutes les particules."""
        self.particles = [p for p in self.particles if p.update(dt)]
    
    def draw(self, screen: pygame.Surface):
        """Dessine toutes les particules."""
        for particle in self.particles:
            particle.draw(screen)
    
    def set_position(self, x: float, y: float):
        """Change la position de l'émetteur."""
        self.x = x
        self.y = y

class ParticleSystem:
    """Système de gestion des particules pour le jeu."""
    
    def __init__(self):
        self.emitters: List[ParticleEmitter] = []
        self.screen_width = 1920
        self.screen_height = 1080
        
        # Effets spéciaux
        self.magical_sparkles_active = False
        self.victory_celebration_active = False
        self.defeat_ashes_active = False
        
        # Émetteurs spéciaux
        self.magic_emitter = None
        self.victory_emitters = []
        self.defeat_emitter = None
    
    def update(self, dt: float):
        """Met à jour tous les émetteurs."""
        for emitter in self.emitters:
            emitter.update(dt)
        
        # Effets spéciaux
        if self.magical_sparkles_active and self.magic_emitter:
            self.magic_emitter.update(dt)
            # Émettre des étincelles magiques
            self.magic_emitter.emit_continuous(dt, (255, 215, 0), (20, 60), (-45, 45))
        
        if self.victory_celebration_active:
            for emitter in self.victory_emitters:
                emitter.update(dt)
        
        if self.defeat_ashes_active and self.defeat_emitter:
            self.defeat_emitter.update(dt)
            # Émettre des cendres qui tombent
            self.defeat_emitter.emit_continuous(dt, (128, 128, 128), (10, 30), (160, 200))
    
    def draw(self, screen: pygame.Surface):
        """Dessine toutes les particules."""
        for emitter in self.emitters:
            emitter.draw(screen)
        
        # Effets spéciaux
        if self.magical_sparkles_active and self.magic_emitter:
            self.magic_emitter.draw(screen)
        
        if self.victory_celebration_active:
            for emitter in self.victory_emitters:
                emitter.draw(screen)
        
        if self.defeat_ashes_active and self.defeat_emitter:
            self.defeat_emitter.draw(screen)
    
    def start_magical_sparkles(self, x: float, y: float):
        """Démarre l'effet d'étincelles magiques."""
        self.magical_sparkles_active = True
        if not self.magic_emitter:
            self.magic_emitter = ParticleEmitter(x, y)
        else:
            self.magic_emitter.set_position(x, y)
        self.magic_emitter.active = True
        self.magic_emitter.emission_rate = 15
    
    def stop_magical_sparkles(self):
        """Arrête l'effet d'étincelles magiques."""
        self.magical_sparkles_active = False
        if self.magic_emitter:
            self.magic_emitter.active = False
    
    def start_victory_celebration(self):
        """Démarre l'effet de célébration de victoire."""
        self.victory_celebration_active = True
        self.victory_emitters = []
        
        # Créer plusieurs émetteurs pour feux d'artifice
        for i in range(5):
            x = random.uniform(200, self.screen_width - 200)
            y = random.uniform(100, 300)
            emitter = ParticleEmitter(x, y)
            
            # Burst de particules colorées
            colors = [(255, 0, 0), (0, 255, 0), (0, 0, 255), (255, 255, 0), (255, 0, 255)]
            emitter.emit_burst(30, random.choice(colors), (100, 200), (0, 360), (2.0, 4.0))
            
            self.victory_emitters.append(emitter)
    
    def start_defeat_ashes(self):
        """Démarre l'effet de cendres de défaite."""
        self.defeat_ashes_active = True
        if not self.defeat_emitter:
            self.defeat_emitter = ParticleEmitter(self.screen_width / 2, -10)
        self.defeat_emitter.active = True
        self.defeat_emitter.emission_rate = 20
    
    def stop_defeat_ashes(self):
        """Arrête l'effet de cendres."""
        self.defeat_ashes_active = False
        if self.defeat_emitter:
            self.defeat_emitter.active = False
    
    def indicator_change_effect(self, x: float, y: float, change: int):
        """Effet visuel lors du changement d'indicateur."""
        emitter = ParticleEmitter(x, y)
        
        if change > 0:
            # Gain : particules vertes qui montent
            color = (0, 255, 0)
            angle_range = (-120, -60)  # Vers le haut
        else:
            # Perte : particules rouges qui tombent
            color = (255, 0, 0)
            angle_range = (60, 120)  # Vers le bas
        
        count = min(abs(change) * 5, 20)  # Proportionnel au changement
        emitter.emit_burst(count, color, (50, 100), angle_range, (1.5, 2.5))
        
        self.emitters.append(emitter)
        
        # Nettoyer les anciens émetteurs vides
        self.cleanup_empty_emitters()
    
    def decision_submission_effect(self, x: float, y: float):
        """Effet lors de la soumission d'une décision."""
        emitter = ParticleEmitter(x, y)
        
        # Burst de particules dorées
        emitter.emit_burst(15, (255, 215, 0), (40, 80), (0, 360), (1.0, 2.0))
        
        self.emitters.append(emitter)
    
    def mirror_activation_effect(self, x: float, y: float):
        """Effet spectaculaire lors de l'activation du Miroir de Merlin."""
        
        # Créer plusieurs émetteurs pour un effet complexe
        # 1. Spirale dorée principale
        main_emitter = ParticleEmitter(x, y)
        main_emitter.emit_burst(40, (255, 215, 0), (80, 150), (0, 360), (2.5, 4.0), (3.0, 6.0))
        
        # 2. Ondes d'énergie mystique (bleu/violet)
        mystical_colors = [(70, 130, 255), (138, 43, 226), (148, 0, 211), (75, 0, 130)]
        for i, color in enumerate(mystical_colors):
            emitter = ParticleEmitter(x, y)
            # Créer des ondes concentriques avec des délais
            angle_offset = i * 90  # Décaler chaque couleur
            emitter.emit_burst(25, color, (60, 120), (angle_offset, angle_offset + 360), (2.0, 3.5), (2.0, 5.0))
            self.emitters.append(emitter)
        
        # 3. Étincelles rapides et brillantes  
        sparkle_emitter = ParticleEmitter(x, y)
        sparkle_colors = [(255, 255, 255), (255, 255, 200), (200, 255, 255)]
        for color in sparkle_colors:
            sparkle_emitter.emit_burst(30, color, (100, 200), (0, 360), (1.0, 2.0), (1.0, 3.0))
        
        # 4. Particules flottantes dorées (effet de magie persistante)
        float_emitter = ParticleEmitter(x, y)
        float_emitter.emit_burst(20, (255, 223, 0), (20, 50), (-30, 30), (3.0, 5.0), (4.0, 7.0))
        
        # Ajouter tous les émetteurs
        self.emitters.extend([main_emitter, sparkle_emitter, float_emitter])
    
    def cleanup_empty_emitters(self):
        """Nettoie les émetteurs qui n'ont plus de particules."""
        self.emitters = [e for e in self.emitters if len(e.particles) > 0]
    
    def clear_all(self):
        """Supprime tous les effets de particules."""
        self.emitters.clear()
        self.magical_sparkles_active = False
        self.victory_celebration_active = False
        self.defeat_ashes_active = False
        self.victory_emitters.clear()

# Instance globale
particle_system = ParticleSystem()
