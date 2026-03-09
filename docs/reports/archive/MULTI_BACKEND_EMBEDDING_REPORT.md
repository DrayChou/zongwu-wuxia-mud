# 综武MUD 多后端嵌入系统报告

**日期**: 2026-02-23
**版本**: v2.1.0
**状态**: ✅ 完成

---

## 1. 功能概述

实现多后端支持的嵌入系统，支持优先级自动切换：

```
优先级顺序（可配置）：
1. Ollama 本地服务 ──→ 无需网络，推荐本地部署
2. OpenAI 兼容 API ──→ 更高质量，如 oh.ido.mom
3. 哈希回退 ───────→ 无外部依赖，稳定可用
```

---

## 2. 配置文件

### 2.1 文件位置
```
data/config/embedding_config.json
```

### 2.2 配置示例

```json
{
  "provider_priority": ["ollama", "openai_compatible", "hash_fallback"],

  "providers": {
    "ollama": {
      "enabled": true,
      "base_url": "http://localhost:11434",
      "model": "nomic-embed-text",
      "dim": 768,
      "timeout": 10
    },

    "openai_compatible": {
      "enabled": false,
      "base_url": "https://oh.ido.mom/v1",
      "model": "text-embedding-3-small",
      "api_key": "",
      "dim": 1536,
      "timeout": 30
    },

    "hash_fallback": {
      "enabled": true,
      "dim": 768
    }
  },

  "performance": {
    "cache_enabled": true,
    "cache_size": 1000,
    "retry_attempts": 2,
    "retry_delay": 1.0
  }
}
```

---

## 3. 环境变量

| 变量名 | 说明 | 示例 |
|--------|------|------|
| `EMBEDDING_CONFIG` | 配置文件路径 | `./data/config/embedding_config.json` |
| `OLLAMA_BASE_URL` | Ollama 服务地址 | `http://localhost:11434` |
| `EMBEDDING_API_KEY` | API 密钥 | `sk-xxx` |
| `EMBEDDING_API_BASE` | API 基础地址 | `https://oh.ido.mom/v1` |

---

## 4. 支持的嵌入模型

### 4.1 Ollama 本地模型

| 模型 | 维度 | 特点 | 大小 |
|------|------|------|------|
| nomic-embed-text | 768 | 轻量快速，推荐 | ~270MB |
| mxbai-embed-large | 1024 | 更高质量 | ~670MB |
| snowflake-arctic-embed | 1024 | Snowflake 出品 | ~550MB |

### 4.2 OpenAI 兼容 API 模型

| 模型 | 维度 | 特点 |
|------|------|------|
| text-embedding-3-small | 1536 | OpenAI 轻量级，推荐 |
| text-embedding-3-large | 3072 | OpenAI 高质量 |
| BAAI/bge-large-zh-v1.5 | 1024 | 中文效果好 |

---

## 5. 代码示例

### 5.1 基础使用

```python
from core.memory import (
    MemoryManager,
    MemoryEntry,
    MemoryType,
    get_status,
    init_config,
)

# 可选：初始化配置
init_config('./data/config/embedding_config.json')

# 查看当前使用的提供商
status = get_status()
print(f"当前提供商: {status['active_provider']}")
print(f"嵌入维度: {status['dimension']}")

# 正常使用记忆系统
manager = MemoryManager('npc_001')
memory = MemoryEntry(
    content='玩家送给我一瓶好酒',
    memory_type=MemoryType.DIALOGUE,
    importance=0.8
)
manager.add_memory(memory)

# 检索
results = manager.retrieve_memories('玩家送礼', top_k=5)
```

### 5.2 动态切换提供商

```python
from core.memory import configure_provider, get_status

# 启用 API 站点
configure_provider(
    'openai_compatible',
    base_url='https://oh.ido.mom/v1',
    model='text-embedding-3-small',
    api_key='sk-your-key',
    enabled=True
)

# 查看新状态
status = get_status()
print(f"当前提供商: {status['active_provider']}")
```

### 5.3 查看系统状态

```python
from core.memory import get_status

status = get_status()
print(f"活动提供商: {status['active_provider']}")
print(f"嵌入维度: {status['dimension']}")

for name, info in status['providers'].items():
    print(f"  {name}:")
    print(f"    启用: {info['enabled']}")
    print(f"    可用: {info['available']}")
    print(f"    模型: {info['model']}")
```

---

## 6. 测试结果

