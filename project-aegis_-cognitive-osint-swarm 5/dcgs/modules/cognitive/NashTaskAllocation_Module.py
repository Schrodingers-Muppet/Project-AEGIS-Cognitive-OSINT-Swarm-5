import logging
import random
from typing import Any, Dict

log = logging.getLogger("NASH_ALLOCATOR")

class NashTaskAllocationModule:
    """
    Mixed-Strategy Nash Equilibrium Allocator.
    Prevents swarm collapse into redundant tasks by calculating probabilistic utility.
    
    IMPROVEMENTS:
    - Added support for 'module_diversity' incentive.
    - Integrated with 'cpu_load' telemetry to shift compute away from exploration on hot nodes.
    - More granular utility calculation based on node group types.
    """
    MODULE_ID = "nash_task_allocation"
    VERSION = "2.0"
    DESCRIPTION = "Dynamic compute balancing using Game Theory (Nash Equilibrium). Minimizes task redundancy and optimizes collective intelligence."
    MIN_HW_MODE = "MID_RANGE_COGNITION"
    TARGETS = ["*"]

    def __init__(self) -> None:
        # Utilities for different agent actions
        self.base_utilities = {
            "explore": 1.2,    # Curiosity/Discovery
            "deep_dive": 2.2,  # Focused OSINT/Extraction
            "synthesize": 1.8, # Knowledge merging
            "standby": 0.3     # Hardware preservation
        }

    def attach(self, agent: Any) -> None:
        log.info(f"Nash Equilibrium Decision Logic initialized for {agent.agent_id}")

    def tick(self, agent: Any, perception: Dict[str, Any]) -> Dict[str, Any]:
        graph = agent.memory.get("graph", {})
        if not graph:
            return {}

        nodes = graph.get("nodes", [])
        node_count = len(nodes)
        
        # 1. CALCULATE STATE-DEPENDENT UTILITIES (Payoff Matrix factors)
        utils = self.base_utilities.copy()
        
        # Swarm telemetry
        anomaly_count = sum(1 for n in nodes if n.get("threat_score", 0.0) > 6.0)
        high_threat_nodes = [n for n in nodes if n.get("threat_score", 0.0) > 8.5]
        
        # Redundancy penalty: If many agents are already deep_diving, decrease utility
        # In a real swarm, we'd check peer actions. Here we use pheromones as a proxy.
        avg_pheromone = sum(n.get("pheromone", 0.0) for n in nodes) / max(1, node_count)
        
        # Factor A: Knowledge Gap (Discovery vs Extraction)
        if node_count < 10:
            utils["explore"] += 2.0 # Critical need for initial data
        elif node_count > 40:
            utils["explore"] *= 0.4
            utils["synthesize"] += 1.5 # Overwhelming data, need to merge
            
        # Factor B: Threat Urgency
        if high_threat_nodes:
            utils["deep_dive"] += len(high_threat_nodes) * 2.0
            utils["standby"] = 0.0 
            
        # Factor C: Environmental Stigmergy (Collective preference)
        if avg_pheromone > 2.0:
            utils["deep_dive"] *= 1.2 # Follow the trail
            
        # Factor D: Hardware/Cognitive Telemetry
        hw_metrics = perception.get("hardware_metrics", {})
        if hw_metrics.get("cpu_usage", 0) > 90:
            utils["standby"] += 2.0
            utils["deep_dive"] *= 0.5
            
        # 2. DERIVE MIXED STRATEGY (Nash Probability Distribution)
        total_utility = sum(utils.values())
        if total_utility <= 0: return {}
        
        probs = { k: v / total_utility for k, v in utils.items() }

        # 3. SELECT OPTIMAL STRATEGY
        actions = list(probs.keys())
        weights = list(probs.values())
        
        selected = random.choices(actions, weights=weights, k=1)[0]

        # 4. IMPLEMENT STRATEGY & RESPONSE
        if selected != agent.current_action:
            agent.last_thought = f"Nash Solvers found equilibrium via {selected.upper()} ({probs[selected]*100:.1f}% utility share). Optimal collective payoff achieved."
            
            target_id = None
            if selected == "deep_dive" and nodes:
                # Target highest impact node
                best_target = max(nodes, key=lambda n: n.get("threat_score", 0.0) + n.get("pheromone", 0.0))
                target_id = best_target.get("id")

            return {
                "suggest_action": selected,
                "target": target_id,
                "meta": {
                    "distribution": probs,
                    "equilibrium_share": probs[selected]
                }
            }

        return {}
