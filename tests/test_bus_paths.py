from __future__ import annotations

import asyncio
import json
import pytest
from unittest.mock import AsyncMock, Mock, patch
from types import SimpleNamespace

import bus


@pytest.fixture
def mock_redis():
    """Mock redis.asyncio module and Redis client"""
    mock_redis_module = Mock()
    mock_client = AsyncMock()
    mock_redis_module.from_url.return_value = mock_client
    return mock_redis_module, mock_client


class TestRedisStreamsBus:
    """Test RedisStreamsBus methods - lines 43-49, 52-53, 62-78"""
    
    @pytest.mark.asyncio
    async def test_ensure_topic_creates_group_successfully(self, mock_redis):
        """Covers lines 43-49: successful group creation"""
        mock_redis_module, mock_client = mock_redis
        
        with patch('redis.asyncio', mock_redis_module):
            bus_instance = bus.RedisStreamsBus("redis://localhost")
            
            # Mock successful group creation
            mock_client.xgroup_create = AsyncMock()
            
            await bus_instance.ensure_topic("test_topic")
            
            mock_client.xgroup_create.assert_called_once_with(
                name="test_topic", groupname="orchestrator", id="0-0", mkstream=True
            )
    
    @pytest.mark.asyncio
    async def test_ensure_topic_handles_busygroup_exception(self, mock_redis):
        """Covers lines 47-49: BUSYGROUP exception handling"""
        mock_redis_module, mock_client = mock_redis
        
        with patch('redis.asyncio', mock_redis_module):
            bus_instance = bus.RedisStreamsBus("redis://localhost")
            
            # Mock BUSYGROUP exception (group already exists)
            mock_client.xgroup_create = AsyncMock(side_effect=Exception("BUSYGROUP Consumer Group name already exists"))
            
            # Should not raise exception for BUSYGROUP
            await bus_instance.ensure_topic("existing_topic")
            
            mock_client.xgroup_create.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_publish_serializes_and_adds_to_stream(self, mock_redis):
        """Covers lines 52-53: JSON serialization and Redis XADD"""
        mock_redis_module, mock_client = mock_redis
        
        with patch('redis.asyncio', mock_redis_module):
            bus_instance = bus.RedisStreamsBus("redis://localhost")
            
            # Mock XADD to return message ID
            mock_client.xadd = AsyncMock(return_value="1234567890-0")
            
            event = bus.Event(topic="test_topic", payload={"key": "value"})
            result = await bus_instance.publish(event)
            
            # Check JSON serialization and XADD call
            expected_data = {"payload": json.dumps({"key": "value"})}
            mock_client.xadd.assert_called_once_with("test_topic", expected_data)
            assert result == "1234567890-0"
    
    @pytest.mark.asyncio
    async def test_subscribe_processes_messages_and_acks(self, mock_redis):
        """Covers lines 62-78: subscription loop with message processing"""
        mock_redis_module, mock_client = mock_redis
        
        with patch('redis.asyncio', mock_redis_module):
            bus_instance = bus.RedisStreamsBus("redis://localhost")
            
            # Mock ensure_topic (already tested)  
            bus_instance.ensure_topic = AsyncMock()
            
            # Mock message data
            test_payload = {"test": "data"}
            mock_messages = [
                ("test_topic", [("1234-0", {"payload": json.dumps(test_payload)})])
            ]
            
            # Mock xreadgroup to return messages once, then raise exception to break loop
            call_count = 0
            async def mock_xreadgroup(*args, **kwargs):
                nonlocal call_count
                call_count += 1
                if call_count == 1:
                    return mock_messages
                # Second call raises exception to break the infinite loop
                raise asyncio.CancelledError("Test termination")
                
            mock_client.xreadgroup = mock_xreadgroup
            mock_client.xack = AsyncMock()
            
            # Mock handler
            handler = AsyncMock()
            
            # Run subscribe and expect it to be cancelled after processing one message
            with pytest.raises(asyncio.CancelledError):
                await bus_instance.subscribe("test_topic", "group", "consumer", handler)
            
            # Verify message processing
            bus_instance.ensure_topic.assert_called_once_with("test_topic")
            handler.assert_called_once()
            
            # Verify handler was called with correct event
            called_event = handler.call_args[0][0]
            assert called_event.topic == "test_topic"
            assert called_event.payload == test_payload
            
            # Verify message acknowledgment
            mock_client.xack.assert_called_once_with("test_topic", "group", "1234-0")
    
    @pytest.mark.asyncio
    async def test_subscribe_handles_handler_exception(self, mock_redis):
        """Covers lines 77-78: exception handling in message processing"""
        mock_redis_module, mock_client = mock_redis
        
        with patch('redis.asyncio', mock_redis_module):
            bus_instance = bus.RedisStreamsBus("redis://localhost")
            bus_instance.ensure_topic = AsyncMock()
            
            # Mock message that will cause handler to fail
            test_payload = {"test": "data"}
            mock_messages = [
                ("test_topic", [("1234-0", {"payload": json.dumps(test_payload)})])
            ]
            
            call_count = 0
            async def mock_xreadgroup(*args, **kwargs):
                nonlocal call_count
                call_count += 1
                if call_count == 1:
                    return mock_messages
                # Break loop after one iteration
                raise asyncio.CancelledError("Test termination")
                
            mock_client.xreadgroup = mock_xreadgroup
            mock_client.xack = AsyncMock()
            
            # Mock handler that raises exception
            handler = AsyncMock(side_effect=Exception("Handler error"))
            
            # Run subscribe - should still ack message despite handler error
            with pytest.raises(asyncio.CancelledError):
                await bus_instance.subscribe("test_topic", "group", "consumer", handler)
            
            # Verify message was still acknowledged despite handler error (line 78)
            mock_client.xack.assert_called_once_with("test_topic", "group", "1234-0")
    
    @pytest.mark.asyncio
    async def test_ensure_topic_reraises_non_busygroup_exception(self, mock_redis):
        """Covers line 49: Re-raise exception when it's not BUSYGROUP"""
        mock_redis_module, mock_client = mock_redis
        
        with patch('redis.asyncio', mock_redis_module):
            bus_instance = bus.RedisStreamsBus("redis://localhost")
            
            # Mock an exception that's NOT BUSYGROUP
            mock_client.xgroup_create = AsyncMock(side_effect=Exception("PERMISSION denied"))
            
            # Should re-raise the non-BUSYGROUP exception
            with pytest.raises(Exception, match="PERMISSION denied"):
                await bus_instance.ensure_topic("test_topic")


