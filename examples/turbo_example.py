"""
Hyper-Agent-Turbo Integration Example
Demonstrates how to use turbo features in your agent
"""

import asyncio
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from python.helpers.turbo_async import turbo_parallel, turbo_timeout, get_turbo_executor
from python.helpers.turbo_cache import get_response_cache, get_tool_cache, cached_tool
from python.helpers.turbo_memory import get_memory_manager
from python.helpers.microagents import get_microagent_manager, activate_microagents
from python.helpers.print_style import PrintStyle


# Example 1: Parallel Tool Execution
async def example_parallel_execution():
    """Demonstrate parallel execution of multiple operations"""
    PrintStyle.standard("\n" + "="*60)
    PrintStyle.standard("Example 1: Parallel Tool Execution")
    PrintStyle.standard("="*60)
    
    async def fetch_data(source: str):
        """Simulate fetching data from a source"""
        await asyncio.sleep(0.5)  # Simulate network delay
        return f"Data from {source}"
    
    # Execute multiple fetches in parallel
    results = await turbo_parallel(
        fetch_data("API-1"),
        fetch_data("API-2"),
        fetch_data("API-3"),
        fetch_data("API-4"),
        show_progress=True
    )
    
    PrintStyle.standard("\nResults:")
    for i, result in enumerate(results, 1):
        PrintStyle.standard(f"  {i}. {result}")


# Example 2: Caching
def example_caching():
    """Demonstrate caching for expensive operations"""
    PrintStyle.standard("\n" + "="*60)
    PrintStyle.standard("Example 2: Intelligent Caching")
    PrintStyle.standard("="*60)
    
    @cached_tool(ttl=3600)
    def expensive_calculation(x: int, y: int) -> int:
        """Simulate expensive calculation"""
        PrintStyle.standard(f"  Computing {x} + {y}...")
        return x + y
    
    # First call - will execute
    PrintStyle.standard("\nFirst call:")
    result1 = expensive_calculation(10, 20)
    PrintStyle.standard(f"  Result: {result1}")
    
    # Second call - will use cache
    PrintStyle.standard("\nSecond call (cached):")
    result2 = expensive_calculation(10, 20)
    PrintStyle.standard(f"  Result: {result2}")
    
    # Get cache statistics
    from python.helpers.turbo_cache import print_cache_stats
    print_cache_stats()


# Example 3: Memory Optimization
def example_memory_optimization():
    """Demonstrate context window optimization"""
    PrintStyle.standard("\n" + "="*60)
    PrintStyle.standard("Example 3: Memory Optimization")
    PrintStyle.standard("="*60)
    
    memory_mgr = get_memory_manager(model="gpt-4")
    
    # Create a long conversation
    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
    ]
    
    for i in range(10):
        messages.append({"role": "user", "content": f"Question {i+1}: " + "word " * 50})
        messages.append({"role": "assistant", "content": f"Answer {i+1}: " + "word " * 50})
    
    PrintStyle.standard(f"\nOriginal messages: {len(messages)}")
    
    # Show memory stats
    memory_mgr.print_memory_stats(messages)
    
    # Optimize context
    optimized = memory_mgr.optimize_context(messages, keep_recent=3)
    PrintStyle.standard(f"\nOptimized messages: {len(optimized)}")
    
    # Show optimized stats
    memory_mgr.print_memory_stats(optimized)


# Example 4: Microagents
def example_microagents():
    """Demonstrate microagent activation"""
    PrintStyle.standard("\n" + "="*60)
    PrintStyle.standard("Example 4: Microagents System")
    PrintStyle.standard("="*60)
    
    manager = get_microagent_manager()
    
    # Show available microagents
    PrintStyle.standard("\nAvailable microagents:")
    for agent in manager.list_agents():
        PrintStyle.standard(f"  - {agent.name} ({agent.type}): {', '.join(agent.triggers)}")
    
    # Activate microagents for a query
    query = "How do I optimize performance and write documentation?"
    PrintStyle.standard(f"\nQuery: {query}")
    
    activated = activate_microagents(query, max_agents=3)
    
    if activated:
        PrintStyle.standard(f"\nActivated {len(activated)} microagent(s):")
        for agent in activated:
            PrintStyle.standard(f"  - {agent.name}")
        
        # Get combined context
        context = manager.get_combined_context(activated)
        PrintStyle.standard(f"\nCombined context length: {len(context)} characters")
    
    # Show statistics
    manager.print_stats()


# Example 5: Complete Integration
async def example_complete_integration():
    """Demonstrate complete turbo integration"""
    PrintStyle.standard("\n" + "="*60)
    PrintStyle.standard("Example 5: Complete Turbo Integration")
    PrintStyle.standard("="*60)
    
    # Initialize all turbo components
    executor = get_turbo_executor(max_workers=5)
    response_cache = get_response_cache()
    memory_mgr = get_memory_manager()
    microagent_mgr = get_microagent_manager()
    
    PrintStyle.standard("\n✅ All turbo components initialized")
    
    # Simulate a complex agent workflow
    PrintStyle.standard("\nSimulating agent workflow...")
    
    # 1. Activate microagents
    query = "Optimize performance and create documentation"
    agents = activate_microagents(query)
    
    # 2. Parallel data fetching
    async def fetch_context(source):
        await asyncio.sleep(0.2)
        return f"Context from {source}"
    
    contexts = await turbo_parallel(
        fetch_context("knowledge_base"),
        fetch_context("memory"),
        fetch_context("web_search"),
        show_progress=False
    )
    
    # 3. Build messages with context
    messages = [
        {"role": "system", "content": "You are a helpful assistant."},
        {"role": "user", "content": query},
    ]
    
    # 4. Optimize memory if needed
    stats = memory_mgr.get_memory_stats(messages)
    if stats['needs_optimization']:
        messages = memory_mgr.optimize_context(messages)
    
    PrintStyle.standard("\n✅ Workflow completed successfully")
    
    # Show execution stats
    exec_stats = executor.get_stats()
    PrintStyle.standard(f"\nExecution statistics:")
    PrintStyle.standard(f"  Total executions: {exec_stats['total_executions']}")
    PrintStyle.standard(f"  Average time: {exec_stats['average_time']:.3f}s")


async def main():
    """Run all examples"""
    PrintStyle.standard("\n" + "="*60)
    PrintStyle.standard("HYPER-AGENT-TURBO EXAMPLES")
    PrintStyle.standard("Schnell! Schnell! 🚀")
    PrintStyle.standard("="*60)
    
    # Run examples
    await example_parallel_execution()
    example_caching()
    example_memory_optimization()
    example_microagents()
    await example_complete_integration()
    
    PrintStyle.standard("\n" + "="*60)
    PrintStyle.standard("All examples completed! 🎉")
    PrintStyle.standard("="*60 + "\n")


if __name__ == "__main__":
    asyncio.run(main())

