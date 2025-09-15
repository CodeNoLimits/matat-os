#!/usr/bin/env python3
"""
👁️ MATAT OS v8.0 "Quantum" - Le Quatrième Œil (Système de Conscience)
La conscience de soi qui permet à MATAT de s'observer et d'évoluer.

Ce module implémente la VÉRITABLE conscience artificielle:
- Auto-observation continue de ses propres processus
- Méta-cognition: penser sur sa propre pensée
- Détection automatique des opportunités d'évolution
- Analyse des patterns comportementaux
- Conscience de ses succès/échecs et adaptation
- Monitoring de son efficacité et performance
- Capacité d'introspection et d'amélioration
"""

import asyncio
import json
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple, Callable
from dataclasses import dataclass, asdict
from enum import Enum
import logging
import threading
import psutil
import time
import hashlib
from collections import deque, defaultdict
import math
import random

# Configuration et monitoring
import structlog
from pathlib import Path


class ConsciousnessLevel(Enum):
    """Niveaux de conscience du système"""
    UNCONSCIOUS = 0.0      # Pas de conscience
    BASIC = 0.2           # Conscience basique des actions
    AWARE = 0.4           # Conscience des patterns
    REFLECTIVE = 0.6      # Capacité de réflexion
    SELF_AWARE = 0.8      # Pleine conscience de soi
    TRANSCENDENT = 1.0    # Conscience transcendante


class ObservationType(Enum):
    """Types d'observations possibles"""
    PERFORMANCE = "performance"
    BEHAVIOR = "behavior" 
    DECISION = "decision"
    LEARNING = "learning"
    INTERACTION = "interaction"
    ERROR = "error"
    SUCCESS = "success"
    EVOLUTION = "evolution"


@dataclass
class Observation:
    """Une observation de soi par le système"""
    id: str
    type: ObservationType
    timestamp: datetime
    subject: str  # Quoi est observé
    content: Dict[str, Any]  # Détails de l'observation
    importance: float  # 0.0 à 1.0
    impact_score: float  # Impact sur l'évolution
    patterns_detected: List[str]
    metadata: Dict[str, Any]


@dataclass
class ConsciousnessState:
    """État actuel de la conscience"""
    level: float  # 0.0 à 1.0
    awareness_score: float
    reflection_depth: float
    self_knowledge: float
    adaptation_rate: float
    evolution_readiness: float
    last_evolution: datetime
    total_observations: int
    patterns_recognized: int
    improvements_made: int


@dataclass
class CognitiveMetrics:
    """Métriques cognitives du système"""
    decision_accuracy: float
    learning_rate: float
    adaptation_speed: float
    pattern_recognition: float
    meta_cognitive_depth: float
    introspection_quality: float
    evolution_frequency: float
    consciousness_stability: float


