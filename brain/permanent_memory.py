#!/usr/bin/env python3
"""
🧠 MATAT OS v8.0 "Quantum" - Système de Mémoire Permanente
La mémoire infinie qui permet à MATAT de se souvenir de TOUT.

Ce module gère:
- Stockage permanent de toutes les conversations
- Contexte infini avec recherche sémantique
- Compression intelligente des données
- Sauvegarde automatique et récupération
- Indexation vectorielle pour retrieval rapide
- Auto-organisation des connaissances
"""

import asyncio
import json
import sqlite3
import pickle
import gzip
import lz4.frame
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Any, Optional, Union, Tuple
from dataclasses import dataclass, asdict
import hashlib
import uuid
import logging
import threading
from concurrent.futures import ThreadPoolExecutor

# Libraries pour embeddings et recherche vectorielle
try:
    import numpy as np
    from sentence_transformers import SentenceTransformer
    import faiss
except ImportError:
    np = None
    SentenceTransformer = None
    faiss = None

# Configuration
import structlog
from contextlib import asynccontextmanager


@dataclass
class MemoryEntry:
    """Entrée de mémoire avec métadonnées"""
    id: str
    content: str
    type: str  # 'conversation', 'learning', 'code', 'idea', etc.
    timestamp: datetime
    source: str  # 'claude_desktop', 'claude_code', 'user', 'system'
    importance: float  # 0.0 à 1.0
    tags: List[str]
    embedding: Optional[List[float]] = None
    references: List[str] = None  # IDs d'autres entrées liées
    metadata: Dict[str, Any] = None


@dataclass
class MemoryStats:
    """Statistiques de la mémoire"""
    total_entries: int
    total_size_bytes: int
    compression_ratio: float
    oldest_entry: datetime
    newest_entry: datetime
    avg_importance: float
    entries_by_type: Dict[str, int]
    active_embeddings: int


