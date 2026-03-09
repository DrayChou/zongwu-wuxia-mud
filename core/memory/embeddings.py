# -*- coding: utf-8 -*-
"""
嵌入向量生成模块 - 多后端支持
优先级：Ollama本地 -> OpenAI兼容API -> 哈希回退
"""
import hashlib
import json
import logging
import os
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from functools import lru_cache
from pathlib import Path
from typing import Any

logger = logging.getLogger("memory.embeddings")

# 全局配置
_config: dict[str, Any] = {
    "provider_priority": ["ollama", "openai_compatible", "hash_fallback"],
    "providers": {},
    "performance": {
        "cache_enabled": True,
        "cache_size": 1000,
        "retry_attempts": 2,
        "retry_delay": 1.0,
    },
    "_provider_status": {},  # 运行时状态缓存
}

# 默认配置
DEFAULT_CONFIG = {
    "ollama": {
        "enabled": True,
        "base_url": "http://localhost:11434",
        "model": "nomic-embed-text",
        "dim": 768,
        "timeout": 10,
    },
    "openai_compatible": {
        "enabled": False,
        "base_url": "https://oh.ido.mom/v1",
        "model": "text-embedding-3-small",
        "api_key": "",
        "dim": 1536,
        "timeout": 30,
    },
    "hash_fallback": {
        "enabled": True,
        "dim": 768,
    },
}


