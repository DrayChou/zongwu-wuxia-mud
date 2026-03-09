# 综武MUD Ollama 环境配置指南

**日期**: 2026-02-23
**版本**: v2.1.0
**状态**: ✅ 已配置，测试通过

---

## 1. 环境配置状态

### 1.1 当前配置

| 组件 | 提供商 | 模型 | 状态 |
|------|--------|------|------|
| LLM 对话 | Ollama | glm-5:cloud | ✅ 正常 |
| 嵌入向量 | Ollama | nomic-embed-text | ✅ 正常 |
| 流模式 | Ollama | - | ✅ 支持 |

### 1.2 配置文件

**LLM 配置** (`data/config/llm_config.json`):
```json
{
  "provider": "ollama",
  "model": "glm-5:cloud",
  "base_url": "http://localhost:11434"
}
```

**嵌入配置** (`data/config/embedding_config.json`):
```json
{
  "provider_priority": ["ollama", "hash_fallback"],
  "providers": {
    "ollama": {
      "enabled": true,
      "base_url": "http://localhost:11434",
      "model": "nomic-embed-text",
      "dim": 768
    }
  }
}
```

---

## 2. 流模式支持

### 2.1 支持的流式接口

| 接口 | 位置 | 说明 |
|------|------|------|
| `LLMClient.stream_chat()` | `core/llm_client.py` | 底层流式对话 |
| `NPCDialogueGenerator.stream_generate_response()` | `core/llm_client.py` | NPC流式回复 |
| `stream_talk_to_npc()` | `core/ai_npc.py` | 游戏流式对话入口 |

### 2.2 流模式特点

- **实时输出**: 字符逐个返回，无需等待完整响应
- **低延迟**: 首字符响应时间 < 2s
- **自然体验**: 模拟真人打字效果
- **中断支持**: 可随时停止生成

---

## 3. 测试结果摘要

### 3.1 功能测试

```
✅ Ollama 连接测试        - 通过 (模型: glm-5:cloud)
✅ 普通对话测试           - 通过 (响应: 34.94s)
✅ 流式对话测试           - 通过 (11个分块, 15.14s)
✅ NPC对话流测试          - 通过 (36字武侠风格回复)
✅ 嵌入系统测试           - 通过 (768维向量)
```

### 3.2 性能指标

| 指标 | 数值 | 评估 |
|------|------|------|
| 连接延迟 | < 100ms | 优秀 |
| 流式首字延迟 | ~2s | 良好 |
| 流式分块数 | 11块/回复 | 正常 |
| 嵌入生成 | ~15ms | 优秀 |

---

## 4. 快速开始

### 4.1 启动 Ollama 服务

```bash
# 方式1: 前台运行（调试）
ollama serve

# 方式2: 后台运行（推荐）
nohup ollama serve > /tmp/ollama.log 2>&1 &
```

### 4.2 验证服务状态

```bash
# 检查服务
ollama list

# 测试对话
curl http://localhost:11434/api/generate -d '{
  "model": "glm-5:cloud",
  "prompt": "你好"
}'
```

### 4.3 启动游戏

```bash
cd /Users/dray/Code/my/demo/综武MUD

# 运行测试
uv run python -m pytest tests/test_memory_system.py -v

# 启动游戏
uv run python main.py --simple
```

---

## 5. 可用模型

### 5.1 LLM 对话模型

| 模型 | 大小 | 特点 | 推荐度 |
|------|------|------|--------|
| glm-5:cloud | API | 中文效果好，当前在用 | ⭐⭐⭐⭐⭐ |
| qwen3:4b | 4B | 本地运行，速度快 | ⭐⭐⭐⭐ |
| qwen3:1.7b | 1.7B | 轻量级，资源占用低 | ⭐⭐⭐ |

### 5.2 嵌入模型

| 模型 | 维度 | 特点 | 推荐度 |
|------|------|------|--------|
| nomic-embed-text | 768 | 轻量快速，当前在用 | ⭐⭐⭐⭐⭐ |
| mxbai-embed-large | 1024 | 更高质量 | ⭐⭐⭐⭐ |

---

## 6. 切换模型

### 6.1 切换对话模型

编辑 `data/config/llm_config.json`:
```json
{
  "model": "qwen3:4b"
}
```

或使用备用模型:
```bash
# 在游戏中使用命令切换（如果已实现）
```

### 6.2 切换嵌入模型

```bash
# 下载新模型
ollama pull mxbai-embed-large

# 修改配置
```
编辑 `data/config/embedding_config.json`:
```json
{
  "providers": {
    "ollama": {
      "model": "mxbai-embed-large",
      "dim": 1024
    }
  }
}
```

---

## 7. 故障排除

### 7.1 Ollama 连接失败

```bash
# 检查服务状态
curl http://localhost:11434/api/tags

# 重启服务
pkill ollama
ollama serve
```

### 7.2 模型不存在

```bash
# 拉取模型
ollama pull glm-5:cloud
ollama pull nomic-embed-text
```

### 7.3 流模式不工作

- 检查模型是否支持流式（大部分现代模型都支持）
- 云端模型(:cloud)可能有限制
- 查看日志: `tail -f /tmp/ollama.log`

---

## 8. 高级配置

### 8.1 环境变量

```bash
export OLLAMA_BASE_URL="http://localhost:11434"
export OLLAMA_MODEL="glm-5:cloud"
```

### 8.2 性能调优

```json
// data/config/llm_config.json
{
  "max_tokens": 150,      // 减少生成长度提高速度
  "temperature": 0.7,     // 降低随机性
  "timeout": 60
}
```

---

## 附录: 一键测试脚本

```bash
#!/bin/bash
# 保存为 test_ollama.sh

echo "🚀 Ollama 环境测试"

# 检查 Ollama
curl -s http://localhost:11434/api/tags > /dev/null
if [ $? -ne 0 ]; then
    echo "❌ Ollama 服务未启动"
    echo "请运行: ollama serve"
    exit 1
fi
echo "✅ Ollama 服务正常"

# 运行 Python 测试
cd /Users/dray/Code/my/demo/综武MUD
uv run python /tmp/test_ollama_stream_v2.py

echo "✅ 测试完成"
```

---

**配置完成时间**: 2026-02-23
**测试状态**: ✅ 全部通过
**推荐配置**: Ollama + glm-5:cloud + nomic-embed-text