class TestGetBusErrorPaths:
    """Test get_bus() error and validation paths - lines 110, 121, 133-141"""
    
    def test_redis_bus_missing_url_raises_error(self, monkeypatch):
        """Covers line 110: RuntimeError when EVENT_BUS=redis but REDIS_URL not set"""
        # Mock settings
        mock_settings = SimpleNamespace(EVENT_BUS="redis", REDIS_URL="")
        monkeypatch.setattr(bus, "settings", mock_settings)
        
        with pytest.raises(RuntimeError, match="EVENT_BUS=redis but REDIS_URL not set"):
            bus.get_bus()
    
    def test_redis_bus_ping_with_running_loop(self, monkeypatch, mock_redis):
        """Covers line 121: Task creation when inside running asyncio loop"""
        mock_redis_module, mock_client = mock_redis
        mock_settings = SimpleNamespace(EVENT_BUS="redis", REDIS_URL="redis://localhost")
        
        monkeypatch.setattr(bus, "settings", mock_settings)
        
        # Mock running loop
        mock_loop = Mock()
        mock_loop.create_task = Mock()
        
        with patch('redis.asyncio', mock_redis_module):
            with patch('asyncio.get_running_loop', return_value=mock_loop):
                result = bus.get_bus()
                
                # Should create task instead of running synchronously
                mock_loop.create_task.assert_called_once()
                assert isinstance(result, bus.RedisStreamsBus)
    
    def test_mock_bus_debug_validation_success(self, monkeypatch):
        """Covers lines 135-139: MockBus allowed when STREAMLIT_DEBUG=True"""
        mock_settings = SimpleNamespace(EVENT_BUS="mock", STREAMLIT_DEBUG=True)
        monkeypatch.setattr(bus, "settings", mock_settings)
        
        result = bus.get_bus()
        assert isinstance(result, bus.MockBus)
    
    def test_mock_bus_debug_validation_error(self, monkeypatch):
        """Covers lines 137-138: MockBus rejected when STREAMLIT_DEBUG=False"""
        mock_settings = SimpleNamespace(EVENT_BUS="mock", STREAMLIT_DEBUG=False)
        monkeypatch.setattr(bus, "settings", mock_settings)
        
        with pytest.raises(RuntimeError, match="MockBus selected but STREAMLIT_DEBUG is False"):
            bus.get_bus()
    
    def test_unknown_event_bus_raises_error(self, monkeypatch):
        """Covers line 141: Unknown EVENT_BUS value"""
        mock_settings = SimpleNamespace(EVENT_BUS="unknown", STREAMLIT_DEBUG=True)
        monkeypatch.setattr(bus, "settings", mock_settings)
        
        with pytest.raises(RuntimeError, match="Unknown EVENT_BUS: unknown"):
            bus.get_bus()
    
    def test_redis_connection_fallback_to_mock(self, monkeypatch, mock_redis):
        """Covers lines 133: Successful RedisStreamsBus return after ping"""
        mock_redis_module, mock_client = mock_redis
        mock_settings = SimpleNamespace(EVENT_BUS="redis", REDIS_URL="redis://localhost")
        
        monkeypatch.setattr(bus, "settings", mock_settings)
        
        # Mock successful ping
        mock_client.ping = AsyncMock()
        
        with patch('redis.asyncio', mock_redis_module):
            with patch('asyncio.get_running_loop', side_effect=RuntimeError):
                with patch('asyncio.run') as mock_run:
                    # Mock asyncio.run to not actually run the coroutine
                    mock_run.return_value = None
                    
                    result = bus.get_bus()
                    
                    # Should run ping synchronously and return RedisStreamsBus
                    mock_run.assert_called_once()
                    assert isinstance(result, bus.RedisStreamsBus)