def _load_config(config_path: str | None = None) -> dict:
    """加载配置文件"""
    if config_path is None:
        config_path = os.environ.get("EMBEDDING_CONFIG", "./data/config/embedding_config.json")

    config_file = Path(config_path)
    if config_file.exists():
        try:
            with open(config_file, encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.warning(f"加载嵌入配置失败: {e}，使用默认配置")

    return {}


def init_config(config_path: str | None = None) -> None:
    """初始化配置"""
    global _config

    loaded = _load_config(config_path)

    # 合并配置
    _config["provider_priority"] = loaded.get(
        "provider_priority", ["ollama", "openai_compatible", "hash_fallback"]
    )
    _config["providers"] = loaded.get("providers", DEFAULT_CONFIG)
    _config["performance"] = loaded.get(
        "performance",
        {
            "cache_enabled": True,
            "cache_size": 1000,
            "retry_attempts": 2,
            "retry_delay": 1.0,
        },
    )

    # 环境变量覆盖
    if os.environ.get("OLLAMA_BASE_URL"):
        _config["providers"]["ollama"]["base_url"] = os.environ["OLLAMA_BASE_URL"]
    if os.environ.get("EMBEDDING_API_KEY"):
        _config["providers"]["openai_compatible"]["api_key"] = os.environ["EMBEDDING_API_KEY"]
    if os.environ.get("EMBEDDING_API_BASE"):
        _config["providers"]["openai_compatible"]["base_url"] = os.environ["EMBEDDING_API_BASE"]

    logger.debug(f"嵌入配置初始化完成: {_config['provider_priority']}")


def _check_ollama_available(config: dict) -> bool:
    """检查 Ollama 服务是否可用"""
    try:
        url = f"{config['base_url']}/api/tags"
        req = urllib.request.Request(url, method="GET")
        with urllib.request.urlopen(req, timeout=2) as response:
            return response.status == 200
    except Exception:
        return False


def _check_api_available(config: dict) -> bool:
    """检查 OpenAI 兼容 API 是否可用"""
    if not config.get("api_key"):
        return False
    try:
        # 简单检查：尝试获取模型列表或发送空请求
        url = f"{config['base_url']}/models"
        req = urllib.request.Request(
            url, headers={"Authorization": f"Bearer {config['api_key']}"}, method="GET"
        )
        with urllib.request.urlopen(req, timeout=5) as response:
            return response.status == 200
    except Exception:
        return False


def _get_provider_status(provider: str) -> bool:
    """获取提供商可用状态（带缓存）"""
    global _config

    status_key = f"{provider}_available"
    last_check = _config["_provider_status"].get(f"{provider}_last_check", 0)
    cache_ttl = 30  # 30秒缓存

    # 检查缓存是否有效
    if time.time() - last_check < cache_ttl:
        return _config["_provider_status"].get(status_key, False)

    # 重新检测
    provider_config = _config["providers"].get(provider, {})
    if not provider_config.get("enabled", False):
        available = False
    elif provider == "ollama":
        available = _check_ollama_available(provider_config)
    elif provider == "openai_compatible":
        available = _check_api_available(provider_config)
    elif provider == "hash_fallback":
        available = True
    else:
        available = False

    _config["_provider_status"][status_key] = available
    _config["_provider_status"][f"{provider}_last_check"] = time.time()

    if available:
        logger.info(f"嵌入提供商可用: {provider}")
    else:
        logger.debug(f"嵌入提供商不可用: {provider}")

    return available


def _get_ollama_embeddings(text: str, config: dict) -> list[float] | None:
    """使用 Ollama API 生成嵌入"""
    try:
        url = f"{config['base_url']}/api/embeddings"
        data = {"model": config["model"], "prompt": text}

        req = urllib.request.Request(
            url,
            data=json.dumps(data).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=config.get("timeout", 10)) as response:
            result = json.loads(response.read().decode("utf-8"))
            embedding = result.get("embedding", [])
            if embedding:
                return embedding

    except Exception as e:
        logger.debug(f"Ollama 嵌入失败: {e}")

    return None


def _get_api_embeddings(text: str, config: dict) -> list[float] | None:
    """使用 OpenAI 兼容 API 生成嵌入"""
    try:
        url = f"{config['base_url']}/embeddings"
        data = {"model": config["model"], "input": text}

        req = urllib.request.Request(
            url,
            data=json.dumps(data).encode("utf-8"),
            headers={
                "Content-Type": "application/json",
                "Authorization": f"Bearer {config['api_key']}",
            },
            method="POST",
        )

        with urllib.request.urlopen(req, timeout=config.get("timeout", 30)) as response:
            result = json.loads(response.read().decode("utf-8"))
            # OpenAI格式: data[0].embedding
            if "data" in result and len(result["data"]) > 0:
                return result["data"][0].get("embedding", [])

    except Exception as e:
        logger.debug(f"API 嵌入失败: {e}")

    return None


def _hash_embedding(text: str, dim: int = 768) -> list[float]:
    """基于哈希的简单嵌入生成（回退方案）"""
    hash_val = hashlib.md5(text.encode()).hexdigest()
    embedding = []
    hash_len = len(hash_val)

    for i in range(dim):
        idx = (i * 2) % hash_len
        val = int(hash_val[idx : idx + 2], 16) / 255.0
        val = (val - 0.5) * 2
        embedding.append(val)

    return embedding


def _try_provider(provider: str, text: str) -> list[float] | None:
    """尝试使用指定提供商生成嵌入"""
    config = _config["providers"].get(provider, {})

    if not config.get("enabled", False):
        return None

    if provider == "ollama":
        return _get_ollama_embeddings(text, config)
    elif provider == "openai_compatible":
        return _get_api_embeddings(text, config)
    elif provider == "hash_fallback":
        dim = config.get("dim", 768)
        return _hash_embedding(text, dim)

    return None


def generate_embedding(text: str) -> list[float]:
    """
    生成文本嵌入向量

    按配置优先级尝试各提供商，失败时自动降级

    Args:
        text: 输入文本

    Returns:
        嵌入向量列表
    """
    global _config

    # 延迟初始化配置
    if not _config["providers"]:
        init_config()

    last_error = None

    # 按优先级尝试各提供商
    for provider in _config["provider_priority"]:
        # 快速检查可用性
        if not _get_provider_status(provider):
            continue

        # 尝试生成（带重试）
        retry_attempts = _config["performance"].get("retry_attempts", 1)
        retry_delay = _config["performance"].get("retry_delay", 1.0)

        for attempt in range(retry_attempts):
            try:
                embedding = _try_provider(provider, text)
                if embedding:
                    logger.debug(f"使用 {provider} 生成嵌入，维度: {len(embedding)}")
                    return embedding
            except Exception as e:
                last_error = e
                if attempt < retry_attempts - 1:
                    time.sleep(retry_delay)
                continue

        # 标记该提供商不可用（下次重新检测）
        _config["_provider_status"][f"{provider}_available"] = False

    # 最终回退：哈希嵌入
    logger.warning(f"所有嵌入提供商都失败，使用哈希回退: {last_error}")
    return _hash_embedding(text, 768)


@lru_cache(maxsize=1000)
def cached_embedding(text: str) -> tuple[float, ...]:
    """缓存的嵌入生成"""
    embedding = generate_embedding(text)
    return tuple(embedding)


def create_embedding_function() -> Callable[[str], list[float]]:
    """创建嵌入函数（用于注入到 VectorStore）"""
    return generate_embedding


def get_embedding_dimension() -> int:
    """获取当前嵌入维度"""
    global _config

    if not _config["providers"]:
        init_config()

    # 返回第一个可用提供商的维度
    for provider in _config["provider_priority"]:
        if _get_provider_status(provider):
            config = _config["providers"].get(provider, {})
            return config.get("dim", 768)

    return 768


def get_active_provider() -> str:
    """获取当前活动的提供商"""
    global _config

    if not _config["providers"]:
        init_config()

    for provider in _config["provider_priority"]:
        if _get_provider_status(provider):
            return provider

    return "hash_fallback"


def get_provider_config(provider: str | None = None) -> dict:
    """获取提供商配置"""
    global _config

    if not _config["providers"]:
        init_config()

    if provider is None:
        provider = get_active_provider()

    return _config["providers"].get(provider, {})


def configure_provider(
    provider: str,
    base_url: str | None = None,
    model: str | None = None,
    api_key: str | None = None,
    enabled: bool | None = None,
) -> bool:
    """
    配置指定提供商

    Args:
        provider: 提供商名称 (ollama, openai_compatible, hash_fallback)
        base_url: 服务地址
        model: 模型名称
        api_key: API密钥
        enabled: 是否启用

    Returns:
        配置是否成功
    """
    global _config

    if provider not in _config["providers"]:
        _config["providers"][provider] = DEFAULT_CONFIG.get(provider, {}).copy()

    config = _config["providers"][provider]

    if base_url is not None:
        config["base_url"] = base_url
    if model is not None:
        config["model"] = model
    if api_key is not None:
        config["api_key"] = api_key
    if enabled is not None:
        config["enabled"] = enabled

    # 重置状态缓存
    _config["_provider_status"][f"{provider}_available"] = None
    _config["_provider_status"][f"{provider}_last_check"] = 0

    # 检测可用性
    return _get_provider_status(provider)


def get_status() -> dict:
    """获取嵌入系统状态"""
    global _config

    if not _config["providers"]:
        init_config()

    status = {
        "active_provider": get_active_provider(),
        "dimension": get_embedding_dimension(),
        "providers": {},
    }

    for provider in _config["provider_priority"]:
        config = _config["providers"].get(provider, {})
        status["providers"][provider] = {
            "enabled": config.get("enabled", False),
            "available": _get_provider_status(provider),
            "model": config.get("model", "unknown"),
            "dim": config.get("dim", 768),
        }

    return status


def preload() -> bool:
    """预检测嵌入服务（应用启动时调用）"""
    global _config

    if not _config["providers"]:
        init_config()

    active = get_active_provider()
    available = active != "hash_fallback"

    if available:
        logger.info(f"嵌入服务已就绪: {active}")
    else:
        logger.warning("无可用嵌入服务，将使用哈希回退")

    return available


# 支持的嵌入模型配置
EMBEDDING_MODELS = {
    # Ollama 模型
    "nomic-embed-text": {
        "provider": "ollama",
        "dim": 768,
        "description": "Nomic轻量级嵌入模型",
        "size": "~270MB",
    },
    "mxbai-embed-large": {
        "provider": "ollama",
        "dim": 1024,
        "description": "MXBAI高质量嵌入模型",
        "size": "~670MB",
    },
    "snowflake-arctic-embed": {
        "provider": "ollama",
        "dim": 1024,
        "description": "Snowflake嵌入模型",
        "size": "~550MB",
    },
    # OpenAI 兼容模型
    "text-embedding-3-small": {
        "provider": "openai_compatible",
        "dim": 1536,
        "description": "OpenAI轻量级嵌入",
        "size": "API",
    },
    "text-embedding-3-large": {
        "provider": "openai_compatible",
        "dim": 3072,
        "description": "OpenAI高质量嵌入",
        "size": "API",
    },
    "BAAI/bge-large-zh-v1.5": {
        "provider": "openai_compatible",
        "dim": 1024,
        "description": "BGE中文嵌入模型",
        "size": "API",
    },
}


def list_models() -> dict:
    """列出支持的嵌入模型"""
    return EMBEDDING_MODELS.copy()