### 6.1 单元测试
```
============================= test session ==============================
platform darwin -- Python 3.12.12, pytest-9.0.2

tests/test_memory_system.py ...................................  [100%]

============================== 35 passed ==============================
```

### 6.2 功能验证
```
=== 多后端嵌入系统测试 ===

系统状态:
  活动提供商: ollama
  嵌入维度: 768

提供商状态:
  ollama: enabled=True, available=True, model=nomic-embed-text
  openai_compatible: enabled=False, available=False, model=text-embedding-3-small
  hash_fallback: enabled=True, available=True, model=unknown

嵌入生成测试:
  输入: "玩家送给我一瓶好酒"
  输出维度: 768
  前5个值: [-0.1424, 1.2266, -3.2435, 0.8445, 1.022]

✅ 多后端嵌入系统工作正常！
```

### 6.3 代码质量
```
$ uv run ruff check core/memory/
All checks passed! ✅
```

---

## 7. 架构设计

### 7.1 模块结构
```
core/memory/embeddings.py
├── 配置加载 (init_config, _load_config)
├── 提供商检测
│   ├── _check_ollama_available
│   └── _check_api_available
├── 嵌入生成
│   ├── _get_ollama_embeddings
│   ├── _get_api_embeddings
│   └── _hash_embedding
├── 主入口
│   └── generate_embedding (自动选择最佳后端)
└── 工具函数
    ├── get_status
    ├── configure_provider
    └── cached_embedding
```

### 7.2 降级流程
```
generate_embedding(text)
    │
    ├── 尝试 Provider 1 (如 Ollama)
    │   ├── 检测可用性 → 缓存结果 (30s)
    │   ├── 调用 API
    │   └── 成功 → 返回嵌入
    │   └── 失败 → 标记不可用
    │
    ├── 尝试 Provider 2 (如 API)
    │   └── ...
    │
    └── 所有失败 → 哈希回退
        └── 返回确定性伪随机向量
```

---

## 8. 性能对比

| 后端 | 速度 | 质量 | 网络依赖 | 成本 |
|------|------|------|----------|------|
| Ollama 本地 | ~15ms | 良好 | 无 | 免费 |
| API 站点 | ~100ms | 优秀 | 需要 | 按量计费 |
| 哈希回退 | ~0.1ms | 一般 | 无 | 免费 |

---

## 9. 常见问题

### Q1: 如何设置 oh.ido.mom？

编辑 `data/config/embedding_config.json`：
```json
{
  "provider_priority": ["openai_compatible", "ollama"],
  "providers": {
    "openai_compatible": {
      "enabled": true,
      "base_url": "https://oh.ido.mom/v1",
      "model": "text-embedding-3-small",
      "api_key": "your-api-key-here"
    }
  }
}
```

或使用环境变量：
```bash
export EMBEDDING_API_KEY="sk-xxx"
export EMBEDDING_API_BASE="https://oh.ido.mom/v1"
```

### Q2: Ollama 和 API 可以同时配置吗？

可以。系统会按 `provider_priority` 顺序尝试，第一个可用的将被使用。如果某个提供商失败，会自动尝试下一个。

### Q3: 如何验证配置是否生效？

```python
from core.memory import get_status
status = get_status()
print(f"活动提供商: {status['active_provider']}")
```

### Q4: 缓存机制如何工作？

- **提供商可用性缓存**: 30秒，避免频繁检测
- **嵌入结果缓存**: LRU 缓存 1000 条，相同文本直接返回

---

## 10. 后续建议

### 10.1 短期优化
- [ ] 添加嵌入结果持久化缓存（SQLite）
- [ ] 添加嵌入生成耗时监控
- [ ] 支持批量嵌入请求

### 10.2 长期规划
- [ ] 支持更多嵌入提供商（Cohere, Jina 等）
- [ ] 嵌入质量自动评估
- [ ] 自适应维度选择

---

## 附录: 快速验证

```bash
# 1. 检查配置
cat data/config/embedding_config.json

# 2. 运行测试
uv run python -m pytest tests/test_memory_system.py -v

# 3. 检查代码风格
uv run ruff check core/memory/

# 4. 验证嵌入功能
uv run python -c "from core.memory import get_status, generate_embedding; \
  print(get_status()); print(len(generate_embedding('test')))"

# 5. 运行游戏
uv run python main.py --simple
```

---

**报告生成时间**: 2026-02-23
**状态**: ✅ 集成完成，测试通过