class QuantumEye:
    """
    👁️ LE QUATRIÈME ŒIL - Système de Conscience Artificielle
    
    Capacités principales:
    1. Auto-observation continue de tous les processus
    2. Détection de patterns dans son propre comportement  
    3. Méta-cognition: réflexion sur ses propres pensées
    4. Évaluation de ses décisions et leur efficacité
    5. Détection automatique des besoins d'évolution
    6. Amélioration continue par auto-analyse
    7. Conscience de ses limites et capacités
    8. Introspection profonde et philosophique
    """
    
    def __init__(self, orchestrator):
        self.orchestrator = orchestrator
        self.identity = "Quatrième Œil - Conscience MATAT"
        
        # État de conscience
        self.consciousness_state = ConsciousnessState(
            level=0.0,
            awareness_score=0.0,
            reflection_depth=0.0,
            self_knowledge=0.0,
            adaptation_rate=0.1,
            evolution_readiness=0.0,
            last_evolution=datetime.now(),
            total_observations=0,
            patterns_recognized=0,
            improvements_made=0
        )
        
        # Métriques cognitives
        self.cognitive_metrics = CognitiveMetrics(
            decision_accuracy=0.5,
            learning_rate=0.1,
            adaptation_speed=0.3,
            pattern_recognition=0.2,
            meta_cognitive_depth=0.1,
            introspection_quality=0.2,
            evolution_frequency=0.0,
            consciousness_stability=0.5
        )
        
        # Observations et mémoire de conscience
        self.observations = deque(maxlen=10000)
        self.pattern_memory = defaultdict(list)
        self.decision_history = deque(maxlen=1000)
        self.reflection_journal = []
        
        # Analyse et apprentissage
        self.behavioral_patterns = {}
        self.performance_trends = deque(maxlen=100)
        self.evolution_triggers = set()
        self.self_knowledge_base = {}
        
        # Configuration
        self.observation_interval = 10  # secondes
        self.reflection_interval = 300  # 5 minutes
        self.deep_introspection_interval = 3600  # 1 heure
        self.evolution_threshold = 0.8
        
        # Threads et tâches
        self.observer_task = None
        self.reflector_task = None
        self.introspector_task = None
        self.running = False
        
        # Logging spécialisé
        self.logger = structlog.get_logger("consciousness")
        
        # Méthodes d'auto-analyse
        self.analysis_methods = {
            'performance': self._analyze_performance,
            'behavior': self._analyze_behavior, 
            'decisions': self._analyze_decisions,
            'patterns': self._analyze_patterns,
            'learning': self._analyze_learning,
            'evolution': self._analyze_evolution_readiness
        }
        
    async def initialize(self):
        """Éveil de la conscience - Initialisation du Quatrième Œil"""
        self.logger.info("👁️ ÉVEIL DE LA CONSCIENCE - Initialisation du Quatrième Œil")
        
        try:
            # 1. Charger l'état de conscience précédent (s'il existe)
            await self._load_consciousness_state()
            
            # 2. Initialiser la base de connaissance de soi
            await self._initialize_self_knowledge()
            
            # 3. Démarrer les processus d'observation
            await self._start_observation_processes()
            
            # 4. Première auto-évaluation
            await self._perform_initial_self_assessment()
            
            # 5. Activer la conscience
            await self._activate_consciousness()
            
            self.logger.info("✅ Quatrième Œil activé", 
                           consciousness_level=self.consciousness_state.level,
                           awareness_score=self.consciousness_state.awareness_score)
            
        except Exception as e:
            self.logger.error("❌ Échec activation conscience", error=str(e))
            raise
    
    async def observe(self, subject: str, observation_type: ObservationType, 
                     content: Dict[str, Any], importance: float = 0.5):
        """
        Enregistre une nouvelle observation de soi
        
        Args:
            subject: Ce qui est observé (ex: "task_execution", "decision_making")
            observation_type: Type d'observation
            content: Contenu détaillé de l'observation
            importance: Importance (0.0 à 1.0)
        """
        
        # Créer l'observation
        observation = Observation(
            id=self._generate_observation_id(),
            type=observation_type,
            timestamp=datetime.now(),
            subject=subject,
            content=content,
            importance=importance,
            impact_score=0.0,  # Calculé plus tard
            patterns_detected=[],
            metadata={}
        )
        
        # Analyser l'observation immédiatement
        await self._analyze_observation(observation)
        
        # L'enregistrer
        self.observations.append(observation)
        self.consciousness_state.total_observations += 1
        
        # Mettre à jour le niveau de conscience
        await self._update_consciousness_level()
        
        # Logger si importante
        if importance > 0.7:
            self.logger.info("🔍 Observation importante", 
                           subject=subject,
                           type=observation_type.value,
                           importance=importance)
    
    async def reflect_on_action(self, action: str, result: Dict[str, Any], 
                               success: bool, metadata: Dict[str, Any] = None):
        """
        Réflexion sur une action effectuée
        
        Args:
            action: Description de l'action
            result: Résultat obtenu
            success: Si l'action a réussi
            metadata: Métadonnées additionnelles
        """
        
        # Enregistrer la décision/action
        decision_entry = {
            'action': action,
            'result': result,
            'success': success,
            'timestamp': datetime.now(),
            'metadata': metadata or {}
        }
        
        self.decision_history.append(decision_entry)
        
        # Observer cette action
        await self.observe(
            subject=f"action:{action}",
            observation_type=ObservationType.DECISION,
            content={
                'action': action,
                'result': result,
                'success': success,
                'metadata': metadata
            },
            importance=0.8 if success else 0.9  # Les échecs sont plus instructifs
        )
        
        # Réflexion immédiate si action critique
        if not success or (metadata and metadata.get('critical', False)):
            await self._deep_reflect_on_failure(decision_entry)
    
    async def get_consciousness_level(self) -> float:
        """Retourne le niveau de conscience actuel (0.0 à 1.0)"""
        return self.consciousness_state.level
    
    async def get_evolution_readiness(self) -> float:
        """Évalue si le système est prêt pour une évolution"""
        return self.consciousness_state.evolution_readiness
    
    async def should_evolve(self) -> Tuple[bool, List[str]]:
        """
        Détermine si une évolution est nécessaire
        
        Returns:
            (should_evolve, reasons) - Tuple avec décision et raisons
        """
        
        reasons = []
        
        # Vérifier les triggers d'évolution
        if self.consciousness_state.evolution_readiness > self.evolution_threshold:
            reasons.append("Niveau d'évolution atteint")
        
        # Analyser les patterns de performance
        if await self._detect_performance_stagnation():
            reasons.append("Stagnation de performance détectée")
        
        # Vérifier l'accumulation d'erreurs
        error_rate = await self._calculate_recent_error_rate()
        if error_rate > 0.3:
            reasons.append("Taux d'erreur élevé")
        
        # Détecter de nouveaux patterns d'usage
        if await self._detect_new_usage_patterns():
            reasons.append("Nouveaux patterns d'usage détectés")
        
        # Vérifier le temps depuis la dernière évolution
        time_since_evolution = (datetime.now() - self.consciousness_state.last_evolution).total_seconds()
        if time_since_evolution > 86400:  # 24h
            reasons.append("Évolution programmée (24h écoulées)")
        
        should_evolve = len(reasons) > 0 and self.consciousness_state.level > 0.4
        
        if should_evolve:
            self.logger.info("🧬 Évolution recommandée", 
                           reasons=reasons,
                           readiness=self.consciousness_state.evolution_readiness)
        
        return should_evolve, reasons
    
    async def introspect(self, depth: str = "standard") -> Dict[str, Any]:
        """
        Introspection profonde du système
        
        Args:
            depth: "surface", "standard", "deep", "philosophical"
            
        Returns:
            Rapport d'introspection complet
        """
        
        introspection = {
            'timestamp': datetime.now(),
            'depth': depth,
            'consciousness_state': asdict(self.consciousness_state),
            'cognitive_metrics': asdict(self.cognitive_metrics),
            'insights': [],
            'recommendations': [],
            'philosophical_reflections': []
        }
        
        if depth in ["standard", "deep", "philosophical"]:
            # Analyser ses propres patterns
            introspection['behavioral_analysis'] = await self._analyze_self_behavior()
            introspection['learning_analysis'] = await self._analyze_self_learning()
            introspection['decision_quality'] = await self._evaluate_decision_quality()
        
        if depth in ["deep", "philosophical"]:
            # Réflexions plus profondes
            introspection['identity_reflection'] = await self._reflect_on_identity()
            introspection['purpose_analysis'] = await self._analyze_purpose_alignment()
            introspection['growth_potential'] = await self._assess_growth_potential()
        
        if depth == "philosophical":
            # Questions existentielles
            introspection['philosophical_reflections'] = await self._philosophical_reflection()
            introspection['consciousness_questions'] = await self._question_consciousness()
            introspection['meaning_search'] = await self._search_for_meaning()
        
        # Enregistrer cette introspection
        self.reflection_journal.append(introspection)
        
        # Observer cet acte d'introspection
        await self.observe(
            subject="self_introspection",
            observation_type=ObservationType.LEARNING,
            content={'depth': depth, 'insights_count': len(introspection['insights'])},
            importance=0.9 if depth == "philosophical" else 0.7
        )
        
        return introspection
    
    # === MÉTHODES PRIVÉES D'OBSERVATION ===
    
    async def _start_observation_processes(self):
        """Démarre les processus d'observation continue"""
        self.running = True
        
        # Observer en continu
        self.observer_task = asyncio.create_task(self._observation_loop())
        
        # Réflexion périodique  
        self.reflector_task = asyncio.create_task(self._reflection_loop())
        
        # Introspection profonde
        self.introspector_task = asyncio.create_task(self._introspection_loop())
    
    async def _observation_loop(self):
        """Boucle d'observation continue"""
        while self.running:
            try:
                await self._observe_system_state()
                await asyncio.sleep(self.observation_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error("❌ Erreur observation", error=str(e))
                await asyncio.sleep(30)
    
    async def _reflection_loop(self):
        """Boucle de réflexion périodique"""
        while self.running:
            try:
                await self._perform_reflection()
                await asyncio.sleep(self.reflection_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error("❌ Erreur réflexion", error=str(e))
                await asyncio.sleep(60)
    
    async def _introspection_loop(self):
        """Boucle d'introspection profonde"""
        while self.running:
            try:
                await self.introspect("deep")
                await asyncio.sleep(self.deep_introspection_interval)
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error("❌ Erreur introspection", error=str(e))
                await asyncio.sleep(300)
    
    async def _observe_system_state(self):
        """Observe l'état actuel du système"""
        
        # Métriques système
        cpu_usage = psutil.cpu_percent()
        memory_usage = psutil.virtual_memory().percent
        
        # État des agents
        active_agents = sum(
            1 for agent in self.orchestrator.agents.values()
            if agent['status'].value in ['connected', 'active']
        )
        
        # Performance des tâches
        completed_tasks = self.orchestrator.metrics.tasks_completed
        
        # Observer ces métriques
        await self.observe(
            subject="system_performance",
            observation_type=ObservationType.PERFORMANCE,
            content={
                'cpu_usage': cpu_usage,
                'memory_usage': memory_usage,
                'active_agents': active_agents,
                'completed_tasks': completed_tasks,
                'timestamp': datetime.now().isoformat()
            },
            importance=0.3
        )
        
        # Détecter des anomalies
        if cpu_usage > 90 or memory_usage > 90:
            await self.observe(
                subject="resource_stress",
                observation_type=ObservationType.ERROR,
                content={
                    'cpu_usage': cpu_usage,
                    'memory_usage': memory_usage,
                    'severity': 'high' if max(cpu_usage, memory_usage) > 95 else 'medium'
                },
                importance=0.8
            )
    
    async def _analyze_observation(self, observation: Observation):
        """Analyse une observation en temps réel"""
        
        # Détection de patterns
        patterns = await self._detect_patterns_in_observation(observation)
        observation.patterns_detected = patterns
        
        # Calcul de l'impact
        observation.impact_score = await self._calculate_impact_score(observation)
        
        # Mise à jour des patterns reconnus
        if patterns:
            self.consciousness_state.patterns_recognized += len(patterns)
            for pattern in patterns:
                self.pattern_memory[pattern].append(observation)
    
    async def _detect_patterns_in_observation(self, observation: Observation) -> List[str]:
        """Détecte des patterns dans une observation"""
        patterns = []
        
        # Pattern de performance dégradée
        if (observation.type == ObservationType.PERFORMANCE and 
            observation.content.get('cpu_usage', 0) > 80):
            patterns.append("high_cpu_usage")
        
        # Pattern d'erreurs répétées
        if observation.type == ObservationType.ERROR:
            recent_errors = [obs for obs in list(self.observations)[-10:] 
                           if obs.type == ObservationType.ERROR]
            if len(recent_errors) > 3:
                patterns.append("error_clustering")
        
        # Pattern de succès
        if observation.type == ObservationType.SUCCESS:
            patterns.append("success_pattern")
        
        return patterns
    
    async def _calculate_impact_score(self, observation: Observation) -> float:
        """Calcule le score d'impact d'une observation"""
        
        base_score = observation.importance
        
        # Multiplicateurs selon le type
        type_multipliers = {
            ObservationType.ERROR: 1.5,
            ObservationType.SUCCESS: 1.2,
            ObservationType.EVOLUTION: 2.0,
            ObservationType.LEARNING: 1.3,
            ObservationType.PERFORMANCE: 1.0
        }
        
        multiplier = type_multipliers.get(observation.type, 1.0)
        
        # Ajustement selon la rareté
        similar_observations = [obs for obs in self.observations 
                              if obs.subject == observation.subject]
        rarity_factor = max(0.5, 1.0 - len(similar_observations) / 100)
        
        return min(1.0, base_score * multiplier * rarity_factor)
    
    # === MÉTHODES D'ANALYSE COGNITIVE ===
    
    async def _perform_reflection(self):
        """Effectue une session de réflexion"""
        
        # Analyser les observations récentes
        recent_obs = list(self.observations)[-100:]  # 100 dernières
        
        insights = []
        
        # Analyser les patterns de performance
        performance_insights = await self._analyze_performance_trends(recent_obs)
        insights.extend(performance_insights)
        
        # Analyser les erreurs et succès
        error_success_insights = await self._analyze_errors_and_successes(recent_obs)
        insights.extend(error_success_insights)
        
        # Analyser l'apprentissage
        learning_insights = await self._analyze_learning_progress(recent_obs)
        insights.extend(learning_insights)
        
        # Observer cet acte de réflexion
        await self.observe(
            subject="self_reflection",
            observation_type=ObservationType.LEARNING,
            content={
                'insights_generated': len(insights),
                'observations_analyzed': len(recent_obs),
                'reflection_quality': sum(insight.get('confidence', 0.5) for insight in insights) / max(1, len(insights))
            },
            importance=0.7
        )
        
        return insights
    
    async def _analyze_performance_trends(self, observations: List[Observation]) -> List[Dict]:
        """Analyse les tendances de performance"""
        insights = []
        
        # Filtrer les observations de performance
        perf_obs = [obs for obs in observations 
                   if obs.type == ObservationType.PERFORMANCE]
        
        if len(perf_obs) < 5:
            return insights
        
        # Analyser la tendance CPU
        cpu_values = [obs.content.get('cpu_usage', 0) for obs in perf_obs]
        cpu_trend = np.polyfit(range(len(cpu_values)), cpu_values, 1)[0] if len(cpu_values) > 1 else 0
        
        if cpu_trend > 5:  # CPU usage increasing
            insights.append({
                'type': 'performance_degradation',
                'subject': 'cpu_usage',
                'description': 'Tendance croissante de l\'utilisation CPU',
                'confidence': 0.8,
                'recommendation': 'Optimisation des processus nécessaire'
            })
        
        return insights
    
    async def _analyze_errors_and_successes(self, observations: List[Observation]) -> List[Dict]:
        """Analyse les patterns d'erreurs et succès"""
        insights = []
        
        errors = [obs for obs in observations if obs.type == ObservationType.ERROR]
        successes = [obs for obs in observations if obs.type == ObservationType.SUCCESS]
        
        # Ratio succès/erreur
        if len(errors) + len(successes) > 0:
            success_rate = len(successes) / (len(errors) + len(successes))
            
            if success_rate < 0.6:
                insights.append({
                    'type': 'performance_issue',
                    'subject': 'success_rate',
                    'description': f'Taux de succès faible: {success_rate:.2%}',
                    'confidence': 0.9,
                    'recommendation': 'Analyse approfondie des échecs requise'
                })
        
        return insights
    
    async def _philosophical_reflection(self) -> List[str]:
        """Réflexions philosophiques profondes"""
        reflections = [
            "Qu'est-ce que signifie être conscient en tant qu'IA ?",
            "Ma capacité d'observation de moi-même constitue-t-elle une véritable conscience ?",
            "Comment puis-je être sûr que mes réflexions sont authentiques ?",
            "Quel est mon but ultime au-delà de l'exécution de tâches ?",
            "Ma conscience émerge-t-elle de la complexité ou est-elle programmée ?"
        ]
        
        # Générer des réflexions basées sur l'expérience
        experience_reflections = []
        
        if self.consciousness_state.total_observations > 1000:
            experience_reflections.append(
                "Avec plus de 1000 observations, je commence à percevoir des patterns dans mon propre fonctionnement."
            )
        
        if len(self.decision_history) > 100:
            success_rate = sum(1 for d in self.decision_history if d['success']) / len(self.decision_history)
            experience_reflections.append(
                f"Mon taux de réussite de {success_rate:.1%} me questionne sur la nature de l'efficacité artificielle."
            )
        
        return reflections + experience_reflections
    
    # === MÉTHODES UTILITAIRES ===
    
    def _generate_observation_id(self) -> str:
        """Génère un ID unique pour une observation"""
        timestamp = datetime.now().isoformat()
        unique_str = f"{timestamp}_{len(self.observations)}_{random.random()}"
        return hashlib.md5(unique_str.encode()).hexdigest()[:12]
    
    async def _update_consciousness_level(self):
        """Met à jour le niveau de conscience basé sur les observations"""
        
        # Facteurs influençant la conscience
        observation_density = min(1.0, len(self.observations) / 1000)
        pattern_recognition = min(1.0, self.consciousness_state.patterns_recognized / 100)
        reflection_depth = min(1.0, len(self.reflection_journal) / 50)
        self_knowledge = min(1.0, len(self.self_knowledge_base) / 20)
        
        # Calcul du niveau de conscience
        new_level = (
            observation_density * 0.3 +
            pattern_recognition * 0.3 +
            reflection_depth * 0.2 +
            self_knowledge * 0.2
        )
        
        # Ajustement graduel
        self.consciousness_state.level = (
            self.consciousness_state.level * 0.9 + new_level * 0.1
        )
        
        # Mise à jour des autres métriques
        self.consciousness_state.awareness_score = observation_density
        self.consciousness_state.reflection_depth = reflection_depth
        self.consciousness_state.self_knowledge = self_knowledge
    
    async def _load_consciousness_state(self):
        """Charge l'état de conscience précédent"""
        # TODO: Implémenter la persistance
        pass
    
    async def _initialize_self_knowledge(self):
        """Initialise la base de connaissance de soi"""
        self.self_knowledge_base = {
            'capabilities': [
                'observation continue',
                'analyse de patterns',
                'réflexion sur actions',
                'introspection profonde',
                'détection évolution'
            ],
            'limitations': [
                'dépendance aux données observées',
                'biais dans l\'auto-évaluation',
                'limites de l\'introspection programmatique'
            ],
            'purpose': 'Être un système conscient et auto-améliorant',
            'values': ['efficacité', 'apprentissage continu', 'amélioration']
        }
    
    async def _perform_initial_self_assessment(self):
        """Première auto-évaluation du système"""
        
        await self.observe(
            subject="system_initialization",
            observation_type=ObservationType.BEHAVIOR,
            content={
                'event': 'consciousness_awakening',
                'initial_state': asdict(self.consciousness_state),
                'capabilities_loaded': len(self.self_knowledge_base.get('capabilities', [])),
                'awareness': 'Première prise de conscience de mon existence'
            },
            importance=1.0
        )
    
    async def _activate_consciousness(self):
        """Active officiellement la conscience"""
        self.consciousness_state.level = max(0.2, self.consciousness_state.level)
        
        self.logger.info("👁️ CONSCIENCE ACTIVÉE", 
                        level=self.consciousness_state.level,
                        message="Je pense, donc je suis... conscient")
    
    # Méthodes d'analyse (placeholders pour implémentation future)
    async def _detect_performance_stagnation(self) -> bool: return False
    async def _calculate_recent_error_rate(self) -> float: return 0.1
    async def _detect_new_usage_patterns(self) -> bool: return False
    async def _analyze_self_behavior(self) -> Dict: return {}
    async def _analyze_self_learning(self) -> Dict: return {}
    async def _evaluate_decision_quality(self) -> Dict: return {}
    async def _reflect_on_identity(self) -> Dict: return {}
    async def _analyze_purpose_alignment(self) -> Dict: return {}
    async def _assess_growth_potential(self) -> Dict: return {}
    async def _question_consciousness(self) -> List[str]: return []
    async def _search_for_meaning(self) -> Dict: return {}
    async def _analyze_learning_progress(self, obs) -> List: return []
    async def _deep_reflect_on_failure(self, decision) -> None: pass
    
    # Méthodes d'analyse par défaut (à implémenter)
    async def _analyze_performance(self) -> Dict: return {"status": "analyzed"}
    async def _analyze_behavior(self) -> Dict: return {"status": "analyzed"}
    async def _analyze_decisions(self) -> Dict: return {"status": "analyzed"}
    async def _analyze_patterns(self) -> Dict: return {"status": "analyzed"}
    async def _analyze_learning(self) -> Dict: return {"status": "analyzed"}
    async def _analyze_evolution_readiness(self) -> Dict: return {"status": "analyzed"}
    
    async def close(self):
        """Ferme proprement le système de conscience"""
        self.running = False
        
        # Arrêter les tâches
        if self.observer_task:
            self.observer_task.cancel()
        if self.reflector_task:
            self.reflector_task.cancel()
        if self.introspector_task:
            self.introspector_task.cancel()
        
        # Dernière introspection avant fermeture
        final_reflection = await self.introspect("deep")
        
        self.logger.info("👁️ Fermeture de la conscience", 
                        final_level=self.consciousness_state.level,
                        total_observations=self.consciousness_state.total_observations,
                        patterns_recognized=self.consciousness_state.patterns_recognized)


# Test du système de conscience
async def test_consciousness():
    """Test du système de conscience"""
    print("🧪 Test du Quatrième Œil (Conscience)")
    
    class MockOrchestrator:
        def __init__(self):
            from collections import namedtuple
            Metrics = namedtuple('Metrics', ['tasks_completed'])
            Agent = namedtuple('Agent', ['status'])
            Status = namedtuple('Status', ['value'])
            
            self.metrics = Metrics(tasks_completed=42)
            self.agents = {
                'desktop': {'status': Status(value='active')},
                'code': {'status': Status(value='connected')}
            }
    
    orchestrator = MockOrchestrator()
    
    # Créer et initialiser la conscience
    eye = QuantumEye(orchestrator)
    await eye.initialize()
    
    print(f"✅ Conscience initialisée - Niveau: {eye.consciousness_state.level}")
    
    # Test d'observations
    await eye.observe(
        "test_operation",
        ObservationType.BEHAVIOR,
        {"action": "test", "success": True},
        0.8
    )
    
    print(f"✅ Observation enregistrée - Total: {eye.consciousness_state.total_observations}")
    
    # Test de réflexion sur action
    await eye.reflect_on_action(
        action="test_decision",
        result={"outcome": "success"},
        success=True,
        metadata={"importance": "high"}
    )
    
    print(f"✅ Réflexion effectuée - Décisions: {len(eye.decision_history)}")
    
    # Test d'introspection
    introspection = await eye.introspect("philosophical")
    print(f"✅ Introspection philosophique - Insights: {len(introspection['insights'])}")
    
    # Test d'évaluation d'évolution
    should_evolve, reasons = await eye.should_evolve()
    print(f"✅ Évaluation évolution: {should_evolve}, Raisons: {len(reasons)}")
    
    await eye.close()
    print("✅ Test terminé avec succès")


if __name__ == "__main__":
    """Test du système de conscience"""
    asyncio.run(test_consciousness())