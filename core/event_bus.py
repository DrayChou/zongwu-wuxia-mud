# -*- coding: utf-8 -*-
"""
事件总线模块
实现发布-订阅模式，解耦系统间通信
"""
from typing import Callable, Any
from collections import defaultdict
from dataclasses import dataclass, field
from enum import Enum, auto
from datetime import datetime
import asyncio
import inspect
import threading


class EventPriority(Enum):
    """事件处理优先级"""
    HIGH = auto()      # 高优先级，先处理
    NORMAL = auto()    # 普通优先级
    LOW = auto()       # 低优先级，后处理


@dataclass
class GameEvent:
    """
    游戏事件
    
    所有事件的基类
    """
    event_type: str
    data: dict[str, Any] = field(default_factory=dict)
    source: str = ""           # 事件源（哪个系统/模块）
    timestamp: float = field(default_factory=lambda: datetime.now().timestamp())
    
    def __post_init__(self):
        """确保timestamp被设置"""
        if self.timestamp == 0:
            self.timestamp = datetime.now().timestamp()


class EventBus:
    """
    事件总线
    
    负责：
    1. 事件订阅（register）
    2. 事件发布（publish）
    3. 异步事件处理
    4. 事件历史记录
    
    使用示例:
        # 订阅事件
        @bus.subscribe("player.level_up")
        def on_level_up(event: GameEvent):
            print(f"玩家升级: {event.data}")
        
        # 发布事件
        bus.publish(GameEvent(
            event_type="player.level_up",
            data={"player": "张三", "level": 10}
        ))
    """
    
    def __init__(self, max_history: int = 1000):
        """
        初始化事件总线
        
        Args:
            max_history: 保留的最大历史事件数
        """
        # 处理器存储: 事件类型 -> [(优先级, 处理器), ...]
        self._handlers: dict[
            str, 
            list[tuple[EventPriority, Callable[[GameEvent], Any]]]
        ] = defaultdict(list)
        
        # 事件历史
        self._history: list[GameEvent] = []
        self._max_history = max_history
        
        # 线程锁（用于线程安全）
        self._lock = threading.RLock()
    
    def subscribe(
        self, 
        event_type: str,
        priority: EventPriority = EventPriority.NORMAL
    ) -> Callable:
        """
        订阅事件装饰器
        
        Args:
            event_type: 要订阅的事件类型
            priority: 处理优先级
            
        Returns:
            装饰器函数
            
        示例:
            @bus.subscribe("combat.victory", EventPriority.HIGH)
            def handle_victory(event):
                pass
        """
        def decorator(handler: Callable[[GameEvent], Any]):
            with self._lock:
                self._handlers[event_type].append((priority, handler))
                # 按优先级排序
                self._handlers[event_type].sort(key=lambda x: x[0].value)
            return handler
        return decorator
    
    def subscribe_once(
        self, 
        event_type: str,
        handler: Callable[[GameEvent], Any]
    ):
        """
        订阅一次性事件（只处理一次）
        
        Args:
            event_type: 事件类型
            handler: 处理器
        """
        wrapper_called = [False]
        
        def wrapper(event: GameEvent):
            if not wrapper_called[0]:
                wrapper_called[0] = True
                self.unsubscribe(event_type, wrapper)
                handler(event)
        
        self.subscribe(event_type)(wrapper)
    
    def unsubscribe(
        self,
        event_type: str,
        handler: Callable[[GameEvent], Any]
    ) -> bool:
        """
        取消订阅
        
        Args:
            event_type: 事件类型
            handler: 要取消的处理器
            
        Returns:
            是否成功取消
        """
        with self._lock:
            if event_type in self._handlers:
                handlers = self._handlers[event_type]
                for i, (prio, h) in enumerate(handlers):
                    if h == handler:
                        handlers.pop(i)
                        return True
        return False
    
    def publish(self, event: GameEvent) -> None:
        """
        发布事件（同步）
        
        Args:
            event: 要发布的事件
        """
        # 记录历史
        with self._lock:
            self._history.append(event)
            if len(self._history) > self._max_history:
                self._history.pop(0)
        
        # 调用处理器
        handlers = self._handlers.get(event.event_type, [])
        for priority, handler in handlers:
            try:
                handler(event)
            except Exception as e:
                print(f"事件处理失败 [{event.event_type}]: {e}")
    
    async def publish_async(self, event: GameEvent) -> None:
        """
        发布事件（异步）
        
        Args:
            event: 要发布的事件
        """
        # 记录历史
        with self._lock:
            self._history.append(event)
            if len(self._history) > self._max_history:
                self._history.pop(0)
        
        # 异步调用处理器
        handlers = self._handlers.get(event.event_type, [])
        tasks = []
        
        for priority, handler in handlers:
            try:
                if inspect.iscoroutinefunction(handler):
                    tasks.append(handler(event))
                else:
                    # 同步处理器在线程池中运行
                    loop = asyncio.get_event_loop()
                    tasks.append(loop.run_in_executor(None, handler, event))
            except Exception as e:
                print(f"异步事件处理失败 [{event.event_type}]: {e}")
        
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
    
    def get_history(
        self,
        event_type: str = None,
        limit: int = 100,
        since: float = None
    ) -> list[GameEvent]:
        """
        获取事件历史
        
        Args:
            event_type: 如果指定，只返回该类型的事件
            limit: 最大返回数量
            since: 如果指定，只返回该时间戳之后的事件
            
        Returns:
            事件列表
        """
        with self._lock:
            events = self._history[:]
        
        if event_type:
            events = [e for e in events if e.event_type == event_type]
        
        if since:
            events = [e for e in events if e.timestamp >= since]
        
        # 返回最近的事件
        return events[-limit:]
    
    def clear_history(self) -> None:
        """清空事件历史"""
        with self._lock:
            self._history.clear()
    
    def list_subscribers(self, event_type: str = None) -> list[str]:
        """
        列出订阅者
        
        Args:
            event_type: 如果指定，只返回该事件的订阅者
            
        Returns:
            事件类型列表
        """
        with self._lock:
            if event_type:
                return [event_type] if event_type in self._handlers else []
            return list(self._handlers.keys())
    
    def get_stats(self) -> dict:
        """获取统计信息"""
        with self._lock:
            return {
                "subscriber_count": len(self._handlers),
                "event_types": list(self._handlers.keys()),
                "history_size": len(self._history),
                "max_history": self._max_history,
            }


# 全局事件总线实例
global_event_bus = EventBus()


def get_event_bus() -> EventBus:
    """获取全局事件总线"""
    return global_event_bus


# 便捷函数
def subscribe(event_type: str, priority: EventPriority = EventPriority.NORMAL):
    """订阅事件的便捷函数"""
    return global_event_bus.subscribe(event_type, priority)


def publish(event: GameEvent) -> None:
    """发布事件的便捷函数"""
    global_event_bus.publish(event)


async def publish_async(event: GameEvent) -> None:
    """异步发布事件的便捷函数"""
    await global_event_bus.publish_async(event)
