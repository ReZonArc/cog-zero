"""
Microagents System - Specialized sub-agents for focused tasks
Inspired by OpenHands microagents architecture
"""

from dataclasses import dataclass
from typing import List, Dict, Any, Optional
import yaml
from pathlib import Path
from python.helpers.print_style import PrintStyle


@dataclass
class MicroAgent:
    """Microagent definition with metadata and content"""
    
    name: str
    type: str  # knowledge, action, monitor, validator
    version: str
    agent: str  # Parent agent class
    triggers: List[str]
    content: str
    metadata: Dict[str, Any]
    
    @staticmethod
    def load_from_file(filepath: Path) -> 'MicroAgent':
        """
        Load microagent from markdown file with YAML frontmatter
        
        Format:
            ---
            name: documentation
            type: knowledge
            version: 1.0.0
            agent: CodeActAgent
            triggers:
            - documentation
            - docs
            ---
            # Content here
        """
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Parse YAML frontmatter
        if content.startswith('---'):
            parts = content.split('---', 2)
            if len(parts) >= 3:
                try:
                    metadata = yaml.safe_load(parts[1])
                    body = parts[2].strip()
                    
                    return MicroAgent(
                        name=metadata.get('name', filepath.stem),
                        type=metadata.get('type', 'knowledge'),
                        version=metadata.get('version', '1.0.0'),
                        agent=metadata.get('agent', 'Agent'),
                        triggers=metadata.get('triggers', []),
                        content=body,
                        metadata=metadata
                    )
                except yaml.YAMLError as e:
                    raise ValueError(f"Invalid YAML in {filepath}: {e}")
        
        raise ValueError(f"Invalid microagent format (missing frontmatter): {filepath}")
    
    def matches_trigger(self, query: str) -> bool:
        """Check if query matches any trigger"""
        query_lower = query.lower()
        return any(trigger.lower() in query_lower for trigger in self.triggers)
    
    def get_context_prompt(self) -> str:
        """Get formatted prompt for context injection"""
        return f"""
# Microagent: {self.name} (v{self.version})
Type: {self.type}

{self.content}
"""
    
    def __repr__(self) -> str:
        return f"MicroAgent({self.name}, type={self.type}, triggers={self.triggers})"


