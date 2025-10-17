---
name: performance
type: knowledge
version: 1.0.0
agent: Agent
triggers:
- performance
- optimize
- speed
- fast
- turbo
- schnell
- efficiency
---

# Performance Optimization Guidelines

When optimizing code or systems for performance, follow these principles:

## Core Principles

1. **Measure First**: Always profile before optimizing. Use benchmarks to identify bottlenecks.
2. **Optimize Bottlenecks**: Focus on the 20% of code that takes 80% of the time.
3. **Parallel Execution**: Use async/await and parallel processing where possible.
4. **Caching**: Cache expensive operations and API calls.
5. **Memory Efficiency**: Optimize memory usage and context windows.

## Hyper-Agent-Turbo Optimizations

### Async Optimization
- Use `turbo_async.py` for parallel tool execution
- Batch independent operations
- Apply rate limiting to avoid API throttling

### Caching Strategy
- Use `turbo_cache.py` for response and tool result caching
- Set appropriate TTL values
- Monitor cache hit rates

### Memory Management
- Use `turbo_memory.py` for context optimization
- Trim old messages when approaching token limits
- Summarize context when necessary

### Model Selection
- Use faster models for simple tasks
- Reserve powerful models for complex reasoning
- Consider cost vs. speed tradeoffs

## Performance Checklist

- [ ] Profile code to identify bottlenecks
- [ ] Implement caching for repeated operations
- [ ] Use parallel execution for independent tasks
- [ ] Optimize context window usage
- [ ] Select appropriate models for task complexity
- [ ] Monitor and log performance metrics
- [ ] Set up performance benchmarks

## Schnell! Schnell! Quick Wins

1. **Enable Caching**: Immediate 40-60% speedup for repeated queries
2. **Parallel Tools**: 2-3x throughput for independent operations
3. **Context Optimization**: 30-40% token reduction
4. **Fast Model Routing**: Automatic model selection for speed

