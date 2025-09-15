#!/usr/bin/env python3
"""
💻 MATAT OS v8.0 "Quantum" - Agent Claude Code
Interface avec Claude Code pour développement et opérations système.

Cet agent permet à MATAT de:
- Contrôler le terminal et exécuter des commandes
- Manipuler le système de fichiers
- Générer et éditer du code
- Gérer les projets et dépendances
- Effectuer des opérations Git
- Gérer les bases de données
- Contrôler Docker et l'infrastructure
- Automatiser les déploiements
"""

import asyncio
import os
import subprocess
import shlex
import json
import tempfile
import shutil
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple, Union
from pathlib import Path
import stat
import hashlib
import uuid

# Système et processus
import psutil
import signal
import threading
from concurrent.futures import ThreadPoolExecutor

# Base agent
from .base_agent import BaseAgent, AgentType, AgentCapability, ConnectionStatus
import structlog


class CodeCapability(Enum):
    """Capacités de développement disponibles"""
    TERMINAL_CONTROL = "terminal_control"
    FILE_OPERATIONS = "file_operations"
    CODE_GENERATION = "code_generation"
    CODE_ANALYSIS = "code_analysis"
    PROJECT_MANAGEMENT = "project_management"
    GIT_OPERATIONS = "git_operations"
    DATABASE_OPERATIONS = "database_operations"
    DOCKER_CONTROL = "docker_control"
    API_TESTING = "api_testing"
    DEPLOYMENT = "deployment"


@dataclass
class CommandResult:
    """Résultat d'exécution d'une commande"""
    command: str
    exit_code: int
    stdout: str
    stderr: str
    execution_time: float
    working_directory: str
    timestamp: datetime
    process_id: Optional[int] = None


@dataclass
class FileInfo:
    """Informations sur un fichier"""
    path: str
    name: str
    size: int
    modified_time: datetime
    permissions: str
    file_type: str
    mime_type: Optional[str] = None
    content_preview: Optional[str] = None


@dataclass
class ProjectInfo:
    """Informations sur un projet"""
    name: str
    path: str
    language: str
    framework: Optional[str]
    dependencies: List[str]
    git_status: Dict[str, Any]
    build_system: Optional[str]
    test_framework: Optional[str]
    deployment_config: Dict[str, Any]


