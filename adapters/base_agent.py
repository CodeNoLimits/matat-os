#!/usr/bin/env python3
"""
🤖 MATAT OS v8.0 "Quantum" - Agent Base
Classe de base pour tous les agents MATAT (Claude Desktop, Code, etc.)

Cette classe définit l'interface commune pour tous les agents et
fournit les fonctionnalités de base comme la communication,
l'authentification, le monitoring et la gestion d'erreurs.
"""

import asyncio
import json
import websockets
import uuid
from abc import ABC, abstractmethod
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Callable, Union
from dataclasses import dataclass, asdict
from enum import Enum
import logging
import time
import hashlib

import structlog
import aiohttp


class AgentType(Enum):
    """Types d'agents supportés"""
    CLAUDE_DESKTOP = "claude_desktop"
    CLAUDE_CODE = "claude_code"
    EXTERNAL_API = "external_api"
    CUSTOM = "custom"


class ConnectionStatus(Enum):
    """États de connexion possibles"""
    DISCONNECTED = "disconnected"
    CONNECTING = "connecting"
    CONNECTED = "connected"
    AUTHENTICATED = "authenticated"
    ACTIVE = "active"
    ERROR = "error"
    RECONNECTING = "reconnecting"


@dataclass
class AgentCapability:
    """Décrit une capacité d'agent"""
    name: str
    description: str
    required_permissions: List[str]
    supported_operations: List[str]
    reliability_score: float  # 0.0 à 1.0


@dataclass
class AgentMessage:
    """Message standardisé entre agents"""
    id: str
    type: str  # 'command', 'response', 'event', 'heartbeat'
    source_agent: str
    target_agent: str
    content: Dict[str, Any]
    timestamp: datetime
    priority: int  # 1=low, 5=critical
    requires_response: bool
    timeout: Optional[int]  # secondes
    metadata: Dict[str, Any]


@dataclass
class AgentMetrics:
    """Métriques de performance d'un agent"""
    messages_sent: int
    messages_received: int
    commands_executed: int
    success_rate: float
    avg_response_time: float
    last_activity: datetime
    uptime: float
    error_count: int
    reconnection_count: int