class MicroAgentManager:
    """Manage and activate microagents"""
    
    def __init__(self, microagents_dir: Optional[Path] = None):
        """
        Initialize MicroAgentManager
        
        Args:
            microagents_dir: Directory containing microagent definitions
        """
        self.microagents_dir = microagents_dir or Path("./.microagents")
        self.agents: Dict[str, MicroAgent] = {}
        self.activation_history: List[Dict[str, Any]] = []
        
        if self.microagents_dir.exists():
            self.load_all()
    
    def load_all(self):
        """Load all microagents from directory"""
        if not self.microagents_dir.exists():
            PrintStyle.standard(f"⚠️ Microagents directory not found: {self.microagents_dir}")
            return
        
        loaded = 0
        failed = 0
        
        for filepath in self.microagents_dir.glob('*.md'):
            try:
                agent = MicroAgent.load_from_file(filepath)
                self.agents[agent.name] = agent
                loaded += 1
            except Exception as e:
                PrintStyle.standard(f"⚠️ Failed to load microagent {filepath.name}: {e}")
                failed += 1
        
        if loaded > 0:
            PrintStyle.standard(f"✅ Loaded {loaded} microagents ({failed} failed)")
    
    def reload(self):
        """Reload all microagents"""
        self.agents.clear()
        self.load_all()
    
    def find_matching_agents(
        self, 
        query: str, 
        agent_type: Optional[str] = None
    ) -> List[MicroAgent]:
        """
        Find microagents matching query triggers
        
        Args:
            query: Query text to match against triggers
            agent_type: Optional filter by agent type
            
        Returns:
            List of matching microagents
        """
        matching = []
        
        for agent in self.agents.values():
            # Filter by type if specified
            if agent_type and agent.type != agent_type:
                continue
            
            # Check trigger match
            if agent.matches_trigger(query):
                matching.append(agent)
        
        return matching
    
    def get_agent(self, name: str) -> Optional[MicroAgent]:
        """Get microagent by name"""
        return self.agents.get(name)
    
    def get_agent_context(self, agent_name: str) -> Optional[str]:
        """Get microagent content for context injection"""
        agent = self.agents.get(agent_name)
        if agent:
            return agent.get_context_prompt()
        return None
    
    def activate_agents(
        self, 
        query: str, 
        max_agents: int = 3
    ) -> List[MicroAgent]:
        """
        Activate microagents for a query
        
        Args:
            query: Query text
            max_agents: Maximum number of agents to activate
            
        Returns:
            List of activated microagents
        """
        matching = self.find_matching_agents(query)
        
        # Sort by relevance (number of trigger matches)
        matching.sort(
            key=lambda a: sum(1 for t in a.triggers if t.lower() in query.lower()),
            reverse=True
        )
        
        # Limit to max_agents
        activated = matching[:max_agents]
        
        # Record activation
        if activated:
            self.activation_history.append({
                'query': query,
                'agents': [a.name for a in activated],
                'count': len(activated)
            })
            
            PrintStyle.standard(
                f"🤖 Activated {len(activated)} microagent(s): "
                f"{', '.join(a.name for a in activated)}"
            )
        
        return activated
    
    def get_combined_context(self, agents: List[MicroAgent]) -> str:
        """Get combined context from multiple microagents"""
        if not agents:
            return ""
        
        contexts = [agent.get_context_prompt() for agent in agents]
        return "\n\n".join(contexts)
    
    def list_agents(self, agent_type: Optional[str] = None) -> List[MicroAgent]:
        """List all microagents, optionally filtered by type"""
        agents = list(self.agents.values())
        
        if agent_type:
            agents = [a for a in agents if a.type == agent_type]
        
        return agents
    
    def get_stats(self) -> dict:
        """Get microagent statistics"""
        type_counts = {}
        for agent in self.agents.values():
            type_counts[agent.type] = type_counts.get(agent.type, 0) + 1
        
        return {
            'total_agents': len(self.agents),
            'types': type_counts,
            'activations': len(self.activation_history),
            'agents_by_name': list(self.agents.keys())
        }
    
    def print_stats(self):
        """Print microagent statistics"""
        stats = self.get_stats()
        
        PrintStyle.standard("\n🤖 Microagent Statistics:")
        PrintStyle.standard(f"  Total agents: {stats['total_agents']}")
        PrintStyle.standard(f"  Activations: {stats['activations']}")
        PrintStyle.standard(f"  Types: {stats['types']}")
        PrintStyle.standard(f"  Agents: {', '.join(stats['agents_by_name'])}")
    
    def create_microagent(
        self,
        name: str,
        agent_type: str,
        triggers: List[str],
        content: str,
        version: str = "1.0.0",
        agent: str = "Agent"
    ) -> MicroAgent:
        """
        Create a new microagent programmatically
        
        Args:
            name: Agent name
            agent_type: Agent type (knowledge, action, monitor, validator)
            triggers: List of trigger keywords
            content: Agent content/instructions
            version: Version string
            agent: Parent agent class
            
        Returns:
            Created MicroAgent instance
        """
        microagent = MicroAgent(
            name=name,
            type=agent_type,
            version=version,
            agent=agent,
            triggers=triggers,
            content=content,
            metadata={
                'name': name,
                'type': agent_type,
                'version': version,
                'agent': agent,
                'triggers': triggers
            }
        )
        
        self.agents[name] = microagent
        
        # Save to file
        self.save_microagent(microagent)
        
        return microagent
    
    def save_microagent(self, microagent: MicroAgent):
        """Save microagent to file"""
        self.microagents_dir.mkdir(parents=True, exist_ok=True)
        
        filepath = self.microagents_dir / f"{microagent.name}.md"
        
        # Create YAML frontmatter
        frontmatter = yaml.dump({
            'name': microagent.name,
            'type': microagent.type,
            'version': microagent.version,
            'agent': microagent.agent,
            'triggers': microagent.triggers
        }, default_flow_style=False)
        
        # Write file
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write("---\n")
            f.write(frontmatter)
            f.write("---\n\n")
            f.write(microagent.content)
        
        PrintStyle.standard(f"✅ Saved microagent: {filepath}")


# Global microagent manager instance
_global_manager: Optional[MicroAgentManager] = None


def get_microagent_manager(microagents_dir: Optional[Path] = None) -> MicroAgentManager:
    """Get or create global microagent manager"""
    global _global_manager
    if _global_manager is None:
        _global_manager = MicroAgentManager(microagents_dir)
    return _global_manager


def activate_microagents(query: str, max_agents: int = 3) -> List[MicroAgent]:
    """
    Convenience function to activate microagents
    
    Usage:
        agents = activate_microagents("write documentation for this code")
        context = get_microagent_manager().get_combined_context(agents)
    """
    manager = get_microagent_manager()
    return manager.activate_agents(query, max_agents)