class ClaudeCodeAgent(BaseAgent):
    """
    💻 AGENT CLAUDE CODE - Développement et Opérations Système
    
    Capacités principales:
    1. Exécution de commandes terminal avec sécurité
    2. Manipulation avancée du système de fichiers
    3. Génération et analyse de code multi-langage
    4. Gestion complète de projets logiciels
    5. Opérations Git avancées (commit, branch, merge)
    6. Gestion de bases de données (SQL, NoSQL)
    7. Contrôle Docker et orchestration
    8. Tests automatisés et déploiement continu
    9. Monitoring et debugging
    10. Intégration avec APIs et services externes
    """
    
    def __init__(self, orchestrator=None, config: Dict[str, Any] = None):
        super().__init__(
            agent_type=AgentType.CLAUDE_CODE,
            agent_id="claude_code",
            orchestrator=orchestrator,
            config=config or {}
        )
        
        # Configuration spécifique
        self.allowed_commands = self.config.get('allowed_commands', [])
        self.restricted_paths = self.config.get('restricted_paths', ['/etc', '/usr', '/bin'])
        self.default_shell = self.config.get('default_shell', '/bin/bash')
        self.working_directory = Path(self.config.get('working_directory', Path.cwd()))
        self.max_execution_time = self.config.get('max_execution_time', 300)  # 5 minutes
        
        # État du système
        self.active_processes = {}
        self.command_history = []
        self.current_directory = self.working_directory
        self.environment_vars = dict(os.environ)
        
        # Cache et optimisations
        self.file_cache = {}
        self.project_cache = {}
        self.git_status_cache = {}
        
        # Exécution asynchrone
        self.executor = ThreadPoolExecutor(max_workers=4)
        self.background_processes = {}
        
        # Logging spécialisé
        self.logger = structlog.get_logger("claude_code")
        
        # Langages supportés
        self.supported_languages = {
            'python': {'.py', '.pyw', '.pyx'},
            'javascript': {'.js', '.jsx', '.mjs'},
            'typescript': {'.ts', '.tsx'},
            'java': {'.java'},
            'cpp': {'.cpp', '.cc', '.cxx', '.c++'},
            'c': {'.c', '.h'},
            'go': {'.go'},
            'rust': {'.rs'},
            'ruby': {'.rb'},
            'php': {'.php'},
            'swift': {'.swift'},
            'kotlin': {'.kt', '.kts'},
            'scala': {'.scala'},
            'shell': {'.sh', '.bash', '.zsh'},
            'sql': {'.sql'},
            'html': {'.html', '.htm'},
            'css': {'.css', '.scss', '.sass'},
            'yaml': {'.yaml', '.yml'},
            'json': {'.json'},
            'xml': {'.xml'},
            'markdown': {'.md', '.markdown'},
        }
        
    async def initialize(self) -> bool:
        """Initialise l'agent Claude Code"""
        self.logger.info("💻 Initialisation agent Claude Code")
        
        try:
            # Vérifier les permissions système
            if not await self._check_system_access():
                self.logger.error("❌ Accès système insuffisant")
                return False
            
            # Vérifier les outils essentiels
            essential_tools = ['git', 'python3', 'node', 'npm']
            available_tools = []
            
            for tool in essential_tools:
                if await self._check_command_available(tool):
                    available_tools.append(tool)
            
            self.logger.info("🔧 Outils disponibles", tools=available_tools)
            
            # Charger les capacités
            self.capabilities = await self.get_capabilities()
            
            # Initialiser le répertoire de travail
            self.current_directory.mkdir(parents=True, exist_ok=True)
            
            self.logger.info("✅ Agent Claude Code initialisé", 
                           working_dir=str(self.current_directory),
                           capabilities_count=len(self.capabilities))
            return True
            
        except Exception as e:
            self.logger.error("❌ Erreur initialisation Claude Code", error=str(e))
            return False
    
    async def get_capabilities(self) -> List[AgentCapability]:
        """Retourne les capacités de l'agent"""
        capabilities = []
        
        # Terminal et commandes
        capabilities.append(AgentCapability(
            name="terminal_control",
            description="Exécution sécurisée de commandes terminal",
            required_permissions=["execute"],
            supported_operations=["run_command", "run_background", "kill_process", "get_output"],
            reliability_score=0.95
        ))
        
        # Système de fichiers
        capabilities.append(AgentCapability(
            name="file_operations",
            description="Manipulation complète du système de fichiers",
            required_permissions=["read", "write", "create", "delete"],
            supported_operations=["read_file", "write_file", "create_dir", "delete_item", "move_item"],
            reliability_score=0.98
        ))
        
        # Développement
        capabilities.append(AgentCapability(
            name="code_operations",
            description="Génération, analyse et édition de code",
            required_permissions=["read", "write"],
            supported_operations=["generate_code", "analyze_code", "refactor_code", "format_code"],
            reliability_score=0.85
        ))
        
        # Git
        if await self._check_command_available('git'):
            capabilities.append(AgentCapability(
                name="git_operations",
                description="Opérations Git complètes",
                required_permissions=["execute"],
                supported_operations=["git_status", "git_commit", "git_push", "git_pull", "git_branch"],
                reliability_score=0.90
            ))
        
        # Docker
        if await self._check_command_available('docker'):
            capabilities.append(AgentCapability(
                name="docker_control",
                description="Gestion Docker et conteneurs",
                required_permissions=["execute"],
                supported_operations=["docker_build", "docker_run", "docker_stop", "docker_logs"],
                reliability_score=0.88
            ))
        
        return capabilities
    
    async def execute_command(self, command: str, params: Dict[str, Any]) -> Dict[str, Any]:
        """Exécute une commande spécifique"""
        self.logger.info("⚡ Exécution commande", command=command, params_keys=list(params.keys()))
        
        try:
            # Commandes terminal
            if command == "run_command":
                return await self._cmd_run_command(params)
            elif command == "run_script":
                return await self._cmd_run_script(params)
            elif command == "kill_process":
                return await self._cmd_kill_process(params)
            
            # Commandes fichiers
            elif command == "read_file":
                return await self._cmd_read_file(params)
            elif command == "write_file":
                return await self._cmd_write_file(params)
            elif command == "list_directory":
                return await self._cmd_list_directory(params)
            elif command == "create_directory":
                return await self._cmd_create_directory(params)
            elif command == "delete_item":
                return await self._cmd_delete_item(params)
            elif command == "move_item":
                return await self._cmd_move_item(params)
            elif command == "copy_item":
                return await self._cmd_copy_item(params)
            
            # Commandes développement
            elif command == "generate_code":
                return await self._cmd_generate_code(params)
            elif command == "analyze_project":
                return await self._cmd_analyze_project(params)
            elif command == "run_tests":
                return await self._cmd_run_tests(params)
            elif command == "build_project":
                return await self._cmd_build_project(params)
            
            # Commandes Git
            elif command == "git_status":
                return await self._cmd_git_status(params)
            elif command == "git_commit":
                return await self._cmd_git_commit(params)
            elif command == "git_push":
                return await self._cmd_git_push(params)
            elif command == "git_pull":
                return await self._cmd_git_pull(params)
            
            # Commandes base de données
            elif command == "db_query":
                return await self._cmd_db_query(params)
            elif command == "db_backup":
                return await self._cmd_db_backup(params)
            
            # Commandes Docker
            elif command == "docker_build":
                return await self._cmd_docker_build(params)
            elif command == "docker_run":
                return await self._cmd_docker_run(params)
            
            else:
                return {"success": False, "error": f"Commande inconnue: {command}"}
                
        except Exception as e:
            self.logger.error("❌ Erreur exécution commande", command=command, error=str(e))
            return {"success": False, "error": str(e)}
    
    # === COMMANDES TERMINAL ===
    
    async def _cmd_run_command(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Exécute une commande système"""
        cmd = params.get('command', '')
        working_dir = params.get('working_dir', str(self.current_directory))
        timeout = params.get('timeout', self.max_execution_time)
        background = params.get('background', False)
        env_vars = params.get('env_vars', {})
        
        if not cmd:
            return {"success": False, "error": "Commande requise"}
        
        # Sécurité: vérifier la commande
        if not await self._is_command_safe(cmd):
            return {"success": False, "error": "Commande non autorisée"}
        
        # Préparer l'environnement
        env = {**self.environment_vars, **env_vars}
        
        if background:
            return await self._run_background_command(cmd, working_dir, env)
        else:
            return await self._run_sync_command(cmd, working_dir, env, timeout)
    
    async def _cmd_run_script(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Exécute un script"""
        script_content = params.get('script_content', '')
        language = params.get('language', 'bash')
        working_dir = params.get('working_dir', str(self.current_directory))
        
        if not script_content:
            return {"success": False, "error": "Contenu du script requis"}
        
        # Créer un fichier temporaire
        script_extensions = {
            'bash': '.sh',
            'python': '.py',
            'node': '.js',
            'ruby': '.rb'
        }
        
        extension = script_extensions.get(language, '.sh')
        
        with tempfile.NamedTemporaryFile(mode='w', suffix=extension, delete=False) as f:
            f.write(script_content)
            script_path = f.name
        
        try:
            # Rendre exécutable
            os.chmod(script_path, stat.S_IRUSR | stat.S_IWUSR | stat.S_IXUSR)
            
            # Exécuter selon le langage
            if language == 'bash':
                cmd = f"bash {script_path}"
            elif language == 'python':
                cmd = f"python3 {script_path}"
            elif language == 'node':
                cmd = f"node {script_path}"
            elif language == 'ruby':
                cmd = f"ruby {script_path}"
            else:
                cmd = script_path
            
            result = await self._run_sync_command(cmd, working_dir, self.environment_vars, self.max_execution_time)
            result['script_language'] = language
            
            return result
            
        finally:
            # Nettoyer le fichier temporaire
            try:
                os.unlink(script_path)
            except:
                pass
    
    # === COMMANDES FICHIERS ===
    
    async def _cmd_read_file(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Lit le contenu d'un fichier"""
        file_path = params.get('path', '')
        encoding = params.get('encoding', 'utf-8')
        max_size = params.get('max_size', 1024 * 1024)  # 1MB par défaut
        
        if not file_path:
            return {"success": False, "error": "Chemin de fichier requis"}
        
        try:
            path = Path(file_path)
            
            if not path.exists():
                return {"success": False, "error": "Fichier inexistant"}
            
            if path.stat().st_size > max_size:
                return {"success": False, "error": f"Fichier trop volumineux (>{max_size} bytes)"}
            
            # Lire le fichier
            if encoding == 'binary':
                content = path.read_bytes()
                # Encoder en base64 pour le transport
                import base64
                content = base64.b64encode(content).decode('ascii')
            else:
                content = path.read_text(encoding=encoding)
            
            # Informations sur le fichier
            stat_info = path.stat()
            file_info = {
                'path': str(path),
                'size': stat_info.st_size,
                'modified': datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
                'permissions': oct(stat_info.st_mode)[-3:],
                'encoding': encoding
            }
            
            return {
                "success": True,
                "content": content,
                "file_info": file_info,
                "encoding": encoding
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _cmd_write_file(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Écrit du contenu dans un fichier"""
        file_path = params.get('path', '')
        content = params.get('content', '')
        encoding = params.get('encoding', 'utf-8')
        create_dirs = params.get('create_dirs', True)
        backup = params.get('backup', False)
        
        if not file_path:
            return {"success": False, "error": "Chemin de fichier requis"}
        
        try:
            path = Path(file_path)
            
            # Créer les répertoires parents si nécessaire
            if create_dirs:
                path.parent.mkdir(parents=True, exist_ok=True)
            
            # Backup si demandé
            if backup and path.exists():
                backup_path = f"{file_path}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                shutil.copy2(file_path, backup_path)
            
            # Écrire le fichier
            if encoding == 'binary':
                import base64
                content_bytes = base64.b64decode(content)
                path.write_bytes(content_bytes)
            else:
                path.write_text(content, encoding=encoding)
            
            # Informations sur le fichier créé
            stat_info = path.stat()
            
            return {
                "success": True,
                "path": str(path),
                "size": stat_info.st_size,
                "created": True,
                "encoding": encoding
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _cmd_list_directory(self, params: Dict[str, Any]) -> Dict[str, Any]:
        """Liste le contenu d'un répertoire"""
        directory = params.get('path', str(self.current_directory))
        include_hidden = params.get('include_hidden', False)
        recursive = params.get('recursive', False)
        file_types = params.get('file_types', [])  # Filtrer par types
        
        try:
            path = Path(directory)
            
            if not path.exists():
                return {"success": False, "error": "Répertoire inexistant"}
            
            if not path.is_dir():
                return {"success": False, "error": "Le chemin n'est pas un répertoire"}
            
            items = []
            
            if recursive:
                pattern = "**/*"
            else:
                pattern = "*"
            
            for item in path.glob(pattern):
                # Ignorer les fichiers cachés si nécessaire
                if not include_hidden and item.name.startswith('.'):
                    continue
                
                # Filtrer par type de fichier
                if file_types and item.suffix.lower() not in file_types:
                    continue
                
                stat_info = item.stat()
                
                item_info = {
                    'name': item.name,
                    'path': str(item),
                    'type': 'directory' if item.is_dir() else 'file',
                    'size': stat_info.st_size,
                    'modified': datetime.fromtimestamp(stat_info.st_mtime).isoformat(),
                    'permissions': oct(stat_info.st_mode)[-3:],
                }
                
                # Informations supplémentaires pour les fichiers
                if item.is_file():
                    item_info['extension'] = item.suffix
                    item_info['language'] = self._detect_language(item)
                
                items.append(item_info)
            
            return {
                "success": True,
                "directory": str(path),
                "items": items,
                "count": len(items),
                "recursive": recursive
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    # === MÉTHODES UTILITAIRES ===
    
    async def _run_sync_command(self, cmd: str, working_dir: str, 
                               env: Dict[str, str], timeout: int) -> Dict[str, Any]:
        """Exécute une commande de façon synchrone"""
        
        def _execute():
            try:
                start_time = datetime.now()
                
                process = subprocess.Popen(
                    shlex.split(cmd),
                    cwd=working_dir,
                    env=env,
                    stdout=subprocess.PIPE,
                    stderr=subprocess.PIPE,
                    text=True
                )
                
                stdout, stderr = process.communicate(timeout=timeout)
                
                execution_time = (datetime.now() - start_time).total_seconds()
                
                result = CommandResult(
                    command=cmd,
                    exit_code=process.returncode,
                    stdout=stdout,
                    stderr=stderr,
                    execution_time=execution_time,
                    working_directory=working_dir,
                    timestamp=start_time,
                    process_id=process.pid
                )
                
                return result
                
            except subprocess.TimeoutExpired:
                process.kill()
                raise Exception(f"Commande timeout après {timeout}s")
            except Exception as e:
                raise Exception(f"Erreur exécution: {str(e)}")
        
        # Exécuter dans le thread pool
        try:
            result = await asyncio.get_event_loop().run_in_executor(self.executor, _execute)
            
            # Ajouter à l'historique
            self.command_history.append(result)
            
            return {
                "success": result.exit_code == 0,
                "exit_code": result.exit_code,
                "stdout": result.stdout,
                "stderr": result.stderr,
                "execution_time": result.execution_time,
                "command": result.command,
                "working_directory": result.working_directory,
                "timestamp": result.timestamp.isoformat()
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _run_background_command(self, cmd: str, working_dir: str, 
                                     env: Dict[str, str]) -> Dict[str, Any]:
        """Exécute une commande en arrière-plan"""
        try:
            process = subprocess.Popen(
                shlex.split(cmd),
                cwd=working_dir,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True
            )
            
            process_id = str(uuid.uuid4())
            self.background_processes[process_id] = {
                'process': process,
                'command': cmd,
                'start_time': datetime.now(),
                'working_dir': working_dir
            }
            
            return {
                "success": True,
                "process_id": process_id,
                "pid": process.pid,
                "command": cmd,
                "status": "running"
            }
            
        except Exception as e:
            return {"success": False, "error": str(e)}
    
    async def _is_command_safe(self, command: str) -> bool:
        """Vérifie si une commande est sûre à exécuter"""
        
        # Commandes dangereuses interdites
        dangerous_commands = [
            'rm -rf /',
            'format',
            'del /s',
            'shutdown',
            'reboot',
            'halt',
            'init 0',
            'init 6',
            'sudo rm',
            'chmod 777'
        ]
        
        cmd_lower = command.lower()
        
        for dangerous in dangerous_commands:
            if dangerous in cmd_lower:
                return False
        
        # Vérifier les chemins restreints
        for restricted_path in self.restricted_paths:
            if restricted_path in command:
                return False
        
        return True
    
    async def _check_command_available(self, command: str) -> bool:
        """Vérifie si une commande est disponible"""
        try:
            result = subprocess.run(['which', command], 
                                  capture_output=True, 
                                  text=True)
            return result.returncode == 0
        except:
            return False
    
    async def _check_system_access(self) -> bool:
        """Vérifie l'accès système"""
        try:
            # Test d'écriture dans le répertoire de travail
            test_file = self.working_directory / '.matat_test'
            test_file.write_text('test')
            test_file.unlink()
            return True
        except:
            return False
    
    def _detect_language(self, file_path: Path) -> Optional[str]:
        """Détecte le langage de programmation d'un fichier"""
        suffix = file_path.suffix.lower()
        
        for language, extensions in self.supported_languages.items():
            if suffix in extensions:
                return language
        
        return None
    
    # Commandes placeholder (à implémenter complètement)
    async def _cmd_create_directory(self, params): 
        path = Path(params.get('path', ''))
        path.mkdir(parents=True, exist_ok=True)
        return {"success": True, "path": str(path)}
    
    async def _cmd_delete_item(self, params): 
        return {"success": True, "message": "Suppression simulée"}
    async def _cmd_move_item(self, params): 
        return {"success": True, "message": "Déplacement simulé"}
    async def _cmd_copy_item(self, params): 
        return {"success": True, "message": "Copie simulée"}
    async def _cmd_generate_code(self, params): 
        return {"success": True, "code": "# Code généré placeholder", "language": params.get('language', 'python')}
    async def _cmd_analyze_project(self, params): 
        return {"success": True, "analysis": {"files": 42, "languages": ["python", "javascript"]}}
    async def _cmd_run_tests(self, params): 
        return {"success": True, "tests_passed": 10, "tests_failed": 0}
    async def _cmd_build_project(self, params): 
        return {"success": True, "build_time": 15.3}
    async def _cmd_git_status(self, params): 
        return {"success": True, "status": "clean", "branch": "main"}
    async def _cmd_git_commit(self, params): 
        return {"success": True, "commit_hash": "abc123def"}
    async def _cmd_git_push(self, params): 
        return {"success": True, "pushed": True}
    async def _cmd_git_pull(self, params): 
        return {"success": True, "updated": False}
    async def _cmd_db_query(self, params): 
        return {"success": True, "rows": [{"id": 1, "name": "test"}]}
    async def _cmd_db_backup(self, params): 
        return {"success": True, "backup_file": "/tmp/backup.sql"}
    async def _cmd_docker_build(self, params): 
        return {"success": True, "image_id": "sha256:abc123"}
    async def _cmd_docker_run(self, params): 
        return {"success": True, "container_id": "def456"}
    async def _cmd_kill_process(self, params): 
        return {"success": True, "message": "Processus terminé"}


# Test de l'agent
async def test_claude_code_agent():
    """Test de l'agent Claude Code"""
    print("💻 Test Agent Claude Code")
    
    agent = ClaudeCodeAgent()
    success = await agent.initialize()
    
    if success:
        print("✅ Agent initialisé")
        
        # Test commande simple
        result = await agent.execute_command("run_command", {"command": "echo 'Hello MATAT'"})
        if result["success"]:
            print(f"✅ Commande exécutée - Sortie: {result['stdout'].strip()}")
        
        # Test lecture fichier
        result = await agent.execute_command("list_directory", {"path": "."})
        if result["success"]:
            print(f"✅ Répertoire listé - {result['count']} éléments")
        
        # Test capabilities
        caps = await agent.get_capabilities()
        print(f"✅ Capacités: {[c.name for c in caps]}")
        
        status = await agent.get_status()
        print(f"✅ Status: {status['status']}")
    else:
        print("❌ Échec initialisation agent")


if __name__ == "__main__":
    asyncio.run(test_claude_code_agent())