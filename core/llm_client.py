# -*- coding: utf-8 -*-
"""
LLM客户端模块 - 支持Ollama、OpenAI等大语言模型
用于为NPC对话提供智能生成能力
"""

import json
import logging
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from enum import Enum
from typing import Any

# 配置日志
logger = logging.getLogger("llm_client")
logger.setLevel(logging.INFO)
if not logger.handlers:
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("[%(name)s] %(levelname)s: %(message)s"))
    logger.addHandler(handler)


class LLMProvider(Enum):
    """LLM提供商"""

    OLLAMA = "ollama"
    OPENAI = "openai"
    DEEPSEEK = "deepseek"
    MOCK = "mock"  # 用于测试


@dataclass
class LLMConfig:
    """LLM配置"""

    provider: LLMProvider = LLMProvider.OLLAMA
    model: str = "qwen3:1.7b"
    base_url: str = "http://localhost:11434"
    api_key: str = ""
    max_tokens: int = 256
    temperature: float = 0.7
    timeout: int = 30
    enabled: bool = True

    # 提示词配置
    system_prompt: str = ""
    max_history: int = 10

    # 回退配置
    fallback_to_template: bool = True


class LLMClient:
    """LLM客户端 - 支持多种后端"""

    def __init__(self, config: LLMConfig | None = None):
        self.config = config or self._load_config()
        self.alternative_models: dict[str, dict] = {}
        self._load_alternative_models()

    def _load_alternative_models(self) -> None:
        """加载备用模型配置"""
        config_path = "./data/config/llm_config.json"
        if os.path.exists(config_path):
            try:
                with open(config_path, encoding="utf-8") as f:
                    data = json.load(f)
                self.alternative_models = data.get("alternative_models", {})
                if self.alternative_models:
                    logger.info(f"加载了 {len(self.alternative_models)} 个备用模型配置")
            except Exception as e:
                logger.warning(f"加载备用模型配置失败: {e}")

    def switch_model(self, model_name: str) -> bool:
        """切换到指定的备用模型

        Args:
            model_name: 备用模型名称（如 'glm_cloud', 'ollama_small'）

        Returns:
            bool: 切换是否成功
        """
        if model_name not in self.alternative_models:
            logger.warning(f"未找到备用模型: {model_name}")
            return False

        model_config = self.alternative_models[model_name]
        old_model = self.config.model

        # 更新配置
        if "provider" in model_config:
            self.config.provider = LLMProvider(model_config["provider"])
        if "model" in model_config:
            self.config.model = model_config["model"]
        if "base_url" in model_config:
            self.config.base_url = model_config["base_url"]
        if "api_key" in model_config:
            self.config.api_key = model_config["api_key"]

        logger.info(f"模型切换: {old_model} -> {self.config.model}")
        return True

    def get_available_models(self) -> list[str]:
        """获取可用的备用模型列表

        Returns:
            List[str]: 备用模型名称列表
        """
        return list(self.alternative_models.keys())

    def _load_config(self) -> LLMConfig:
        """从配置文件加载配置，支持环境变量覆盖"""
        config_path = "./data/config/llm_config.json"
        if os.path.exists(config_path):
            try:
                with open(config_path, encoding="utf-8") as f:
                    data = json.load(f)

                # 支持环境变量覆盖 API Key
                api_key = os.environ.get("LLM_API_KEY", data.get("api_key", ""))

                config = LLMConfig(
                    provider=LLMProvider(data.get("provider", "ollama")),
                    model=data.get("model", "qwen3:1.7b"),
                    base_url=os.environ.get(
                        "LLM_BASE_URL", data.get("base_url", "http://localhost:11434")
                    ),
                    api_key=api_key,
                    max_tokens=data.get("max_tokens", 256),
                    temperature=data.get("temperature", 0.7),
                    timeout=data.get("timeout", 30),
                    enabled=data.get("enabled", True),
                    system_prompt=data.get("system_prompt", ""),
                    max_history=data.get("max_history", 10),
                    fallback_to_template=data.get("fallback_to_template", True),
                )
                # 验证配置
                self._validate_config(config)
                logger.info(f"配置加载成功: provider={config.provider.value}, model={config.model}")
                return config
            except Exception as e:
                logger.warning(f"加载配置失败: {e}，使用默认配置")

        return LLMConfig()

    def _validate_config(self, config: LLMConfig) -> None:
        """验证配置参数有效性

        Raises:
            ValueError: 配置参数无效时抛出
        """
        if config.max_tokens < 1 or config.max_tokens > 4096:
            logger.warning(f"max_tokens={config.max_tokens} 超出推荐范围(1-4096)")
        if config.temperature < 0 or config.temperature > 2:
            logger.warning(f"temperature={config.temperature} 超出推荐范围(0-2)")
        if config.timeout < 1:
            logger.warning(f"timeout={config.timeout} 太短，可能导致超时")

    def is_available(self) -> bool:
        """检查LLM是否可用"""
        if not self.config.enabled:
            return False

        if self.config.provider == LLMProvider.OLLAMA:
            return self._check_ollama()
        elif self.config.provider == LLMProvider.MOCK:
            return True
        else:
            return bool(self.config.api_key)

    def _check_ollama(self) -> bool:
        """检查Ollama服务是否可用"""
        try:
            url = f"{self.config.base_url}/api/tags"
            req = urllib.request.Request(url, method="GET")
            with urllib.request.urlopen(req, timeout=5) as response:
                return response.status == 200
        except Exception:
            return False

    def chat(
        self, messages: list[dict[str, str]], system_prompt: str = "", max_retries: int = 2
    ) -> str:
        """
        发送聊天请求（带重试机制）

        Args:
            messages: 对话历史 [{"role": "user/assistant", "content": "..."}]
            system_prompt: 系统提示词
            max_retries: 最大重试次数，默认2次

        Returns:
            LLM生成的回复
        """
        if not self.config.enabled:
            return ""

        last_error = None
        for attempt in range(max_retries + 1):
            try:
                if self.config.provider == LLMProvider.OLLAMA:
                    result = self._chat_ollama(messages, system_prompt)
                elif self.config.provider == LLMProvider.OPENAI:
                    result = self._chat_openai(messages, system_prompt)
                elif self.config.provider == LLMProvider.DEEPSEEK:
                    result = self._chat_deepseek(messages, system_prompt)
                elif self.config.provider == LLMProvider.MOCK:
                    return "[模拟回复] 这是一个测试回复。"
                else:
                    return ""

                if result:
                    return result

            except Exception as e:
                last_error = e
                if attempt < max_retries:
                    logger.warning(f"LLM 调用失败 (尝试 {attempt + 1}/{max_retries + 1}): {e}")
                    time.sleep(1)  # 重试前等待1秒
                continue

        if last_error:
            logger.error(f"LLM 调用最终失败: {last_error}")
        return ""

    def stream_chat(self, messages: list[dict[str, str]], system_prompt: str = "") -> Any:
        """
        流式发送聊天请求，逐字返回结果

        Args:
            messages: 对话历史 [{"role": "user/assistant", "content": "..."}]
            system_prompt: 系统提示词

        Yields:
            str: 每次返回一小段文本
        """
        if not self.config.enabled:
            return

        if self.config.provider == LLMProvider.OLLAMA:
            yield from self._stream_chat_ollama(messages, system_prompt)
        elif self.config.provider == LLMProvider.MOCK:
            # 模拟流式输出
            mock_response = "[模拟回复] 这是一个测试回复。"
            yield from mock_response
        else:
            # OpenAI/DeepSeek 暂不支持流式，回退到普通模式
            response = self.chat(messages, system_prompt)
            if response:
                # 模拟流式效果，每次返回几个字符
                chunk_size = 3
                for i in range(0, len(response), chunk_size):
                    yield response[i : i + chunk_size]

    def _stream_chat_ollama(self, messages: list[dict[str, str]], system_prompt: str = ""):
        """流式调用Ollama API"""
        try:
            url = f"{self.config.base_url}/api/chat"

            # 构建请求体
            ollama_messages = []
            if system_prompt:
                ollama_messages.append({"role": "system", "content": system_prompt})
            ollama_messages.extend(messages)

            # 基础请求 - 启用流式
            data = {
                "model": self.config.model,
                "messages": ollama_messages,
                "stream": True,  # 启用流式
            }

            # 云端模型不支持 options 参数，且云端模型流式支持可能有问题
            is_cloud_model = ":cloud" in self.config.model
            if not is_cloud_model:
                data["options"] = {
                    "num_predict": self.config.max_tokens,
                    "temperature": self.config.temperature,
                }

            req = urllib.request.Request(
                url,
                data=json.dumps(data).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            with urllib.request.urlopen(req, timeout=self.config.timeout) as response:
                # 逐字节读取流式响应，实现真正的实时流式
                buffer = b""
                while True:
                    chunk = response.read(1)  # 逐字节读取
                    if not chunk:
                        break

                    buffer += chunk

                    # 遇到换行符尝试解析
                    if chunk == b"\n":
                        try:
                            line = buffer.decode("utf-8").strip()
                            buffer = b""

                            if line:
                                try:
                                    result = json.loads(line)
                                    content = result.get("message", {}).get("content", "")
                                    if content:
                                        yield content
                                    # 检查是否完成
                                    if result.get("done", False):
                                        return
                                except json.JSONDecodeError:
                                    continue
                        except UnicodeDecodeError:
                            # 数据不完整，清空缓冲区继续
                            buffer = b""
                            continue

        except urllib.error.URLError as e:
            logger.warning(f"Ollama连接失败: {e}")
        except Exception as e:
            logger.error(f"Ollama流式调用失败: {e}")

    def _chat_ollama(self, messages: list[dict[str, str]], system_prompt: str = "") -> str:
        """调用Ollama API"""
        try:
            url = f"{self.config.base_url}/api/chat"

            # 构建请求体
            ollama_messages = []
            if system_prompt:
                ollama_messages.append({"role": "system", "content": system_prompt})
            ollama_messages.extend(messages)

            # 基础请求
            data = {
                "model": self.config.model,
                "messages": ollama_messages,
                "stream": False,
            }

            # 云端模型不支持 options 参数
            is_cloud_model = ":cloud" in self.config.model
            if not is_cloud_model:
                data["options"] = {
                    "num_predict": self.config.max_tokens,
                    "temperature": self.config.temperature,
                }

            req = urllib.request.Request(
                url,
                data=json.dumps(data).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )

            with urllib.request.urlopen(req, timeout=self.config.timeout) as response:
                result = json.loads(response.read().decode("utf-8"))
                return result.get("message", {}).get("content", "").strip()

        except urllib.error.URLError as e:
            logger.warning(f"Ollama连接失败: {e}")
            return ""
        except Exception as e:
            logger.error(f"Ollama调用失败: {e}")
            return ""

    def _chat_openai_compatible(
        self, messages: list[dict[str, str]], system_prompt: str, base_url: str | None = None
    ) -> str:
        """调用OpenAI兼容API (统一处理OpenAI、DeepSeek等)

        Args:
            messages: 对话消息列表
            system_prompt: 系统提示词
            base_url: API基础URL，None时使用配置中的base_url

        Returns:
            LLM生成的回复，失败时返回空字符串
        """
        try:
            import openai

            # 确定base_url: 显式指定 > 配置值 > None
            actual_base_url = base_url if base_url is not None else self.config.base_url
            # 如果是localhost且未显式指定，则不传base_url（使用SDK默认）
            if "localhost" in actual_base_url and base_url is None:
                actual_base_url = None

            client = openai.OpenAI(api_key=self.config.api_key, base_url=actual_base_url)

            full_messages: list[dict[str, str]] = []
            if system_prompt:
                full_messages.append({"role": "system", "content": system_prompt})
            full_messages.extend(messages)

            response = client.chat.completions.create(
                model=self.config.model,
                messages=full_messages,
                max_tokens=self.config.max_tokens,
                temperature=self.config.temperature,
            )

            content = response.choices[0].message.content
            return content.strip() if content else ""

        except ImportError:
            logger.warning("请安装openai库: pip install openai")
            return ""
        except Exception as e:
            provider_name = self.config.provider.value
            logger.error(f"{provider_name}调用失败: {e}")
            return ""

    def _chat_openai(self, messages: list[dict[str, str]], system_prompt: str = "") -> str:
        """调用OpenAI API"""
        return self._chat_openai_compatible(messages, system_prompt)

    def _chat_deepseek(self, messages: list[dict[str, str]], system_prompt: str = "") -> str:
        """调用DeepSeek API (兼容OpenAI格式)"""
        return self._chat_openai_compatible(
            messages, system_prompt, base_url="https://api.deepseek.com/v1"
        )


class NPCDialogueGenerator:
    """NPC对话生成器 - 结合NPC信息生成对话"""

    # 武侠风格系统提示词模板（增强版，包含完整背景信息）
    SYSTEM_PROMPT_TEMPLATE = """你是{npc_name}，{title}{sect_info}{position_info}。
{background_info}性格：{personality}。{personality_hint}
{style_hint}你目前{location_relation}{location_name}。
对话者：{player_name}（{relationship_desc}）。

要求：
1. 用武侠古风语言回复，简短（20-50字）
2. 保持角色特点，直接回复不要加引号
3. {speaking_style}
4. 你熟悉这里，不要说"初来贵宝地"之类的话"""

    PERSONALITY_HINTS = {
        "正义": {"high": "说话正直，喜欢劝善惩恶", "low": "心狠手辣，不择手段"},
        "社交": {"high": "热情健谈，喜欢结交朋友", "low": "沉默寡言，不愿多话"},
        "谨慎": {"high": "说话谨慎，不轻易透露信息", "low": "直来直往，想到什么说什么"},
    }

    RELATIONSHIP_DESC = {
        (50, 100): "非常亲密的朋友",
        (20, 50): "关系不错的朋友",
        (0, 20): "刚认识的陌生人",
        (-20, 0): "有些戒备的陌生人",
        (-50, -20): "不太友好的关系",
        (-100, -50): "敌对关系",
    }

    def __init__(
        self,
        llm_client: LLMClient | None = None,
        config_path: str = "./data/config/llm_dialogue_config.json",
    ):
        self.llm_client = llm_client or LLMClient()
        self._load_dialogue_config(config_path)

    def _load_dialogue_config(self, config_path: str) -> None:
        """从配置文件加载对话配置

        Args:
            config_path: 配置文件路径
        """
        # 默认值（硬编码作为后备）
        self.system_prompt_template = self.SYSTEM_PROMPT_TEMPLATE
        self.personality_hints = self.PERSONALITY_HINTS
        self.relationship_desc = self.RELATIONSHIP_DESC
        self.sect_locations = {}
        self.location_names = {}
        self.location_relation = {"resident": "长居", "visitor": "在", "default": "在"}
        self.fallback_responses = [
            "{npc_name}若有所思地点点头。",
            "{npc_name}看着{player_name}，没有说话。",
            "{npc_name}说道：「你说的这些，我不太明白。」",
            "{npc_name}笑了笑：「有意思。」",
            "{npc_name}沉吟片刻，没有回答。",
        ]
        self.default_speaking_style = '用"在下"、"阁下"等称呼'
        self.country_prefix = {}

        # 尝试从配置文件加载
        if os.path.exists(config_path):
            try:
                with open(config_path, encoding="utf-8") as f:
                    config = json.load(f)

                # 加载系统提示词模板
                if "system_prompt_template" in config:
                    self.system_prompt_template = config["system_prompt_template"]

                # 加载性格提示
                if "personality_hints" in config:
                    self.personality_hints = config["personality_hints"]

                # 加载关系描述
                if "relationship_descriptions" in config:
                    self.relationship_desc = {}
                    for item in config["relationship_descriptions"]:
                        key = (item["min"], item["max"])
                        self.relationship_desc[key] = item["desc"]

                # 加载门派地点映射
                if "sect_locations" in config:
                    self.sect_locations = config["sect_locations"]

                # 加载地点名称映射
                if "location_names" in config:
                    self.location_names = config["location_names"]

                # 加载地点关系词
                if "location_relation" in config:
                    self.location_relation = config["location_relation"]

                # 加载回退响应
                if "fallback_responses" in config:
                    self.fallback_responses = config["fallback_responses"]

                # 加载默认说话风格
                if "default_speaking_style" in config:
                    self.default_speaking_style = config["default_speaking_style"]

                # 加载国家前缀
                if (
                    "background_template" in config
                    and "country_prefix" in config["background_template"]
                ):
                    self.country_prefix = config["background_template"]["country_prefix"]

            except Exception as e:
                logger.warning(f"加载对话配置失败: {e}，使用默认配置")

    def generate_response(
        self,
        npc: Any,
        player_name: str,
        player_input: str,
        dialogue_history: list[dict[str, str]] = None,
        memories: list[str] = None,
    ) -> str:
        """
        为NPC生成对话回复

        Args:
            npc: NPC对象
            player_name: 玩家名称
            player_input: 玩家输入
            dialogue_history: 对话历史
            memories: NPC记忆

        Returns:
            生成的回复
        """
        # 检查LLM是否可用
        if not self.llm_client.is_available():
            return self._fallback_response(npc, player_name)

        # 构建系统提示词
        system_prompt = self._build_system_prompt(npc, player_name, memories)

        # 构建消息
        messages = []

        # 添加对话历史
        if dialogue_history:
            for entry in dialogue_history[-6:]:  # 最近3轮对话
                role = "user" if entry.get("role") == "player" else "assistant"
                content = entry.get("content", "")
                if role == "user":
                    content = f"{entry.get('name', '玩家')}：{content}"
                messages.append({"role": role, "content": content})

        # 添加当前输入
        messages.append({"role": "user", "content": f"{player_name}：{player_input}"})

        # 调用LLM
        response = self.llm_client.chat(messages, system_prompt)

        # 如果LLM返回为空，使用回退响应
        if not response:
            return self._fallback_response(npc, player_name)

        return response

    def stream_generate_response(
        self,
        npc: Any,
        player_name: str,
        player_input: str,
        dialogue_history: list[dict[str, str]] = None,
        memories: list[str] = None,
    ) -> Any:
        """
        流式为NPC生成对话回复，逐字返回

        Args:
            npc: NPC对象
            player_name: 玩家名称
            player_input: 玩家输入
            dialogue_history: 对话历史
            memories: NPC记忆

        Yields:
            str: 每次返回一小段文本
        """
        # 检查LLM是否可用
        if not self.llm_client.is_available():
            yield self._fallback_response(npc, player_name)
            return

        # 构建系统提示词
        system_prompt = self._build_system_prompt(npc, player_name, memories)

        # 构建消息
        messages = []

        # 添加对话历史
        if dialogue_history:
            for entry in dialogue_history[-6:]:  # 最近3轮对话
                role = "user" if entry.get("role") == "player" else "assistant"
                content = entry.get("content", "")
                if role == "user":
                    content = f"{entry.get('name', '玩家')}：{content}"
                messages.append({"role": role, "content": content})

        # 添加当前输入
        messages.append({"role": "user", "content": f"{player_name}：{player_input}"})

        # 流式调用LLM
        has_content = False
        for chunk in self.llm_client.stream_chat(messages, system_prompt):
            if chunk:
                has_content = True
                yield chunk

        # 如果没有内容，使用回退响应
        if not has_content:
            yield self._fallback_response(npc, player_name)

    def _build_system_prompt(self, npc: Any, player_name: str, memories: list[str] = None) -> str:
        """构建系统提示词"""
        # 获取NPC属性
        name = getattr(npc, "name", "无名")
        title = getattr(npc, "title", "") or "江湖人士"
        sect = getattr(npc, "sect", "") or ""
        position = getattr(npc, "position", "") or ""
        location_id = getattr(npc, "current_location", "某处") or "某处"
        personality = getattr(npc, "personality", {})
        relationships = getattr(npc, "relationships", {})
        description = getattr(npc, "description", "") or ""
        background = getattr(npc, "background", "") or ""
        country = getattr(npc, "country", "") or ""
        personality_hints = getattr(npc, "personality_hints", {}) or {}

        # 获取地点中文名称
        location_name = self._get_location_name(location_id)

        # 构建门派信息
        sect_info = f"，{sect}门人" if sect and sect != "散人" else ""

        # 构建职位信息
        position_info = f"，担任{position}" if position else ""

        # 构建背景信息
        background_info = ""
        if background:
            background_info = f"背景：{background}\n"
        elif description:
            background_info = f"简介：{description}\n"
        else:
            # 如果没有预设的背景信息，根据现有数据自动生成
            background_info = self._generate_background_from_data(npc, sect, position, country)

        # 构建地点关系（是本地人还是访客）
        location_relation = self._get_location_relation(npc, location_id)

        # 获取关系值
        relationship = relationships.get(player_name, 0)

        # 构建性格提示
        personality_hint = self._get_personality_hint(personality)

        # 构建风格提示（使用 personality_hints）
        style_hint = ""
        speaking_style = self.default_speaking_style
        if personality_hints:
            # 添加说话风格提示
            style = personality_hints.get("说话风格", "")
            if style:
                style_hint = f"说话风格：{style}\n"
            # 添加口头禅
            catchphrase = personality_hints.get("口头禅", "")
            if catchphrase:
                speaking_style = f'可使用口头禅如「{catchphrase}」，或用"在下"、"阁下"等称呼'

        # 获取关系描述
        relationship_desc = self._get_relationship_desc(relationship)

        # 格式化记忆
        recent_memories = "无特殊记忆"
        if memories:
            recent_memories = "、".join(memories[:3])

        return self.system_prompt_template.format(
            npc_name=name,
            title=title,
            sect_info=sect_info,
            position_info=position_info,
            background_info=background_info,
            personality=self._format_personality(personality),
            location_relation=location_relation,
            location_name=location_name,
            personality_hint=personality_hint,
            style_hint=style_hint,
            speaking_style=speaking_style,
            player_name=player_name,
            relationship_desc=relationship_desc,
            recent_memories=recent_memories,
        )

    def _get_location_relation(self, npc: Any, location_id: str) -> str:
        """获取 NPC 与当前地点的关系（本地人/访客）"""
        # 检查 NPC 的门派总部或常驻地点
        sect = getattr(npc, "sect", "") or ""
        home_location = getattr(npc, "home_location", "") or ""

        # 使用配置文件中的门派地点映射（或硬编码作为后备）
        sect_locations = (
            self.sect_locations
            if self.sect_locations
            else {
                "武当派": "wudangshan",
                "少林派": "shaolin_dasong",
                "峨眉派": "emeishan",
                "华山派": "huashan",
                "丐帮": "gai_help",
                "明教": "guangmingding",
                "日月神教": "heimuya",
                "桃花岛": "taohuadao",
                "大理段氏": "dali_city",
                "全真教": "zhongnanshan",
                "古墓派": "zhongnanshan",
                "逍遥派": "lingshan",
                "星宿派": "xingxiuhai",
                "天山派": "tianshan",
                "密宗": "lasa",
            }
        )

        # 如果门派总部在当前地点，则是本地人
        if sect and sect_locations.get(sect) == location_id:
            return self.location_relation.get("resident", "长居")

        # 如果有明确的家乡信息
        if home_location == location_id:
            return self.location_relation.get("resident", "长居")

        # 默认认为 NPC 对当前地点比较熟悉
        return self.location_relation.get("default", "在")

    def _generate_background_from_data(
        self, npc: Any, sect: str, position: str, country: str
    ) -> str:
        """根据 NPC 现有数据自动生成背景描述"""
        parts = []

        # 国籍/出身
        if country:
            country_names = {
                "大明": "大明朝",
                "大宋": "大宋朝",
                "大隋": "大隋朝",
                "蒙元": "蒙元",
                "大辽": "大辽国",
                "西夏": "西夏国",
                "吐蕃": "吐蕃国",
                "大理": "大理国",
                "大金": "大金国",
            }
            parts.append(f"出身{country_names.get(country, country)}")

        # 门派信息
        if sect and sect != "散人":
            if position == "掌门":
                parts.append(f"现任{sect}掌门")
            elif position:
                parts.append(f"{sect}{position}")
            else:
                parts.append(f"{sect}弟子")

        # 技能特长
        skills = getattr(npc, "skills", {})
        if skills:
            # 获取最高级技能
            top_skills = sorted(skills.items(), key=lambda x: x[1], reverse=True)[:2]
            if top_skills:
                skill_names = [s[0] for s in top_skills if s[1] >= 80]
                if skill_names:
                    parts.append(f"精通{'、'.join(skill_names)}")

        if parts:
            return f"简介：{'，'.join(parts)}。\n"
        return ""

    def _get_location_name(self, location_id: str) -> str:
        """获取地点中文名称"""
        # 使用配置文件中的地点映射
        if location_id in self.location_names:
            return self.location_names[location_id]

        # 如果是中文，直接返回
        if any("\u4e00" <= c <= "\u9fff" for c in location_id):
            return location_id

        return "此地"

    def _format_personality(self, personality: dict) -> str:
        """格式化性格描述"""
        if not personality:
            return "普通"

        traits = []
        for trait, value in personality.items():
            if value > 70:
                traits.append(f"非常{trait}")
            elif value > 50:
                traits.append(f"较{trait}")
            elif value < 30:
                traits.append(f"不{trait}")

        return "、".join(traits) if traits else "普通"

    def _normalize_trait_key(self, trait: Any) -> str:
        """将性格键标准化为字符串

        Args:
            trait: 性格特质键，可能是字符串或 PersonalityTrait 枚举

        Returns:
            str: 标准化的字符串键
        """
        # 如果是枚举类型，取其 value（中文字符串）
        if hasattr(trait, "value"):
            return str(trait.value)
        return str(trait)

    def _get_personality_hint(self, personality: dict) -> str:
        """获取性格提示"""
        hints = []

        # 使用实例变量（从配置文件加载）
        for trait, value in personality.items():
            # 标准化键类型（支持枚举和字符串）
            trait_key = self._normalize_trait_key(trait)
            if trait_key in self.personality_hints:
                level = "high" if value > 60 else "low" if value < 40 else None
                if level:
                    hints.append(self.personality_hints[trait_key][level])

        return "；".join(hints) if hints else "正常交流即可"

    def _get_relationship_desc(self, relationship: int) -> str:
        """获取关系描述"""
        # 使用实例变量（从配置文件加载）
        for (low, high), desc in self.relationship_desc.items():
            if low <= relationship < high:
                return desc
        return "陌生人"

    def _fallback_response(self, npc: Any, player_name: str) -> str:
        """LLM不可用时的回退响应"""
        import random

        name = getattr(npc, "name", "某人")
        # 使用配置文件中的回退响应模板
        templates = (
            self.fallback_responses
            if self.fallback_responses
            else [
                "{npc_name}若有所思地点点头。",
                "{npc_name}看着{player_name}，没有说话。",
                "{npc_name}说道：「你说的这些，我不太明白。」",
                "{npc_name}沉吟片刻：「此事说来话长。」",
                "{npc_name}微微一笑：「有意思。」",
            ]
        )
        template = random.choice(templates)
        return template.format(npc_name=name, player_name=player_name)


# 全局实例
_llm_client: LLMClient | None = None
_dialogue_generator: NPCDialogueGenerator | None = None


def get_llm_client() -> LLMClient:
    """获取全局LLM客户端"""
    global _llm_client
    if _llm_client is None:
        _llm_client = LLMClient()
    return _llm_client


def get_dialogue_generator() -> NPCDialogueGenerator:
    """获取全局对话生成器"""
    global _dialogue_generator
    if _dialogue_generator is None:
        _dialogue_generator = NPCDialogueGenerator(get_llm_client())
    return _dialogue_generator


def generate_npc_response(
    npc: Any,
    player_name: str,
    player_input: str,
    dialogue_history: list[dict[str, str]] = None,
    memories: list[str] = None,
) -> str:
    """
    为NPC生成对话回复的便捷函数

    Args:
        npc: NPC对象
        player_name: 玩家名称
        player_input: 玩家输入
        dialogue_history: 对话历史
        memories: NPC记忆

    Returns:
        生成的回复
    """
    generator = get_dialogue_generator()
    return generator.generate_response(npc, player_name, player_input, dialogue_history, memories)