class BaseAgent(ABC):
    """
    🤖 AGENT DE BASE - Classe abstraite pour tous les agents MATAT
    
    Fournit les fonctionnalités communes:
    1. Gestion de connexion et authentification
    2. Communication bidirectionnelle via WebSocket
    3. Monitoring et métriques de performance
    4. Gestion d'erreurs et reconnexion automatique
    5. Interface standardisée pour les commandes
    6. Système de heartbeat et health checks
    """
    
    def __init__(self, agent_type: AgentType, agent_id: str, 
                 orchestrator=None, config: Dict[str, Any] = None):
        
        self.agent_type = agent_type
        self.agent_id = agent_id
        self.orchestrator = orchestrator
        self.config = config or {}
        
        # État de connexion
        self.status = ConnectionStatus.DISCONNECTED
        self.websocket = None
        self.connection_url = None
        self.auth_token = None
        
        # Capacités de l'agent
        self.capabilities: List[AgentCapability] = []
        self.supported_commands: Dict[str, Callable] = {}
        
        # Communication
        self.message_queue = asyncio.Queue()
        self.pending_responses = {}  # message_id -> Future
        self.event_handlers = {}  # event_type -> callable
        
        # Métriques et monitoring
        self.metrics = AgentMetrics(
            messages_sent=0,
            messages_received=0,
            commands_executed=0,
            success_rate=1.0,
            avg_response_time=0.0,
            last_activity=datetime.now(),
            uptime=0.0,
            error_count=0,
            reconnection_count=0
        )
        
        self.start_time = datetime.now()
        
        # Configuration
        self.heartbeat_interval = 30  # secondes
        self.response_timeout = 60  # secondes
        self.max_reconnect_attempts = 5
        self.reconnect_delay = 5  # secondes
        
        # État interne
        self.running = False
        self.heartbeat_task = None
        self.message_processor_task = None
        self.reconnect_attempts = 0
        
        # Logging
        self.logger = structlog.get_logger(f"agent.{agent_id}")
        
    @abstractmethod
    async def initialize(self) -> bool:
        """
        Initialise l'agent - à implémenter par les classes dérivées
        
        Returns:
            True si l'initialisation réussit, False sinon
        """
        pass
    
    @abstractmethod
    async def get_capabilities(self) -> List[AgentCapability]:
        """
        Retourne la liste des capacités de l'agent
        
        Returns:
            Liste des capacités supportées
        """
        pass
    
    @abstractmethod
    async def execute_command(self, command: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """
        Exécute une commande spécifique à l'agent
        
        Args:
            command: Nom de la commande
            params: Paramètres de la commande
            
        Returns:
            Résultat de l'exécution
        """
        pass
    
    async def connect(self, connection_url: str, auth_token: str = None) -> bool:
        """
        Établit la connexion avec l'agent cible
        
        Args:
            connection_url: URL de connexion (WebSocket ou API)
            auth_token: Token d'authentification optionnel
            
        Returns:
            True si la connexion réussit
        """
        self.connection_url = connection_url
        self.auth_token = auth_token
        
        try:
            self.status = ConnectionStatus.CONNECTING
            self.logger.info("🔌 Connexion à l'agent", url=connection_url)
            
            # Connexion WebSocket
            if connection_url.startswith(('ws://', 'wss://')):
                await self._connect_websocket()
            else:
                await self._connect_api()
            
            if self.status == ConnectionStatus.CONNECTED:
                # Démarrer les tâches de background
                await self._start_background_tasks()
                
                # Authentification si nécessaire
                if auth_token:
                    await self._authenticate()
                
                self.status = ConnectionStatus.ACTIVE
                self.logger.info("✅ Agent connecté et actif")
                return True
            
        except Exception as e:
            self.status = ConnectionStatus.ERROR
            self.logger.error("❌ Erreur connexion agent", error=str(e))
            self.metrics.error_count += 1
            
        return False
    
    async def disconnect(self):
        """Déconnecte proprement l'agent"""
        self.logger.info("🔌 Déconnexion de l'agent")
        
        self.running = False
        self.status = ConnectionStatus.DISCONNECTED
        
        # Arrêter les tâches
        if self.heartbeat_task:
            self.heartbeat_task.cancel()
        if self.message_processor_task:
            self.message_processor_task.cancel()
        
        # Fermer la connexion
        if self.websocket:
            await self.websocket.close()
            self.websocket = None
    
    async def send_message(self, message_type: str, content: Dict[str, Any], 
                          target_agent: str = "orchestrator", priority: int = 3,
                          requires_response: bool = False, timeout: int = None) -> Optional[Dict[str, Any]]:
        """
        Envoie un message à un autre agent
        
        Args:
            message_type: Type du message
            content: Contenu du message
            target_agent: Agent destinataire
            priority: Priorité (1-5)
            requires_response: Si une réponse est attendue
            timeout: Timeout pour la réponse
            
        Returns:
            Réponse si requires_response=True, sinon None
        """
        
        message = AgentMessage(
            id=self._generate_message_id(),
            type=message_type,
            source_agent=self.agent_id,
            target_agent=target_agent,
            content=content,
            timestamp=datetime.now(),
            priority=priority,
            requires_response=requires_response,
            timeout=timeout or self.response_timeout,
            metadata={}
        )
        
        # Envoyer le message
        await self._send_message_internal(message)
        
        # Attendre la réponse si nécessaire
        if requires_response:
            return await self._wait_for_response(message.id, message.timeout)
        
        return None
    
    async def handle_message(self, message: AgentMessage):
        """
        Traite un message reçu
        
        Args:
            message: Message à traiter
        """
        self.metrics.messages_received += 1
        self.metrics.last_activity = datetime.now()
        
        try:
            if message.type == "command":
                await self._handle_command_message(message)
            elif message.type == "response":
                await self._handle_response_message(message)
            elif message.type == "event":
                await self._handle_event_message(message)
            elif message.type == "heartbeat":
                await self._handle_heartbeat_message(message)
            else:
                self.logger.warning("📨 Type de message inconnu", type=message.type)
                
        except Exception as e:
            self.logger.error("❌ Erreur traitement message", 
                            message_id=message.id, error=str(e))
            
            # Envoyer une réponse d'erreur si nécessaire
            if message.requires_response:
                await self._send_error_response(message, str(e))
    
    async def register_event_handler(self, event_type: str, handler: Callable):
        """Enregistre un gestionnaire d'événements"""
        self.event_handlers[event_type] = handler
        self.logger.info("📋 Gestionnaire d'événement enregistré", event_type=event_type)
    
    async def get_status(self) -> Dict[str, Any]:
        """Retourne le statut complet de l'agent"""
        uptime = (datetime.now() - self.start_time).total_seconds()
        self.metrics.uptime = uptime
        
        return {
            'agent_id': self.agent_id,
            'agent_type': self.agent_type.value,
            'status': self.status.value,
            'connection_url': self.connection_url,
            'capabilities': [asdict(cap) for cap in self.capabilities],
            'metrics': asdict(self.metrics),
            'uptime': uptime,
            'last_activity': self.metrics.last_activity.isoformat()
        }
    
    # === MÉTHODES PRIVÉES ===
    
    async def _connect_websocket(self):
        """Connexion WebSocket"""
        headers = {}
        if self.auth_token:
            headers['Authorization'] = f"Bearer {self.auth_token}"
        
        try:
            self.websocket = await websockets.connect(
                self.connection_url,
                extra_headers=headers,
                ping_interval=20,
                ping_timeout=10
            )
            self.status = ConnectionStatus.CONNECTED
            
        except Exception as e:
            raise ConnectionError(f"Échec connexion WebSocket: {e}")
    
    async def _connect_api(self):
        """Connexion API REST"""
        # Test de connectivité avec l'API
        headers = {}
        if self.auth_token:
            headers['Authorization'] = f"Bearer {self.auth_token}"
        
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(f"{self.connection_url}/health", 
                                     headers=headers) as response:
                    if response.status == 200:
                        self.status = ConnectionStatus.CONNECTED
                    else:
                        raise ConnectionError(f"API non disponible: {response.status}")
                        
        except Exception as e:
            raise ConnectionError(f"Échec connexion API: {e}")
    
    async def _authenticate(self):
        """Authentification avec l'agent"""
        if not self.auth_token:
            return True
        
        auth_message = {
            'type': 'authenticate',
            'content': {'token': self.auth_token, 'agent_id': self.agent_id},
            'timestamp': datetime.now().isoformat()
        }
        
        # Envoyer la demande d'authentification
        await self._send_raw_message(auth_message)
        
        # Attendre la confirmation (implémentation simplifiée)
        self.status = ConnectionStatus.AUTHENTICATED
        return True
    
    async def _start_background_tasks(self):
        """Démarre les tâches de background"""
        self.running = True
        
        # Heartbeat
        self.heartbeat_task = asyncio.create_task(self._heartbeat_loop())
        
        # Traitement des messages
        if self.websocket:
            self.message_processor_task = asyncio.create_task(self._message_processor_loop())
    
    async def _heartbeat_loop(self):
        """Boucle de heartbeat"""
        while self.running:
            try:
                await self.send_message(
                    message_type="heartbeat",
                    content={'timestamp': datetime.now().isoformat(), 'status': self.status.value},
                    priority=1
                )
                
                await asyncio.sleep(self.heartbeat_interval)
                
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error("❌ Erreur heartbeat", error=str(e))
                await asyncio.sleep(10)
    
    async def _message_processor_loop(self):
        """Boucle de traitement des messages WebSocket"""
        while self.running and self.websocket:
            try:
                raw_message = await self.websocket.recv()
                
                # Parser le message
                try:
                    message_data = json.loads(raw_message)
                    message = self._parse_message(message_data)
                    await self.handle_message(message)
                    
                except json.JSONDecodeError as e:
                    self.logger.error("❌ Message JSON invalide", error=str(e))
                    
            except websockets.exceptions.ConnectionClosed:
                self.logger.warning("⚠️ Connexion WebSocket fermée")
                await self._attempt_reconnection()
                break
                
            except asyncio.CancelledError:
                break
                
            except Exception as e:
                self.logger.error("❌ Erreur traitement message", error=str(e))
    
    async def _send_message_internal(self, message: AgentMessage):
        """Envoie un message via le canal approprié"""
        self.metrics.messages_sent += 1
        
        message_data = {
            'id': message.id,
            'type': message.type,
            'source_agent': message.source_agent,
            'target_agent': message.target_agent,
            'content': message.content,
            'timestamp': message.timestamp.isoformat(),
            'priority': message.priority,
            'requires_response': message.requires_response,
            'timeout': message.timeout,
            'metadata': message.metadata
        }
        
        if self.websocket:
            await self.websocket.send(json.dumps(message_data))
        else:
            # Envoyer via API REST
            await self._send_api_message(message_data)
    
    async def _send_raw_message(self, message: Dict[str, Any]):
        """Envoie un message brut"""
        if self.websocket:
            await self.websocket.send(json.dumps(message))
    
    async def _send_api_message(self, message_data: Dict[str, Any]):
        """Envoie un message via API REST"""
        headers = {'Content-Type': 'application/json'}
        if self.auth_token:
            headers['Authorization'] = f"Bearer {self.auth_token}"
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                f"{self.connection_url}/messages",
                json=message_data,
                headers=headers
            ) as response:
                if response.status != 200:
                    raise Exception(f"Erreur envoi API: {response.status}")
    
    async def _wait_for_response(self, message_id: str, timeout: int) -> Optional[Dict[str, Any]]:
        """Attend une réponse à un message"""
        future = asyncio.Future()
        self.pending_responses[message_id] = future
        
        try:
            return await asyncio.wait_for(future, timeout=timeout)
        except asyncio.TimeoutError:
            self.logger.warning("⏰ Timeout attente réponse", message_id=message_id)
            return None
        finally:
            self.pending_responses.pop(message_id, None)
    
    async def _handle_command_message(self, message: AgentMessage):
        """Traite un message de commande"""
        command = message.content.get('command')
        params = message.content.get('params', {})
        
        start_time = time.time()
        
        try:
            result = await self.execute_command(command, params)
            
            # Calculer le temps de réponse
            response_time = time.time() - start_time
            self._update_response_time(response_time)
            
            self.metrics.commands_executed += 1
            
            # Envoyer la réponse si nécessaire
            if message.requires_response:
                await self._send_command_response(message, result, success=True)
                
        except Exception as e:
            self.logger.error("❌ Erreur exécution commande", 
                            command=command, error=str(e))
            
            if message.requires_response:
                await self._send_command_response(message, {'error': str(e)}, success=False)
    
    async def _handle_response_message(self, message: AgentMessage):
        """Traite un message de réponse"""
        original_message_id = message.content.get('response_to')
        
        if original_message_id in self.pending_responses:
            future = self.pending_responses[original_message_id]
            future.set_result(message.content)
    
    async def _handle_event_message(self, message: AgentMessage):
        """Traite un message d'événement"""
        event_type = message.content.get('event_type')
        
        if event_type in self.event_handlers:
            handler = self.event_handlers[event_type]
            await handler(message.content)
    
    async def _handle_heartbeat_message(self, message: AgentMessage):
        """Traite un message de heartbeat"""
        # Répondre au heartbeat
        await self.send_message(
            message_type="heartbeat_response",
            content={'timestamp': datetime.now().isoformat()},
            target_agent=message.source_agent,
            priority=1
        )
    
    async def _send_command_response(self, original_message: AgentMessage, 
                                   result: Dict[str, Any], success: bool):
        """Envoie une réponse à une commande"""
        await self.send_message(
            message_type="response",
            content={
                'response_to': original_message.id,
                'success': success,
                'result': result,
                'execution_time': datetime.now().isoformat()
            },
            target_agent=original_message.source_agent,
            priority=original_message.priority
        )
    
    async def _send_error_response(self, original_message: AgentMessage, error: str):
        """Envoie une réponse d'erreur"""
        await self.send_message(
            message_type="response",
            content={
                'response_to': original_message.id,
                'success': False,
                'error': error,
                'timestamp': datetime.now().isoformat()
            },
            target_agent=original_message.source_agent,
            priority=original_message.priority
        )
    
    async def _attempt_reconnection(self):
        """Tente de se reconnecter"""
        if self.reconnect_attempts >= self.max_reconnect_attempts:
            self.logger.error("🚨 Nombre maximum de reconnexions atteint")
            self.status = ConnectionStatus.ERROR
            return
        
        self.status = ConnectionStatus.RECONNECTING
        self.reconnect_attempts += 1
        self.metrics.reconnection_count += 1
        
        self.logger.info("🔄 Tentative de reconnexion", 
                        attempt=self.reconnect_attempts)
        
        await asyncio.sleep(self.reconnect_delay)
        
        try:
            success = await self.connect(self.connection_url, self.auth_token)
            if success:
                self.reconnect_attempts = 0
                self.logger.info("✅ Reconnexion réussie")
            
        except Exception as e:
            self.logger.error("❌ Échec reconnexion", error=str(e))
            await asyncio.sleep(self.reconnect_delay * 2)
    
    def _generate_message_id(self) -> str:
        """Génère un ID unique pour un message"""
        unique_str = f"{self.agent_id}_{datetime.now().isoformat()}_{uuid.uuid4()}"
        return hashlib.md5(unique_str.encode()).hexdigest()[:16]
    
    def _parse_message(self, message_data: Dict[str, Any]) -> AgentMessage:
        """Parse un message reçu en AgentMessage"""
        return AgentMessage(
            id=message_data['id'],
            type=message_data['type'],
            source_agent=message_data['source_agent'],
            target_agent=message_data['target_agent'],
            content=message_data['content'],
            timestamp=datetime.fromisoformat(message_data['timestamp']),
            priority=message_data['priority'],
            requires_response=message_data['requires_response'],
            timeout=message_data.get('timeout'),
            metadata=message_data.get('metadata', {})
        )
    
    def _update_response_time(self, response_time: float):
        """Met à jour le temps de réponse moyen"""
        if self.metrics.avg_response_time == 0:
            self.metrics.avg_response_time = response_time
        else:
            # Moyenne mobile
            self.metrics.avg_response_time = (
                self.metrics.avg_response_time * 0.8 + response_time * 0.2
            )
    
    def __repr__(self):
        return f"BaseAgent(id={self.agent_id}, type={self.agent_type.value}, status={self.status.value})"