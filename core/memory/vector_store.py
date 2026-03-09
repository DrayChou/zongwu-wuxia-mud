# -*- coding: utf-8 -*-
"""
向量存储封装 - 基于sqlite-vec
提供语义检索能力
"""
import contextlib
import json
import logging
import sqlite3
from collections.abc import Callable
from datetime import datetime
from pathlib import Path
from typing import Any

from .base import MemoryEntry, MemoryType, PerceptionLevel

logger = logging.getLogger("memory.vector_store")


class VectorStoreError(Exception):
    """向量存储错误"""

    pass


class VectorStore:
    """向量存储 - 使用sqlite-vec实现语义检索"""

    def __init__(self, db_path: str, embedding_dim: int = 768):
        """
        初始化向量存储

        Args:
            db_path: 数据库文件路径
            embedding_dim: 嵌入向量维度 (默认768 for Ollama nomic-embed-text)
        """
        self.db_path = Path(db_path)
        self.embedding_dim = embedding_dim
        self._conn: sqlite3.Connection | None = None
        self._embedding_func: Callable[[str], list[float]] | None = None

        self._init_db()

    def _init_db(self):
        """初始化数据库"""
        try:
            import sqlite_vec

            self._conn = sqlite3.connect(str(self.db_path))
            self._conn.enable_load_extension(True)
            sqlite_vec.load(self._conn)
            self._conn.enable_load_extension(False)

            # 创建向量表
            self._create_tables()
            logger.info(f"向量存储初始化成功: {self.db_path}")
        except ImportError:
            logger.warning("sqlite-vec未安装，使用回退模式")
            self._conn = sqlite3.connect(str(self.db_path))
            self._create_fallback_tables()
        except Exception as e:
            raise VectorStoreError(f"初始化失败: {e}") from e

    def _create_tables(self):
        """创建向量表结构"""
        # 向量记忆表 (只存储id和向量)
        self._conn.execute(
            f"""
            CREATE VIRTUAL TABLE IF NOT EXISTS vec_memories USING vec0(
                memory_id TEXT PRIMARY KEY,
                embedding FLOAT[{self.embedding_dim}]
            )
        """
        )

        # 元数据表（存储完整记忆内容）
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memory_metadata (
                memory_id TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                memory_type TEXT,
                timestamp TEXT,
                game_time TEXT,
                location TEXT,
                importance REAL,
                emotional_tags TEXT,
                perception_level TEXT,
                confidence REAL,
                source TEXT,
                is_gossip INTEGER,
                related_memories TEXT,
                FOREIGN KEY (memory_id) REFERENCES vec_memories(memory_id)
            )
        """
        )

        # 创建索引
        self._conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_memories_time
            ON memory_metadata(timestamp)
        """
        )
        self._conn.execute(
            """
            CREATE INDEX IF NOT EXISTS idx_memories_location
            ON memory_metadata(location)
        """
        )

        self._conn.commit()

    def _create_fallback_tables(self):
        """创建回退表结构（无向量支持时使用）"""
        self._conn.execute(
            """
            CREATE TABLE IF NOT EXISTS memory_metadata (
                memory_id TEXT PRIMARY KEY,
                content TEXT NOT NULL,
                memory_type TEXT,
                timestamp TEXT,
                game_time TEXT,
                location TEXT,
                importance REAL,
                emotional_tags TEXT,
                perception_level TEXT,
                confidence REAL,
                source TEXT,
                is_gossip INTEGER,
                related_memories TEXT
            )
        """
        )
        self._conn.commit()

    def set_embedding_function(self, func: callable):
        """
        设置嵌入生成函数

        Args:
            func: 接收文本返回向量列表的函数
        """
        self._embedding_func = func

    def _generate_embedding(self, text: str) -> list[float]:
        """生成文本嵌入"""
        if self._embedding_func:
            return self._embedding_func(text)

        # 回退：使用简单的哈希嵌入（仅用于测试）
        import hashlib

        hash_val = hashlib.md5(text.encode()).hexdigest()
        # 生成指定维度的伪向量
        embedding = []
        for i in range(self.embedding_dim):
            idx = (i * 2) % 32
            val = int(hash_val[idx : idx + 2], 16) / 255.0
            embedding.append(val)
        return embedding

    def add_memory(self, entry: MemoryEntry) -> bool:
        """
        添加记忆到向量存储

        Args:
            entry: 记忆条目

        Returns:
            bool: 是否成功
        """
        try:
            # 生成嵌入
            embedding = entry.embedding or self._generate_embedding(entry.content)

            # 插入向量表（只存储id和embedding）
            try:
                import json

                embedding_json = json.dumps(embedding)
                self._conn.execute(
                    """
                    INSERT INTO vec_memories
                    (memory_id, embedding)
                    VALUES (?, vec_f32(?))
                """,
                    (entry.id, embedding_json),
                )
            except Exception as e:
                # 可能是sqlite-vec不可用，使用回退
                logger.debug(f"向量插入失败，使用回退: {e}")

            # 插入元数据
            self._conn.execute(
                """
                INSERT OR REPLACE INTO memory_metadata
                (memory_id, content, memory_type, timestamp, game_time, location,
                 importance, emotional_tags, perception_level, confidence,
                 source, is_gossip, related_memories)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    entry.id,
                    entry.content,
                    entry.memory_type.value,
                    entry.timestamp.isoformat(),
                    entry.game_time,
                    entry.location,
                    entry.importance,
                    json.dumps(entry.emotional_tags),
                    entry.perception_level.name,
                    entry.confidence,
                    entry.source,
                    1 if entry.is_gossip else 0,
                    json.dumps(entry.related_memories),
                ),
            )

            self._conn.commit()
            return True
        except Exception as e:
            logger.error(f"添加记忆失败: {e}")
            return False

    def search_similar(
        self,
        query: str,
        top_k: int = 5,
        memory_type: MemoryType | None = None,
        min_importance: float = 0.0,
    ) -> list[tuple[MemoryEntry, float]]:
        """
        语义搜索相似记忆

        Args:
            query: 查询文本
            top_k: 返回结果数量
            memory_type: 筛选特定类型
            min_importance: 最小重要性

        Returns:
            List[Tuple[MemoryEntry, float]]: (记忆条目, 相似度分数)
        """
        try:
            query_embedding = self._generate_embedding(query)

            # 构建查询
            # 注意：sqlite-vec 需要使用 k = ? 语法（值必须直接嵌入SQL）
            type_filter_sql = "AND m.memory_type = ?" if memory_type else ""
            sql = f"""
                SELECT
                    v.memory_id,
                    m.content,
                    m.memory_type,
                    m.timestamp,
                    m.game_time,
                    m.location,
                    m.importance,
                    m.emotional_tags,
                    m.perception_level,
                    m.confidence,
                    m.source,
                    m.is_gossip,
                    m.related_memories,
                    distance
                FROM vec_memories v
                JOIN memory_metadata m ON v.memory_id = m.memory_id
                WHERE v.embedding MATCH vec_f32(?)
                    AND m.importance >= ?
                    AND k = {top_k}
                    {type_filter_sql}
                ORDER BY distance
            """

            # 将嵌入向量转换为JSON字符串
            import json

            embedding_json = json.dumps(query_embedding)

            params = [embedding_json, min_importance]

            # 类型筛选参数
            if memory_type:
                params.append(memory_type.value)

            cursor = self._conn.execute(sql, params)
            results = []

            for row in cursor.fetchall():
                entry = MemoryEntry(
                    id=row[0],
                    content=row[1],
                    memory_type=MemoryType(row[2]),
                    timestamp=datetime.fromisoformat(row[3]),
                    game_time=row[4],
                    location=row[5],
                    importance=row[6],
                    emotional_tags=json.loads(row[7]) if row[7] else [],
                    perception_level=PerceptionLevel[row[8]] if row[8] else PerceptionLevel.DIRECT,
                    confidence=row[9],
                    source=row[10],
                    is_gossip=bool(row[11]),
                    related_memories=json.loads(row[12]) if row[12] else [],
                )
                # distance越小越相似，转换为分数 (0-1)
                score = 1.0 / (1.0 + row[13])
                results.append((entry, score))

            return results
        except Exception as e:
            logger.error(f"向量搜索失败: {e}")
            # 回退到关键词搜索
            return self._fallback_keyword_search(query, top_k, memory_type)

    def _fallback_keyword_search(
        self, query: str, top_k: int, memory_type: MemoryType | None
    ) -> list[tuple[MemoryEntry, float]]:
        """关键词搜索回退"""
        sql = """
            SELECT * FROM memory_metadata
            WHERE content LIKE ?
            {type_filter}
            ORDER BY importance DESC, timestamp DESC
            LIMIT ?
        """
        params = [f"%{query}%"]

        if memory_type:
            sql = sql.format(type_filter="AND memory_type = ?")
            params.append(memory_type.value)
        else:
            sql = sql.format(type_filter="")

        params.append(top_k)

        cursor = self._conn.execute(sql, params)
        results = []

        for row in cursor.fetchall():
            entry = MemoryEntry(
                id=row[0],
                content=row[1],
                memory_type=MemoryType(row[2]),
                timestamp=datetime.fromisoformat(row[3]),
                game_time=row[4],
                location=row[5],
                importance=row[6],
                emotional_tags=json.loads(row[7]) if row[7] else [],
                perception_level=row[8],
                confidence=row[9],
                source=row[10],
                is_gossip=bool(row[11]),
                related_memories=json.loads(row[12]) if row[12] else [],
            )
            results.append((entry, 0.5))  # 默认分数

        return results

    def get_recent(self, limit: int = 10) -> list[MemoryEntry]:
        """获取最近记忆"""
        cursor = self._conn.execute(
            """
            SELECT * FROM memory_metadata
            ORDER BY timestamp DESC
            LIMIT ?
        """,
            (limit,),
        )

        results = []
        for row in cursor.fetchall():
            entry = MemoryEntry(
                id=row[0],
                content=row[1],
                memory_type=MemoryType(row[2]),
                timestamp=datetime.fromisoformat(row[3]),
                game_time=row[4],
                location=row[5],
                importance=row[6],
                emotional_tags=json.loads(row[7]) if row[7] else [],
                perception_level=row[8],
                confidence=row[9],
                source=row[10],
                is_gossip=bool(row[11]),
                related_memories=json.loads(row[12]) if row[12] else [],
            )
            results.append(entry)

        return results

    def delete_old_memories(self, before: datetime) -> int:
        """删除旧记忆"""
        cursor = self._conn.execute(
            """
            DELETE FROM memory_metadata
            WHERE timestamp < ?
        """,
            (before.isoformat(),),
        )

        # 同时删除向量
        with contextlib.suppress(Exception):
            self._conn.execute(
                """
                DELETE FROM vec_memories
                WHERE timestamp < ?
            """,
                (before.isoformat(),),
            )

        self._conn.commit()
        return cursor.rowcount

    def close(self):
        """关闭连接"""
        if self._conn:
            self._conn.close()
            self._conn = None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()

    # ==================== 新增方法 ====================

    def count(self) -> int:
        """
        获取记忆总数

        Returns:
            int: 记忆条目总数
        """
        try:
            cursor = self._conn.execute("SELECT COUNT(*) FROM memory_metadata")
            return cursor.fetchone()[0]
        except Exception as e:
            logger.error(f"获取记忆总数失败: {e}")
            return 0

    def get_before(self, cutoff: datetime) -> list[MemoryEntry]:
        """
        获取指定时间之前的所有记忆

        Args:
            cutoff: 截止时间

        Returns:
            List[MemoryEntry]: 记忆列表
        """
        try:
            cursor = self._conn.execute(
                """
                SELECT * FROM memory_metadata
                WHERE timestamp < ?
                ORDER BY timestamp DESC
            """,
                (cutoff.isoformat(),),
            )

            results = []
            for row in cursor.fetchall():
                entry = MemoryEntry(
                    id=row[0],
                    content=row[1],
                    memory_type=MemoryType(row[2]) if row[2] else MemoryType.OBSERVATION,
                    timestamp=datetime.fromisoformat(row[3]) if row[3] else datetime.now(),
                    game_time=row[4],
                    location=row[5],
                    importance=row[6] if row[6] is not None else 0.5,
                    emotional_tags=json.loads(row[7]) if row[7] else [],
                    perception_level=PerceptionLevel[row[8]] if row[8] else PerceptionLevel.DIRECT,
                    confidence=row[9] if row[9] is not None else 1.0,
                    source=row[10],
                    is_gossip=bool(row[11]),
                    related_memories=json.loads(row[12]) if row[12] else [],
                )
                results.append(entry)
            return results
        except Exception as e:
            logger.error(f"获取历史记忆失败: {e}")
            return []

    def batch_add(self, entries: list[MemoryEntry]) -> tuple[int, int]:
        """
        批量添加记忆

        Args:
            entries: 记忆条目列表

        Returns:
            Tuple[int, int]: (成功数量, 失败数量)
        """
        success = 0
        failed = 0

        for entry in entries:
            if self.add_memory(entry):
                success += 1
            else:
                failed += 1

        return success, failed

    def update_memory(self, memory_id: str, entry: MemoryEntry) -> bool:
        """
        更新记忆内容

        Args:
            memory_id: 记忆ID
            entry: 新的记忆内容

        Returns:
            bool: 是否成功
        """
        try:
            self._conn.execute(
                """
                UPDATE memory_metadata SET
                    content = ?,
                    memory_type = ?,
                    timestamp = ?,
                    game_time = ?,
                    location = ?,
                    importance = ?,
                    emotional_tags = ?,
                    perception_level = ?,
                    confidence = ?,
                    source = ?,
                    is_gossip = ?,
                    related_memories = ?
                WHERE memory_id = ?
            """,
                (
                    entry.content,
                    entry.memory_type.value,
                    entry.timestamp.isoformat(),
                    entry.game_time,
                    entry.location,
                    entry.importance,
                    json.dumps(entry.emotional_tags),
                    entry.perception_level.name,
                    entry.confidence,
                    entry.source,
                    1 if entry.is_gossip else 0,
                    json.dumps(entry.related_memories),
                    memory_id,
                ),
            )
            self._conn.commit()
            return True
        except Exception as e:
            logger.error(f"更新记忆失败: {e}")
            return False

    def delete_memory(self, memory_id: str) -> bool:
        """
        删除指定记忆

        Args:
            memory_id: 记忆ID

        Returns:
            bool: 是否成功
        """
        try:
            # 删除元数据
            self._conn.execute("DELETE FROM memory_metadata WHERE memory_id = ?", (memory_id,))
            # 删除向量
            with contextlib.suppress(Exception):
                self._conn.execute("DELETE FROM vec_memories WHERE memory_id = ?", (memory_id,))
            self._conn.commit()
            return True
        except Exception as e:
            logger.error(f"删除记忆失败: {e}")
            return False

    def get_by_id(self, memory_id: str) -> MemoryEntry | None:
        """
        根据ID获取记忆

        Args:
            memory_id: 记忆ID

        Returns:
            Optional[MemoryEntry]: 记忆条目或None
        """
        try:
            cursor = self._conn.execute(
                "SELECT * FROM memory_metadata WHERE memory_id = ?", (memory_id,)
            )
            row = cursor.fetchone()
            if not row:
                return None

            return MemoryEntry(
                id=row[0],
                content=row[1],
                memory_type=MemoryType(row[2]) if row[2] else MemoryType.OBSERVATION,
                timestamp=datetime.fromisoformat(row[3]) if row[3] else datetime.now(),
                game_time=row[4],
                location=row[5],
                importance=row[6] if row[6] is not None else 0.5,
                emotional_tags=json.loads(row[7]) if row[7] else [],
                perception_level=PerceptionLevel[row[8]] if row[8] else PerceptionLevel.DIRECT,
                confidence=row[9] if row[9] is not None else 1.0,
                source=row[10],
                is_gossip=bool(row[11]),
                related_memories=json.loads(row[12]) if row[12] else [],
            )
        except Exception as e:
            logger.error(f"获取记忆失败: {e}")
            return None

    def get_stats(self) -> dict[str, Any]:
        """
        获取存储统计信息

        Returns:
            Dict: 统计信息
        """
        try:
            total = self.count()

            # 按类型统计
            cursor = self._conn.execute(
                """
                SELECT memory_type, COUNT(*) FROM memory_metadata
                GROUP BY memory_type
            """
            )
            by_type = {row[0]: row[1] for row in cursor.fetchall()}

            # 按重要性统计
            cursor = self._conn.execute(
                """
                SELECT
                    CASE
                        WHEN importance >= 0.8 THEN 'high'
                        WHEN importance >= 0.5 THEN 'medium'
                        ELSE 'low'
                    END as level,
                    COUNT(*)
                FROM memory_metadata
                GROUP BY level
            """
            )
            by_importance = {row[0]: row[1] for row in cursor.fetchall()}

            return {"total_memories": total, "by_type": by_type, "by_importance": by_importance}
        except Exception as e:
            logger.error(f"获取统计信息失败: {e}")
            return {"total_memories": 0, "by_type": {}, "by_importance": {}}
