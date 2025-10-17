"""
Turbo Memory Manager - Hyper-Agent-Turbo Optimization Module
Optimizes context window usage and memory management
"""

from typing import List, Dict, Any, Optional
import tiktoken
from python.helpers.print_style import PrintStyle


class TurboMemoryManager:
    """Optimize context window usage and memory management"""
    
    def __init__(
        self, 
        model: str = "gpt-4", 
        max_tokens: int = 8000,
        reserve_tokens: int = 1000
    ):
        """
        Initialize TurboMemoryManager
        
        Args:
            model: Model name for token encoding
            max_tokens: Maximum tokens for context
            reserve_tokens: Tokens to reserve for response
        """
        try:
            self.encoder = tiktoken.encoding_for_model(model)
        except KeyError:
            # Fallback to cl100k_base for unknown models
            self.encoder = tiktoken.get_encoding("cl100k_base")
        
        self.max_tokens = max_tokens
        self.reserve_tokens = reserve_tokens
        self.available_tokens = max_tokens - reserve_tokens
        
    def count_tokens(self, text: str) -> int:
        """Count tokens in text"""
        return len(self.encoder.encode(text))
    
    def count_message_tokens(self, message: Dict[str, Any]) -> int:
        """Count tokens in a message"""
        # Count role and content
        tokens = 0
        if 'role' in message:
            tokens += len(self.encoder.encode(message['role']))
        if 'content' in message:
            content = message['content']
            if isinstance(content, str):
                tokens += len(self.encoder.encode(content))
            elif isinstance(content, list):
                # Handle multimodal content
                for item in content:
                    if isinstance(item, dict) and 'text' in item:
                        tokens += len(self.encoder.encode(item['text']))
        # Add overhead for message formatting
        tokens += 4
        return tokens
    
    def count_messages_tokens(self, messages: List[Dict[str, Any]]) -> int:
        """Count total tokens in message list"""
        return sum(self.count_message_tokens(msg) for msg in messages)
    
    def optimize_context(
        self, 
        messages: List[Dict[str, Any]],
        keep_system: bool = True,
        keep_recent: int = 5
    ) -> List[Dict[str, Any]]:
        """
        Trim context to fit within token limit while preserving important messages
        
        Args:
            messages: List of messages
            keep_system: Whether to always keep system messages
            keep_recent: Number of recent exchanges to keep
            
        Returns:
            Optimized message list
        """
        total_tokens = self.count_messages_tokens(messages)
        
        if total_tokens <= self.available_tokens:
            return messages
        
        # Separate message types
        system_msgs = [m for m in messages if m.get('role') == 'system']
        user_msgs = [m for m in messages if m.get('role') == 'user']
        assistant_msgs = [m for m in messages if m.get('role') == 'assistant']
        tool_msgs = [m for m in messages if m.get('role') == 'tool']
        
        # Build optimized context
        optimized = []
        
        # Always include system messages if requested
        if keep_system:
            optimized.extend(system_msgs)
        
        # Keep recent exchanges (user + assistant pairs)
        recent_exchanges = []
        for i in range(min(keep_recent, len(user_msgs))):
            idx = -(i + 1)
            if abs(idx) <= len(user_msgs):
                recent_exchanges.insert(0, user_msgs[idx])
            if abs(idx) <= len(assistant_msgs):
                recent_exchanges.insert(1, assistant_msgs[idx])
        
        optimized.extend(recent_exchanges)
        
        # Check if we're still over limit
        current_tokens = self.count_messages_tokens(optimized)
        
        if current_tokens > self.available_tokens:
            # More aggressive trimming needed
            # Keep system + last 2 exchanges
            optimized = system_msgs if keep_system else []
            optimized.extend(user_msgs[-2:])
            optimized.extend(assistant_msgs[-2:])
        
        tokens_saved = total_tokens - self.count_messages_tokens(optimized)
        if tokens_saved > 0:
            PrintStyle.standard(
                f"💾 Memory optimized: saved {tokens_saved} tokens "
                f"({len(messages)} → {len(optimized)} messages)"
            )
        
        return optimized
    
    def summarize_messages(
        self, 
        messages: List[Dict[str, Any]],
        summary_prompt: str = "Summarize the following conversation concisely:"
    ) -> str:
        """
        Create a summary of messages to save tokens
        
        Args:
            messages: Messages to summarize
            summary_prompt: Prompt for summarization
            
        Returns:
            Summary text
        """
        # Simple summarization - can be enhanced with LLM
        user_count = sum(1 for m in messages if m.get('role') == 'user')
        assistant_count = sum(1 for m in messages if m.get('role') == 'assistant')
        tool_count = sum(1 for m in messages if m.get('role') == 'tool')
        
        summary = (
            f"Previous context: {len(messages)} messages exchanged "
            f"({user_count} user, {assistant_count} assistant, {tool_count} tool). "
        )
        
        # Extract key topics from user messages
        topics = []
        for msg in messages:
            if msg.get('role') == 'user':
                content = msg.get('content', '')
                if isinstance(content, str) and len(content) > 0:
                    # Simple topic extraction - first few words
                    words = content.split()[:10]
                    topics.append(' '.join(words))
        
        if topics:
            summary += f"Topics discussed: {'; '.join(topics[:3])}..."
        
        return summary
    
    def truncate_text(self, text: str, max_tokens: int) -> str:
        """
        Truncate text to fit within token limit
        
        Args:
            text: Text to truncate
            max_tokens: Maximum tokens allowed
            
        Returns:
            Truncated text
        """
        tokens = self.encoder.encode(text)
        if len(tokens) <= max_tokens:
            return text
        
        # Truncate and decode
        truncated_tokens = tokens[:max_tokens]
        truncated_text = self.encoder.decode(truncated_tokens)
        
        return truncated_text + "..."
    
    def split_into_chunks(
        self, 
        text: str, 
        chunk_size: int = 2000,
        overlap: int = 200
    ) -> List[str]:
        """
        Split text into overlapping chunks
        
        Args:
            text: Text to split
            chunk_size: Maximum tokens per chunk
            overlap: Overlap tokens between chunks
            
        Returns:
            List of text chunks
        """
        tokens = self.encoder.encode(text)
        chunks = []
        
        start = 0
        while start < len(tokens):
            end = min(start + chunk_size, len(tokens))
            chunk_tokens = tokens[start:end]
            chunk_text = self.encoder.decode(chunk_tokens)
            chunks.append(chunk_text)
            
            # Move start forward, accounting for overlap
            start = end - overlap
            if start >= len(tokens):
                break
        
        return chunks
    
    def get_memory_stats(self, messages: List[Dict[str, Any]]) -> dict:
        """Get memory usage statistics"""
        total_tokens = self.count_messages_tokens(messages)
        usage_percent = (total_tokens / self.available_tokens) * 100
        
        return {
            'total_messages': len(messages),
            'total_tokens': total_tokens,
            'available_tokens': self.available_tokens,
            'max_tokens': self.max_tokens,
            'usage_percent': usage_percent,
            'tokens_remaining': self.available_tokens - total_tokens,
            'needs_optimization': total_tokens > self.available_tokens
        }
    
    def print_memory_stats(self, messages: List[Dict[str, Any]]):
        """Print memory usage statistics"""
        stats = self.get_memory_stats(messages)
        
        PrintStyle.standard("\n💾 Memory Statistics:")
        PrintStyle.standard(f"  Messages: {stats['total_messages']}")
        PrintStyle.standard(f"  Tokens: {stats['total_tokens']} / {stats['available_tokens']}")
        PrintStyle.standard(f"  Usage: {stats['usage_percent']:.1f}%")
        PrintStyle.standard(f"  Remaining: {stats['tokens_remaining']}")
        
        if stats['needs_optimization']:
            PrintStyle.standard("  ⚠️ Context optimization recommended!")


