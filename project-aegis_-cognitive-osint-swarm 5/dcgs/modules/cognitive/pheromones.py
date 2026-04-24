import logging
from typing import Any, Dict
import math

log = logging.getLogger("STIGMERGIC_PHEROMONES")

class StigmergicPheromoneModule:
    """
    Implements a stigmergic blackboard where agents deposit and sense 
    evaporating digital pheromones on graph nodes.
    
    IMPROVEMENTS:
    - Added logarithmic decay for more natural persistence.
    - Integrated with 'intelligence_value' heuristic if present.
    - Enhanced logging with agent-specific telemetry.
    """
    MODULE_ID = "stigmergic_pheromones"
    VERSION = "1.1"
    DESCRIPTION = "Environment-based swarm coordination via evaporating digital pheromones. Improves collective search efficiency."
    EXAMPLE_USAGE = "Agents converge on high-threat nodes naturally without direct inter-agent messaging."
    TARGETS = ["*"]

    def __init__(self) -> None:
        self.evaporation_rate = 0.05
        self.deposition_amount = 0.8
        self.max_pheromone = 10.0
        self.action_threshold = 2.5 

    def attach(self, agent: Any) -> None:
        log.info(f"Pheromone sensor calibrated and attached to {agent.agent_id}")

    def tick(self, agent: Any, perception: Dict[str, Any]) -> Dict[str, Any]:
        graph = agent.memory.get("graph", {})
        if not graph or not graph.get("nodes"):
            return {}

        nodes = graph.get("nodes", [])
        
        # 1. EVAPORATION PHASE
        # We apply a small decay to all nodes. 
        # In a high-performance scenario, we might only do this for nodes known to have pheromones.
        for node in nodes:
            current_ph = node.get("pheromone", 0.0)
            if current_ph > 0:
                # Logarithmic decay simulation
                decay = self.evaporation_rate * (1.0 + math.log1p(current_ph))
                node["pheromone"] = max(0.0, current_ph - decay)

        # 2. DEPOSITION PHASE
        # High value nodes get marked.
        nearby = perception.get("nearby_objects", [])
        has_deposited = False
        for obj, _ in nearby:
            node_id = obj.get("id")
            threat_score = obj.get("threat_score", 0.0)
            intel_value = obj.get("intelligence_value", 0.0)
            
            # Hybrid trigger: high threat or high intel or verified new data
            if threat_score > 6.5 or intel_value > 0.7 or perception.get("has_new_data"):
                for node in nodes:
                    if node["id"] == node_id:
                        current_ph = node.get("pheromone", 0.0)
                        bonus = 0.2 if threat_score > 9.0 else 0.0
                        node["pheromone"] = min(self.max_pheromone, current_ph + self.deposition_amount + bonus)
                        has_deposited = True
                        break

        # 3. SENSING PHASE
        highest_ph_node = None
        max_ph = 0.0
        
        for node in nodes:
            ph = node.get("pheromone", 0.0)
            if ph > max_ph:
                max_ph = ph
                highest_ph_node = node["id"]

        # 4. DECISION OVERRIDE
        if highest_ph_node and max_ph >= self.action_threshold:
            # Only override if we aren't already deep diving into it
            if agent.current_action != "deep_dive" or perception.get("current_target") != highest_ph_node:
                # Influence emotions
                agent.emotions.curiosity = min(1.0, agent.emotions.curiosity + 0.1)
                agent.emotions.anxiety = min(1.0, agent.emotions.anxiety + 0.05) if max_ph > 7.0 else agent.emotions.anxiety
                
                agent.last_thought = f"Pheromone intensity ({max_ph:.1f}) detected on {highest_ph_node}. Collective intent confirms priority. Converging."
                
                return {
                    "suggest_action": "deep_dive",
                    "target": highest_ph_node,
                    "pheromone_intensity": max_ph
                }

        if has_deposited:
             agent.last_thought = f"Marking significant findings with digital pheromones for swarm awareness."

        return {}