class TestMockBusMethods:
    """Test MockBus methods - lines 86, 89-91, 100-104"""
    
    @pytest.mark.asyncio
    async def test_mock_bus_ensure_topic_creates_queue(self):
        """Covers line 86: MockBus ensure_topic creates queue"""
        mock_bus = bus.MockBus()
        
        await mock_bus.ensure_topic("test_topic")
        
        assert "test_topic" in mock_bus.queues
        assert isinstance(mock_bus.queues["test_topic"], asyncio.Queue)
    
    @pytest.mark.asyncio
    async def test_mock_bus_publish_puts_event_in_queue(self):
        """Covers lines 89-91: MockBus publish method"""
        mock_bus = bus.MockBus()
        
        event = bus.Event(topic="test_topic", payload={"key": "value"})
        result = await mock_bus.publish(event)
        
        # Should ensure topic exists and put event in queue
        assert "test_topic" in mock_bus.queues
        assert not mock_bus.queues["test_topic"].empty()
        
        # Should return timestamp string
        assert isinstance(result, str)
        assert float(result) > 0  # Valid timestamp
    
    @pytest.mark.asyncio
    async def test_mock_bus_subscribe_processes_events(self):
        """Covers lines 100-104: MockBus subscribe method"""
        mock_bus = bus.MockBus()
        
        # Pre-populate a queue with an event
        test_event = bus.Event(topic="test_topic", payload={"test": "data"})
        await mock_bus.publish(test_event)
        
        # Mock handler
        handler = AsyncMock()
        processed_events = []
        
        async def tracking_handler(event):
            processed_events.append(event)
            await handler(event)
            # Raise exception to break the infinite loop after one event
            raise asyncio.CancelledError("Test termination")
        
        # Run subscribe - should process the event then exit
        with pytest.raises(asyncio.CancelledError):
            await mock_bus.subscribe("test_topic", "group", "consumer", tracking_handler)
        
        # Verify event was processed
        assert len(processed_events) == 1
        processed_event = processed_events[0]
        assert processed_event.topic == "test_topic"
        assert processed_event.payload == {"test": "data"}
        handler.assert_called_once_with(processed_event)