class ContextWindowManager:
    """Manage sliding context window with automatic optimization"""
    
    def __init__(
        self, 
        memory_manager: TurboMemoryManager,
        auto_optimize: bool = True,
        optimization_threshold: float = 0.8
    ):
        """
        Initialize ContextWindowManager
        
        Args:
            memory_manager: TurboMemoryManager instance
            auto_optimize: Whether to automatically optimize when threshold reached
            optimization_threshold: Threshold (0-1) for automatic optimization
        """
        self.memory_manager = memory_manager
        self.auto_optimize = auto_optimize
        self.optimization_threshold = optimization_threshold
        self.messages: List[Dict[str, Any]] = []
        self.optimization_count = 0
    
    def add_message(self, message: Dict[str, Any]):
        """Add message to context window"""
        self.messages.append(message)
        
        if self.auto_optimize:
            stats = self.memory_manager.get_memory_stats(self.messages)
            usage = stats['usage_percent'] / 100
            
            if usage > self.optimization_threshold:
                self.optimize()
    
    def optimize(self):
        """Optimize context window"""
        original_count = len(self.messages)
        self.messages = self.memory_manager.optimize_context(self.messages)
        self.optimization_count += 1
        
        PrintStyle.standard(
            f"🔄 Context optimized (#{self.optimization_count}): "
            f"{original_count} → {len(self.messages)} messages"
        )
    
    def get_messages(self) -> List[Dict[str, Any]]:
        """Get current messages"""
        return self.messages
    
    def clear(self):
        """Clear all messages"""
        self.messages = []
        self.optimization_count = 0


# Global memory manager instance
_global_memory_manager: Optional[TurboMemoryManager] = None


def get_memory_manager(model: str = "gpt-4") -> TurboMemoryManager:
    """Get or create global memory manager"""
    global _global_memory_manager
    if _global_memory_manager is None:
        _global_memory_manager = TurboMemoryManager(model=model)
    return _global_memory_manager

