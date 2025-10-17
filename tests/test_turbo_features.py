"""
Test suite for Hyper-Agent-Turbo features
"""

import asyncio
import pytest
import sys
import os
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from python.helpers.turbo_async import TurboAsyncExecutor, turbo_parallel, turbo_timeout
from python.helpers.turbo_cache import TurboCache, ResponseCache, ToolResultCache, cached_tool
from python.helpers.turbo_memory import TurboMemoryManager, ContextWindowManager
from python.helpers.microagents import MicroAgent, MicroAgentManager


class TestTurboAsync:
    """Test TurboAsyncExecutor"""
    
    @pytest.mark.asyncio
    async def test_parallel_execution(self):
        """Test parallel execution of coroutines"""
        executor = TurboAsyncExecutor(max_workers=3)
        
        async def task(n):
            await asyncio.sleep(0.1)
            return n * 2
        
        tasks = [task(i) for i in range(5)]
        results = await executor.execute_parallel(tasks)
        
        assert len(results) == 5
        assert results == [0, 2, 4, 6, 8]
    
    @pytest.mark.asyncio
    async def test_timeout_execution(self):
        """Test execution with timeout"""
        executor = TurboAsyncExecutor()
        
        async def slow_task():
            await asyncio.sleep(2)
            return "completed"
        
        result = await executor.execute_with_timeout(slow_task(), timeout=0.5, default="timeout")
        assert result == "timeout"
    
    @pytest.mark.asyncio
    async def test_batched_execution(self):
        """Test batched execution"""
        executor = TurboAsyncExecutor()
        
        async def task(n):
            return n * 2
        
        tasks = [task(i) for i in range(10)]
        results = await executor.execute_batched(tasks, batch_size=3, show_progress=False)
        
        assert len(results) == 10
        assert results == [i * 2 for i in range(10)]
    
    def test_get_stats(self):
        """Test statistics collection"""
        executor = TurboAsyncExecutor()
        stats = executor.get_stats()
        
        assert 'total_executions' in stats
        assert 'total_time' in stats
        assert 'average_time' in stats


class TestTurboCache:
    """Test TurboCache"""
    
    def test_cache_set_get(self):
        """Test basic cache operations"""
        cache = TurboCache(max_size=10, ttl=3600)
        
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        assert cache.get("nonexistent") is None
    
    def test_cache_expiration(self):
        """Test cache expiration"""
        cache = TurboCache(max_size=10, ttl=1)
        
        cache.set("key1", "value1")
        assert cache.get("key1") == "value1"
        
        # Wait for expiration
        import time
        time.sleep(1.5)
        assert cache.get("key1") is None
    
    def test_cache_eviction(self):
        """Test LRU eviction"""
        cache = TurboCache(max_size=3, ttl=3600)
        
        cache.set("key1", "value1")
        cache.set("key2", "value2")
        cache.set("key3", "value3")
        cache.set("key4", "value4")  # Should evict key1
        
        assert cache.get("key1") is None
        assert cache.get("key4") == "value4"
    
    def test_cache_stats(self):
        """Test cache statistics"""
        cache = TurboCache(max_size=10, ttl=3600)
        
        cache.set("key1", "value1")
        cache.get("key1")  # Hit
        cache.get("key2")  # Miss
        
        stats = cache.get_stats()
        assert stats['hits'] == 1
        assert stats['misses'] == 1
        assert stats['size'] == 1
    
    def test_cached_tool_decorator(self):
        """Test cached_tool decorator"""
        call_count = [0]
        
        @cached_tool(ttl=3600)
        def expensive_function(x):
            call_count[0] += 1
            return x * 2
        
        result1 = expensive_function(5)
        result2 = expensive_function(5)
        
        assert result1 == 10
        assert result2 == 10
        assert call_count[0] == 1  # Should only be called once