class InfiniteMemory:
    """
    🧠 SYSTÈME DE MÉMOIRE PERMANENTE INFINIE
    
    Fonctionnalités principales:
    1. Stockage permanent de toutes les données importantes
    2. Compression intelligente avec LZ4 pour performance
    3. Recherche sémantique avec embeddings
    4. Auto-organisation par importance et pertinence
    5. Sauvegarde automatique et récupération d'erreurs
    6. Interface async pour performance optimale
    """
    
    def __init__(self, base_path: Path):
        self.base_path = Path(base_path)
        self.memory_path = self.base_path / "permanent_memory"
        self.db_path = self.memory_path / "knowledge.db" 
        self.embeddings_path = self.memory_path / "embeddings.faiss"
        self.config_path = self.memory_path / "config.json"
        
        # Créer les dossiers
        self.memory_path.mkdir(parents=True, exist_ok=True)
        
        # État interne
        self.db_connection = None
        self.embedding_model = None
        self.vector_index = None
        self.compression_enabled = True
        self.auto_backup = True
        self.backup_interval = 3600  # 1 heure
        
        # Stats et métriques
        self.stats = MemoryStats(
            total_entries=0,
            total_size_bytes=0,
            compression_ratio=0.0,
            oldest_entry=datetime.now(),
            newest_entry=datetime.now(),
            avg_importance=0.0,
            entries_by_type={},
            active_embeddings=0
        )
        
        # Threading pour opérations I/O
        self.executor = ThreadPoolExecutor(max_workers=2)
        self._backup_task = None
        self._cleanup_task = None
        
        # Logging
        self.logger = structlog.get_logger("memory")
        
    async def initialize(self):
        """Initialisation complète du système de mémoire"""
        self.logger.info("🚀 Initialisation de la mémoire permanente")
        
        try:
            # 1. Initialiser la base de données
            await self._init_database()
            
            # 2. Charger le modèle d'embeddings (si disponible)
            await self._init_embedding_model()
            
            # 3. Initialiser l'index vectoriel
            await self._init_vector_index()
            
            # 4. Charger les statistiques
            await self._load_stats()
            
            # 5. Démarrer les tâches automatiques
            self._start_background_tasks()
            
            self.logger.info("✅ Mémoire permanente initialisée", 
                           entries=self.stats.total_entries,
                           size_mb=self.stats.total_size_bytes / 1024 / 1024)
            
        except Exception as e:
            self.logger.error("❌ Échec initialisation mémoire", error=str(e))
            raise
    
    async def _init_database(self):
        """Initialise la base de données SQLite"""
        def _create_db():
            conn = sqlite3.connect(str(self.db_path))
            cursor = conn.cursor()
            
            # Table principale des entrées
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS memory_entries (
                    id TEXT PRIMARY KEY,
                    content TEXT NOT NULL,
                    content_compressed BLOB,
                    type TEXT NOT NULL,
                    timestamp REAL NOT NULL,
                    source TEXT NOT NULL,
                    importance REAL NOT NULL,
                    tags TEXT, -- JSON
                    references TEXT, -- JSON
                    metadata TEXT, -- JSON
                    embedding_id INTEGER,
                    created_at REAL DEFAULT (julianday('now')),
                    updated_at REAL DEFAULT (julianday('now'))
                )
            """)
            
            # Index pour performance
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_timestamp ON memory_entries(timestamp)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_type ON memory_entries(type)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_importance ON memory_entries(importance)")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_source ON memory_entries(source)")
            
            # Table des embeddings
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS embeddings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    entry_id TEXT NOT NULL,
                    embedding BLOB NOT NULL,
                    model_name TEXT NOT NULL,
                    created_at REAL DEFAULT (julianday('now')),
                    FOREIGN KEY (entry_id) REFERENCES memory_entries (id)
                )
            """)
            
            # Table des configurations
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS config (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL,
                    updated_at REAL DEFAULT (julianday('now'))
                )
            """)
            
            conn.commit()
            return conn
        
        # Exécuter en thread pool pour éviter de bloquer l'event loop
        self.db_connection = await asyncio.get_event_loop().run_in_executor(
            self.executor, _create_db
        )
    
    async def _init_embedding_model(self):
        """Initialise le modèle d'embeddings"""
        if not SentenceTransformer:
            self.logger.warning("⚠️ sentence-transformers non disponible, embeddings désactivés")
            return
        
        try:
            def _load_model():
                # Utiliser un modèle léger et performant
                model = SentenceTransformer('all-MiniLM-L6-v2')
                return model
            
            self.embedding_model = await asyncio.get_event_loop().run_in_executor(
                self.executor, _load_model
            )
            
            self.logger.info("✅ Modèle d'embeddings chargé", 
                           model="all-MiniLM-L6-v2")
            
        except Exception as e:
            self.logger.error("❌ Échec chargement modèle embeddings", error=str(e))
    
    async def _init_vector_index(self):
        """Initialise l'index vectoriel FAISS"""
        if not faiss or not self.embedding_model:
            self.logger.warning("⚠️ FAISS ou embeddings non disponibles")
            return
        
        try:
            def _create_index():
                # Créer un index FAISS pour recherche rapide
                dimension = 384  # Dimension du modèle all-MiniLM-L6-v2
                index = faiss.IndexFlatIP(dimension)  # Inner product
                return index
            
            self.vector_index = await asyncio.get_event_loop().run_in_executor(
                self.executor, _create_index
            )
            
            # Charger l'index existant si présent
            if self.embeddings_path.exists():
                await self._load_vector_index()
            
            self.logger.info("✅ Index vectoriel initialisé")
            
        except Exception as e:
            self.logger.error("❌ Échec initialisation index vectoriel", error=str(e))
    
    async def store(self, content: str, entry_type: str = "general", 
                   source: str = "unknown", importance: float = 0.5,
                   tags: List[str] = None, metadata: Dict[str, Any] = None) -> str:
        """
        Stocke une nouvelle entrée en mémoire
        
        Args:
            content: Le contenu à stocker
            entry_type: Type d'entrée ('conversation', 'code', 'idea', etc.)
            source: Source ('claude_desktop', 'claude_code', 'user', 'system')
            importance: Importance (0.0 à 1.0)
            tags: Tags pour catégorisation
            metadata: Métadonnées additionnelles
            
        Returns:
            L'ID unique de l'entrée stockée
        """
        if not content.strip():
            return None
        
        # Créer l'entrée
        entry_id = str(uuid.uuid4())
        entry = MemoryEntry(
            id=entry_id,
            content=content,
            type=entry_type,
            timestamp=datetime.now(),
            source=source,
            importance=importance,
            tags=tags or [],
            references=[],
            metadata=metadata or {}
        )
        
        try:
            # Générer l'embedding si possible
            if self.embedding_model:
                embedding = await self._generate_embedding(content)
                entry.embedding = embedding
            
            # Comprimer le contenu si activé
            content_compressed = None
            if self.compression_enabled:
                content_compressed = await self._compress_content(content)
            
            # Stocker en base
            def _store_db():
                cursor = self.db_connection.cursor()
                cursor.execute("""
                    INSERT INTO memory_entries 
                    (id, content, content_compressed, type, timestamp, source, 
                     importance, tags, references, metadata, embedding_id)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    entry.id,
                    content,
                    content_compressed,
                    entry.type,
                    entry.timestamp.timestamp(),
                    entry.source,
                    entry.importance,
                    json.dumps(entry.tags),
                    json.dumps(entry.references),
                    json.dumps(entry.metadata),
                    None  # embedding_id sera mis à jour après
                ))
                
                # Stocker l'embedding séparément
                embedding_id = None
                if entry.embedding:
                    cursor.execute("""
                        INSERT INTO embeddings (entry_id, embedding, model_name)
                        VALUES (?, ?, ?)
                    """, (
                        entry.id,
                        pickle.dumps(entry.embedding),
                        "all-MiniLM-L6-v2"
                    ))
                    embedding_id = cursor.lastrowid
                    
                    # Mettre à jour l'entrée avec l'embedding_id
                    cursor.execute("""
                        UPDATE memory_entries SET embedding_id = ? WHERE id = ?
                    """, (embedding_id, entry.id))
                
                self.db_connection.commit()
                return embedding_id
            
            embedding_id = await asyncio.get_event_loop().run_in_executor(
                self.executor, _store_db
            )
            
            # Ajouter à l'index vectoriel
            if entry.embedding and self.vector_index:
                await self._add_to_vector_index(entry.embedding, entry_id)
            
            # Mettre à jour les stats
            await self._update_stats_after_store(entry)
            
            self.logger.info("💾 Entrée stockée", 
                           id=entry_id[:8], 
                           type=entry_type,
                           importance=importance)
            
            return entry_id
            
        except Exception as e:
            self.logger.error("❌ Erreur stockage mémoire", 
                            content_preview=content[:100],
                            error=str(e))
            return None
    
    async def search(self, query: str, max_results: int = 10,
                    min_importance: float = 0.0, 
                    entry_types: List[str] = None) -> List[MemoryEntry]:
        """
        Recherche sémantique dans la mémoire
        
        Args:
            query: Requête de recherche
            max_results: Nombre maximum de résultats
            min_importance: Importance minimum
            entry_types: Types d'entrées à chercher
            
        Returns:
            Liste des entrées trouvées, triées par pertinence
        """
        if not query.strip():
            return []
        
        try:
            # Recherche vectorielle si disponible
            if self.embedding_model and self.vector_index:
                return await self._vector_search(query, max_results, min_importance, entry_types)
            else:
                # Recherche textuelle basique en fallback
                return await self._text_search(query, max_results, min_importance, entry_types)
                
        except Exception as e:
            self.logger.error("❌ Erreur recherche", query=query, error=str(e))
            return []
    
    async def _vector_search(self, query: str, max_results: int,
                           min_importance: float, entry_types: List[str]) -> List[MemoryEntry]:
        """Recherche vectorielle avec embeddings"""
        
        # Générer l'embedding de la requête
        query_embedding = await self._generate_embedding(query)
        if not query_embedding:
            return await self._text_search(query, max_results, min_importance, entry_types)
        
        def _search_db():
            # Rechercher dans l'index vectoriel
            query_vector = np.array([query_embedding], dtype=np.float32)
            scores, indices = self.vector_index.search(query_vector, max_results * 2)
            
            # Récupérer les entrées correspondantes
            cursor = self.db_connection.cursor()
            results = []
            
            for score, idx in zip(scores[0], indices[0]):
                if idx == -1:  # Pas de résultat
                    continue
                
                # Récupérer l'entrée par son embedding_id
                cursor.execute("""
                    SELECT me.* FROM memory_entries me
                    JOIN embeddings e ON me.embedding_id = e.id
                    WHERE e.rowid = ? AND me.importance >= ?
                """, (int(idx) + 1, min_importance))
                
                row = cursor.fetchone()
                if row:
                    entry = self._row_to_entry(row)
                    if entry_types is None or entry.type in entry_types:
                        results.append((entry, float(score)))
            
            return results
        
        search_results = await asyncio.get_event_loop().run_in_executor(
            self.executor, _search_db
        )
        
        # Trier par score et retourner
        search_results.sort(key=lambda x: x[1], reverse=True)
        return [entry for entry, score in search_results[:max_results]]
    
    async def _text_search(self, query: str, max_results: int,
                          min_importance: float, entry_types: List[str]) -> List[MemoryEntry]:
        """Recherche textuelle basique"""
        
        def _search_db():
            cursor = self.db_connection.cursor()
            
            # Construire la requête SQL
            where_conditions = ["importance >= ?"]
            params = [min_importance]
            
            if entry_types:
                where_conditions.append(f"type IN ({','.join(['?' for _ in entry_types])})")
                params.extend(entry_types)
            
            # Recherche FTS basique
            where_conditions.append("(content LIKE ? OR tags LIKE ?)")
            search_term = f"%{query}%"
            params.extend([search_term, search_term])
            
            sql = f"""
                SELECT * FROM memory_entries
                WHERE {' AND '.join(where_conditions)}
                ORDER BY importance DESC, timestamp DESC
                LIMIT ?
            """
            params.append(max_results)
            
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            
            return [self._row_to_entry(row) for row in rows]
        
        return await asyncio.get_event_loop().run_in_executor(
            self.executor, _search_db
        )
    
    async def get_by_id(self, entry_id: str) -> Optional[MemoryEntry]:
        """Récupère une entrée par son ID"""
        
        def _get_db():
            cursor = self.db_connection.cursor()
            cursor.execute("SELECT * FROM memory_entries WHERE id = ?", (entry_id,))
            row = cursor.fetchone()
            return self._row_to_entry(row) if row else None
        
        return await asyncio.get_event_loop().run_in_executor(
            self.executor, _get_db
        )
    
    async def get_recent(self, limit: int = 100, 
                        entry_types: List[str] = None) -> List[MemoryEntry]:
        """Récupère les entrées les plus récentes"""
        
        def _get_recent_db():
            cursor = self.db_connection.cursor()
            
            where_condition = ""
            params = []
            
            if entry_types:
                where_condition = f"WHERE type IN ({','.join(['?' for _ in entry_types])})"
                params = entry_types
            
            sql = f"""
                SELECT * FROM memory_entries
                {where_condition}
                ORDER BY timestamp DESC
                LIMIT ?
            """
            params.append(limit)
            
            cursor.execute(sql, params)
            rows = cursor.fetchall()
            
            return [self._row_to_entry(row) for row in rows]
        
        return await asyncio.get_event_loop().run_in_executor(
            self.executor, _get_recent_db
        )
    
    async def update_importance(self, entry_id: str, new_importance: float):
        """Met à jour l'importance d'une entrée"""
        
        def _update_db():
            cursor = self.db_connection.cursor()
            cursor.execute("""
                UPDATE memory_entries 
                SET importance = ?, updated_at = julianday('now')
                WHERE id = ?
            """, (new_importance, entry_id))
            self.db_connection.commit()
            return cursor.rowcount > 0
        
        success = await asyncio.get_event_loop().run_in_executor(
            self.executor, _update_db
        )
        
        if success:
            self.logger.info("📝 Importance mise à jour", 
                           id=entry_id[:8], 
                           importance=new_importance)
        
        return success
    
    async def delete(self, entry_id: str) -> bool:
        """Supprime une entrée"""
        
        def _delete_db():
            cursor = self.db_connection.cursor()
            
            # Supprimer l'embedding associé
            cursor.execute("DELETE FROM embeddings WHERE entry_id = ?", (entry_id,))
            
            # Supprimer l'entrée
            cursor.execute("DELETE FROM memory_entries WHERE id = ?", (entry_id,))
            
            self.db_connection.commit()
            return cursor.rowcount > 0
        
        success = await asyncio.get_event_loop().run_in_executor(
            self.executor, _delete_db
        )
        
        if success:
            self.logger.info("🗑️ Entrée supprimée", id=entry_id[:8])
            await self._update_stats()
        
        return success
    
    async def cleanup_old_entries(self, max_age_days: int = 365, 
                                 min_importance: float = 0.1):
        """Nettoie les anciennes entrées peu importantes"""
        
        cutoff_date = datetime.now() - timedelta(days=max_age_days)
        
        def _cleanup_db():
            cursor = self.db_connection.cursor()
            
            # Supprimer les entrées anciennes et peu importantes
            cursor.execute("""
                DELETE FROM memory_entries 
                WHERE timestamp < ? AND importance < ?
            """, (cutoff_date.timestamp(), min_importance))
            
            deleted_count = cursor.rowcount
            self.db_connection.commit()
            
            return deleted_count
        
        deleted = await asyncio.get_event_loop().run_in_executor(
            self.executor, _cleanup_db
        )
        
        if deleted > 0:
            self.logger.info("🧹 Nettoyage mémoire", entries_deleted=deleted)
            await self._update_stats()
        
        return deleted
    
    async def get_stats(self) -> MemoryStats:
        """Retourne les statistiques actuelles"""
        await self._update_stats()
        return self.stats
    
    async def save_state(self):
        """Sauvegarde l'état complet du système"""
        
        def _save_db():
            # Forcer l'écriture des transactions en cours
            self.db_connection.commit()
            
            # Sauvegarder l'index vectoriel
            if self.vector_index and self.embeddings_path:
                faiss.write_index(self.vector_index, str(self.embeddings_path))
        
        await asyncio.get_event_loop().run_in_executor(self.executor, _save_db)
        self.logger.info("💾 État de la mémoire sauvegardé")
    
    # === MÉTHODES PRIVÉES ===
    
    async def _generate_embedding(self, text: str) -> Optional[List[float]]:
        """Génère un embedding pour le texte"""
        if not self.embedding_model:
            return None
        
        try:
            def _encode():
                return self.embedding_model.encode([text])[0].tolist()
            
            return await asyncio.get_event_loop().run_in_executor(
                self.executor, _encode
            )
        except Exception as e:
            self.logger.error("❌ Erreur génération embedding", error=str(e))
            return None
    
    async def _compress_content(self, content: str) -> bytes:
        """Compresse le contenu avec LZ4"""
        try:
            return lz4.frame.compress(content.encode('utf-8'))
        except Exception:
            return gzip.compress(content.encode('utf-8'))
    
    async def _decompress_content(self, compressed: bytes) -> str:
        """Décompresse le contenu"""
        try:
            return lz4.frame.decompress(compressed).decode('utf-8')
        except Exception:
            return gzip.decompress(compressed).decode('utf-8')
    
    def _row_to_entry(self, row) -> MemoryEntry:
        """Convertit une ligne DB en MemoryEntry"""
        return MemoryEntry(
            id=row[0],
            content=row[1],
            type=row[3],
            timestamp=datetime.fromtimestamp(row[4]),
            source=row[5],
            importance=row[6],
            tags=json.loads(row[7]) if row[7] else [],
            references=json.loads(row[8]) if row[8] else [],
            metadata=json.loads(row[9]) if row[9] else {}
        )
    
    async def _add_to_vector_index(self, embedding: List[float], entry_id: str):
        """Ajoute un embedding à l'index vectoriel"""
        if not self.vector_index:
            return
        
        def _add():
            vector = np.array([embedding], dtype=np.float32)
            self.vector_index.add(vector)
        
        await asyncio.get_event_loop().run_in_executor(self.executor, _add)
    
    async def _load_vector_index(self):
        """Charge l'index vectoriel depuis le disque"""
        if not self.embeddings_path.exists():
            return
        
        def _load():
            return faiss.read_index(str(self.embeddings_path))
        
        try:
            self.vector_index = await asyncio.get_event_loop().run_in_executor(
                self.executor, _load
            )
            self.logger.info("📥 Index vectoriel chargé")
        except Exception as e:
            self.logger.error("❌ Erreur chargement index", error=str(e))
    
    async def _load_stats(self):
        """Charge les statistiques depuis la DB"""
        await self._update_stats()
    
    async def _update_stats(self):
        """Met à jour les statistiques"""
        
        def _calculate_stats():
            cursor = self.db_connection.cursor()
            
            # Statistiques générales
            cursor.execute("SELECT COUNT(*), AVG(importance) FROM memory_entries")
            total, avg_importance = cursor.fetchone()
            
            # Taille totale
            cursor.execute("SELECT SUM(LENGTH(content)) FROM memory_entries")
            total_size = cursor.fetchone()[0] or 0
            
            # Dates extrêmes
            cursor.execute("SELECT MIN(timestamp), MAX(timestamp) FROM memory_entries")
            oldest, newest = cursor.fetchone()
            
            # Types d'entrées
            cursor.execute("SELECT type, COUNT(*) FROM memory_entries GROUP BY type")
            types = dict(cursor.fetchall())
            
            # Embeddings actifs
            cursor.execute("SELECT COUNT(*) FROM embeddings")
            active_embeddings = cursor.fetchone()[0]
            
            return {
                'total_entries': total or 0,
                'total_size_bytes': total_size,
                'avg_importance': avg_importance or 0.0,
                'oldest_entry': datetime.fromtimestamp(oldest) if oldest else datetime.now(),
                'newest_entry': datetime.fromtimestamp(newest) if newest else datetime.now(),
                'entries_by_type': types,
                'active_embeddings': active_embeddings,
                'compression_ratio': 0.7  # Estimation
            }
        
        stats_data = await asyncio.get_event_loop().run_in_executor(
            self.executor, _calculate_stats
        )
        
        # Mettre à jour l'objet stats
        for key, value in stats_data.items():
            setattr(self.stats, key, value)
    
    async def _update_stats_after_store(self, entry: MemoryEntry):
        """Mise à jour rapide des stats après stockage"""
        self.stats.total_entries += 1
        self.stats.total_size_bytes += len(entry.content)
        if entry.timestamp > self.stats.newest_entry:
            self.stats.newest_entry = entry.timestamp
        
        # Mettre à jour les types
        if entry.type in self.stats.entries_by_type:
            self.stats.entries_by_type[entry.type] += 1
        else:
            self.stats.entries_by_type[entry.type] = 1
    
    def _start_background_tasks(self):
        """Démarre les tâches en arrière-plan"""
        
        # Tâche de sauvegarde automatique
        if self.auto_backup:
            self._backup_task = asyncio.create_task(self._backup_loop())
        
        # Tâche de nettoyage automatique
        self._cleanup_task = asyncio.create_task(self._cleanup_loop())
    
    async def _backup_loop(self):
        """Boucle de sauvegarde automatique"""
        while True:
            try:
                await asyncio.sleep(self.backup_interval)
                await self.save_state()
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error("❌ Erreur sauvegarde auto", error=str(e))
    
    async def _cleanup_loop(self):
        """Boucle de nettoyage automatique"""
        while True:
            try:
                # Nettoyage une fois par jour
                await asyncio.sleep(86400)
                await self.cleanup_old_entries()
            except asyncio.CancelledError:
                break
            except Exception as e:
                self.logger.error("❌ Erreur nettoyage auto", error=str(e))
    
    async def close(self):
        """Ferme proprement le système de mémoire"""
        
        # Arrêter les tâches en arrière-plan
        if self._backup_task:
            self._backup_task.cancel()
        if self._cleanup_task:
            self._cleanup_task.cancel()
        
        # Sauvegarder une dernière fois
        await self.save_state()
        
        # Fermer la DB
        if self.db_connection:
            self.db_connection.close()
        
        # Arrêter l'executor
        self.executor.shutdown(wait=True)
        
        self.logger.info("🔒 Système de mémoire fermé")


# Utilitaires pour les tests et l'administration
async def test_memory_system():
    """Test rapide du système de mémoire"""
    import tempfile
    import shutil
    
    # Créer un dossier temporaire pour les tests
    with tempfile.TemporaryDirectory() as temp_dir:
        memory = InfiniteMemory(Path(temp_dir))
        await memory.initialize()
        
        # Test stockage
        entry_id = await memory.store(
            "Ceci est un test de mémoire",
            entry_type="test",
            source="test_system", 
            importance=0.8,
            tags=["test", "mémoire"],
            metadata={"version": "1.0"}
        )
        
        print(f"✅ Entrée stockée: {entry_id}")
        
        # Test recherche
        results = await memory.search("test de mémoire")
        print(f"✅ Résultats trouvés: {len(results)}")
        
        # Test récupération par ID
        entry = await memory.get_by_id(entry_id)
        print(f"✅ Entrée récupérée: {entry.content if entry else 'Non trouvée'}")
        
        # Test stats
        stats = await memory.get_stats()
        print(f"✅ Stats: {stats.total_entries} entrées")
        
        await memory.close()
        print("✅ Test terminé avec succès")


if __name__ == "__main__":
    """Test du système de mémoire"""
    asyncio.run(test_memory_system())