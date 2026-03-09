# -*- coding: utf-8 -*-
"""
测试事件总线
"""
import pytest
import asyncio
from core.event_bus import (
    EventBus, GameEvent, EventPriority,
    get_event_bus, subscribe, publish
)


class TestEventBus:
    """测试 EventBus 核心功能"""
    
    @pytest.fixture
    def bus(self):
        """创建新的事件总线实例"""
        return EventBus(max_history=100)
    
    def test_event_creation(self):
        """测试事件创建"""
        event = GameEvent(
            event_type="test.event",
            data={"key": "value"},
            source="test"
        )
        
        assert event.event_type == "test.event"
        assert event.data["key"] == "value"
        assert event.source == "test"
        assert event.timestamp > 0
    
    def test_subscribe_and_publish(self, bus):
        """测试订阅和发布"""
        received = []
        
        @bus.subscribe("test.event")
        def handler(event):
            received.append(event.data)
        
        # 发布事件
        event = GameEvent("test.event", {"message": "hello"})
        bus.publish(event)
        
        assert len(received) == 1
        assert received[0]["message"] == "hello"
    
    def test_priority_order(self, bus):
        """测试优先级顺序"""
        order = []
        
        @bus.subscribe("priority.test", EventPriority.LOW)
        def low_handler(event):
            order.append("low")
        
        @bus.subscribe("priority.test", EventPriority.HIGH)
        def high_handler(event):
            order.append("high")
        
        @bus.subscribe("priority.test", EventPriority.NORMAL)
        def normal_handler(event):
            order.append("normal")
        
        # 发布事件
        bus.publish(GameEvent("priority.test"))
        
        # 应该按优先级顺序执行
        assert order == ["high", "normal", "low"]
    
    def test_multiple_handlers(self, bus):
        """测试多个处理器"""
        results = []
        
        @bus.subscribe("multi.test")
        def handler1(event):
            results.append(1)
        
        @bus.subscribe("multi.test")
        def handler2(event):
            results.append(2)
        
        bus.publish(GameEvent("multi.test"))
        
        assert len(results) == 2
        assert 1 in results
        assert 2 in results
    
    def test_subscribe_once(self, bus):
        """测试一次性订阅"""
        count = [0]
        
        def handler(event):
            count[0] += 1
        
        bus.subscribe_once("once.test", handler)
        
        # 发布两次
        bus.publish(GameEvent("once.test"))
        bus.publish(GameEvent("once.test"))
        
        # 应该只处理一次
        assert count[0] == 1
    
    def test_unsubscribe(self, bus):
        """测试取消订阅"""
        received = []
        
        @bus.subscribe("unsub.test")
        def handler(event):
            received.append(event.data)
        
        # 发布一次
        bus.publish(GameEvent("unsub.test", {"count": 1}))
        assert len(received) == 1
        
        # 取消订阅
        result = bus.unsubscribe("unsub.test", handler)
        assert result is True
        
        # 再发布一次
        bus.publish(GameEvent("unsub.test", {"count": 2}))
        # 应该不再接收
        assert len(received) == 1
    
    def test_history(self, bus):
        """测试事件历史"""
        # 发布一些事件
        for i in range(5):
            bus.publish(GameEvent(f"event.{i}"))
        
        # 获取历史
        history = bus.get_history(limit=3)
        assert len(history) == 3
        
        # 获取特定类型
        bus.publish(GameEvent("specific.type", {"data": "test"}))
        specific = bus.get_history(event_type="specific.type")
        assert len(specific) == 1
        assert specific[0].data["data"] == "test"
    
    def test_history_limit(self, bus):
        """测试历史限制"""
        bus_small = EventBus(max_history=3)
        
        # 发布超过限制的事件
        for i in range(5):
            bus_small.publish(GameEvent(f"event.{i}"))
        
        # 应该只保留最近的
        history = bus_small.get_history(limit=10)
        assert len(history) == 3
    
    def test_clear_history(self, bus):
        """测试清空历史"""
        bus.publish(GameEvent("test"))
        assert len(bus.get_history()) == 1
        
        bus.clear_history()
        assert len(bus.get_history()) == 0
    
    def test_stats(self, bus):
        """测试统计信息"""
        @bus.subscribe("stat.test1")
        def handler1(event): pass
        
        @bus.subscribe("stat.test2")
        def handler2(event): pass
        
        stats = bus.get_stats()
        
        assert stats["subscriber_count"] == 2
        assert "stat.test1" in stats["event_types"]
        assert "stat.test2" in stats["event_types"]
        assert stats["history_size"] == 0
        assert stats["max_history"] == 100
    
    def test_handler_error(self, bus):
        """测试处理器错误处理"""
        received = []
        
        @bus.subscribe("error.test")
        def error_handler(event):
            raise ValueError("测试错误")
        
        @bus.subscribe("error.test")
        def good_handler(event):
            received.append("ok")
        
        # 发布事件（不应崩溃）
        bus.publish(GameEvent("error.test"))
        
        # 好的处理器应该仍然执行
        assert len(received) == 1


class TestAsyncEventBus:
    """测试异步事件总线"""
    
    def test_async_publish(self):
        """测试异步发布"""
        import asyncio
        bus = EventBus()
        received = []
        
        @bus.subscribe("async.test")
        async def async_handler(event):
            await asyncio.sleep(0.01)  # 模拟异步操作
            received.append(event.data)
        
        @bus.subscribe("async.test")
        def sync_handler(event):
            received.append("sync")
        
        # 异步发布
        asyncio.run(bus.publish_async(GameEvent("async.test", {"type": "async"})))
        
        assert len(received) == 2
        assert "sync" in received
        assert {"type": "async"} in received


class TestGlobalEventBus:
    """测试全局事件总线"""
    
    def test_global_singleton(self):
        """测试全局单例"""
        bus1 = get_event_bus()
        bus2 = get_event_bus()
        
        assert bus1 is bus2
    
    def test_global_subscribe(self):
        """测试全局订阅"""
        received = []
        
        @subscribe("global.test")
        def handler(event):
            received.append(event.data)
        
        publish(GameEvent("global.test", {"message": "hello"}))
        
        assert len(received) == 1
        assert received[0]["message"] == "hello"


class TestEventTypes:
    """测试预定义事件类型"""
    
    def test_event_types_exist(self):
        """测试事件类型常量存在"""
        from core import events
        
        assert events.PLAYER_LEVEL_UP == "player.level_up"
        assert events.COMBAT_VICTORY == "combat.victory"
        assert events.QUEST_COMPLETED == "quest.completed"
    
    def test_event_categories(self):
        """测试事件分类"""
        from core import events
        
        assert "player" in events.EVENT_CATEGORIES
        assert "combat" in events.EVENT_CATEGORIES
        assert "quest" in events.EVENT_CATEGORIES
    
    def test_get_category(self):
        """测试获取事件分类"""
        from core import events
        
        assert events.get_category("player.level_up") == "player"
        assert events.get_category("combat.victory") == "combat"
        assert events.get_category("unknown.event") == "unknown"