class TestTurboMemory:
    """Test TurboMemoryManager"""
    
    def test_token_counting(self):
        """Test token counting"""
        memory_mgr = TurboMemoryManager(model="gpt-4")
        
        text = "Hello, world!"
        tokens = memory_mgr.count_tokens(text)
        
        assert tokens > 0
        assert isinstance(tokens, int)
    
    def test_message_token_counting(self):
        """Test message token counting"""
        memory_mgr = TurboMemoryManager(model="gpt-4")
        
        message = {"role": "user", "content": "Hello, world!"}
        tokens = memory_mgr.count_message_tokens(message)
        
        assert tokens > 0
    
    def test_context_optimization(self):
        """Test context optimization"""
        memory_mgr = TurboMemoryManager(model="gpt-4", max_tokens=100)
        
        messages = [
            {"role": "system", "content": "You are a helpful assistant."},
            {"role": "user", "content": "Question 1"},
            {"role": "assistant", "content": "Answer 1"},
            {"role": "user", "content": "Question 2"},
            {"role": "assistant", "content": "Answer 2"},
            {"role": "user", "content": "Question 3"},
            {"role": "assistant", "content": "Answer 3"},
        ]
        
        optimized = memory_mgr.optimize_context(messages, keep_recent=2)
        
        # Should keep system message + recent exchanges
        assert len(optimized) <= len(messages)
        assert optimized[0]['role'] == 'system'
    
    def test_text_truncation(self):
        """Test text truncation"""
        memory_mgr = TurboMemoryManager(model="gpt-4")
        
        long_text = "word " * 1000
        truncated = memory_mgr.truncate_text(long_text, max_tokens=50)
        
        assert len(memory_mgr.count_tokens(truncated)) <= 50
        assert truncated.endswith("...")
    
    def test_text_chunking(self):
        """Test text chunking"""
        memory_mgr = TurboMemoryManager(model="gpt-4")
        
        long_text = "word " * 1000
        chunks = memory_mgr.split_into_chunks(long_text, chunk_size=100, overlap=20)
        
        assert len(chunks) > 1
        assert all(isinstance(chunk, str) for chunk in chunks)


class TestMicroAgents:
    """Test MicroAgent system"""
    
    def test_microagent_creation(self):
        """Test creating a microagent"""
        agent = MicroAgent(
            name="test_agent",
            type="knowledge",
            version="1.0.0",
            agent="Agent",
            triggers=["test", "testing"],
            content="Test content",
            metadata={}
        )
        
        assert agent.name == "test_agent"
        assert agent.type == "knowledge"
        assert "test" in agent.triggers
    
    def test_microagent_trigger_matching(self):
        """Test trigger matching"""
        agent = MicroAgent(
            name="test_agent",
            type="knowledge",
            version="1.0.0",
            agent="Agent",
            triggers=["documentation", "docs"],
            content="Test content",
            metadata={}
        )
        
        assert agent.matches_trigger("write documentation")
        assert agent.matches_trigger("update docs")
        assert not agent.matches_trigger("unrelated query")
    
    def test_microagent_manager(self):
        """Test MicroAgentManager"""
        # Create temporary directory for test
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = MicroAgentManager(Path(tmpdir))
            
            # Create a test microagent
            agent = manager.create_microagent(
                name="test_agent",
                agent_type="knowledge",
                triggers=["test"],
                content="Test content"
            )
            
            assert agent.name == "test_agent"
            assert "test_agent" in manager.agents
            
            # Test finding agents
            matching = manager.find_matching_agents("test query")
            assert len(matching) > 0
    
    def test_microagent_activation(self):
        """Test microagent activation"""
        import tempfile
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = MicroAgentManager(Path(tmpdir))
            
            # Create test microagents
            manager.create_microagent(
                name="agent1",
                agent_type="knowledge",
                triggers=["test1"],
                content="Content 1"
            )
            manager.create_microagent(
                name="agent2",
                agent_type="knowledge",
                triggers=["test2"],
                content="Content 2"
            )
            
            # Activate agents
            activated = manager.activate_agents("test1 query", max_agents=2)
            
            assert len(activated) > 0
            assert any(a.name == "agent1" for a in activated)


class TestContextWindowManager:
    """Test ContextWindowManager"""
    
    def test_context_window_management(self):
        """Test context window management"""
        memory_mgr = TurboMemoryManager(model="gpt-4", max_tokens=1000)
        window_mgr = ContextWindowManager(
            memory_mgr,
            auto_optimize=True,
            optimization_threshold=0.8
        )
        
        # Add messages
        window_mgr.add_message({"role": "user", "content": "Hello"})
        window_mgr.add_message({"role": "assistant", "content": "Hi there!"})
        
        messages = window_mgr.get_messages()
        assert len(messages) == 2
    
    def test_auto_optimization(self):
        """Test automatic optimization"""
        memory_mgr = TurboMemoryManager(model="gpt-4", max_tokens=100)
        window_mgr = ContextWindowManager(
            memory_mgr,
            auto_optimize=True,
            optimization_threshold=0.5
        )
        
        # Add many messages to trigger optimization
        for i in range(20):
            window_mgr.add_message({
                "role": "user",
                "content": f"Message {i} " * 10
            })
        
        # Should have triggered optimization
        assert window_mgr.optimization_count > 0


def run_tests():
    """Run all tests"""
    pytest.main([__file__, "-v"])


if __name__ == "__main__":
    run_tests()

