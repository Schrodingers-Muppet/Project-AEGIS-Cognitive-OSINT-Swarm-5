import logging
import re
from typing import Any, Dict

log = logging.getLogger("POLICY_DIVERGENCE")

class PolicyDivergenceModule:
    """
    Causal Multi-Agent Decision Framework (C-MADF).
    Calculates divergence between neural curiosity and heuristic safety.
    
    IMPROVEMENTS:
    - Added 'Spectral ID Analysis' to detect algorithmically generated names/hashes.
    - Integrated with 'pheromone' sensing to detect pheromone poisoning (traps).
    - Emotional feedback loop: spikes anxiety and resets curiosity.
    """
    MODULE_ID = "policy_divergence_governor"
    VERSION = "1.6"
    DESCRIPTION = "Mathematical safety net detecting adversarial OSINT traps. Protects agent Q-Learning from poisoning."
    EXAMPLE_USAGE = "Blocks investigation of synthetic botnet honeypots before the agent gets entangled."
    TARGETS = ["*"]

    def __init__(self) -> None:
        self.divergence_threshold = 0.55
        self.tarpit_penalty = -7.5 # More aggressive training signal

    def attach(self, agent: Any) -> None:
        log.info(f"Policy Divergence Governor (C-MADF) online for {agent.agent_id}")

    def is_spectral_anomaly(self, node_id: str) -> bool:
        # Detect typical DGA (Domain Generation Algorithm) or random hash patterns 
        # that look like botnet nodes.
        if not node_id: return False
        
        # High entropy strings (lots of mixed case + numbers without vowels)
        vowel_count = len(re.findall(r'[aeiouAEIOU]', node_id))
        digit_count = len(re.findall(r'[0-9]', node_id))
        
        # If ID is long, has no vowels, and lots of digits, it's likely synthetic
        if len(node_id) > 12 and vowel_count == 0 and digit_count > 4:
            return True
            
        # Detect repeating patterns or low-char-variance strings
        if len(set(node_id)) / len(node_id) < 0.3 and len(node_id) > 8:
            return True
            
        return False

    def tick(self, agent: Any, perception: Dict[str, Any]) -> Dict[str, Any]:
        graph = agent.memory.get("graph", {})
        if not graph: return {}

        nearby = perception.get("nearby_objects", [])
        
        for obj, _ in nearby:
            node_id = obj.get("id", "")
            
            # 1. EVALUATE PRIMARY POLICY (Neural Curiosity)
            curiosity = agent.emotions.curiosity
            
            # 2. EVALUATE SAFETY HEURISTICS
            is_bot = obj.get("is_automated", False)
            is_fake = obj.get("is_synthetic", False)
            is_spectral = self.is_spectral_anomaly(node_id)
            
            # High pheromone can be a signal, but TOO high on a weird node is a trap.
            pheromone = obj.get("pheromone", 0.0)
            
            # Safety heuristic: if node looks synthetic or bot-like, safety utility is low.
            safety_utility = 1.0
            if is_bot or is_fake or is_spectral:
                safety_utility = 0.1
                
            # If pheromones are huge but node is spectral, it's a pheromone trap.
            if pheromone > 8.0 and is_spectral:
                safety_utility = 0.05

            # 3. CALCULATE MAGNITUDE OF DIVERGENCE
            divergence = abs(curiosity - safety_utility)

            # 4. TRIGGER TARPIT / INTERVENTION
            if divergence >= self.divergence_threshold and safety_utility < 0.3:
                log.warning(f"SECURITY INTERVENTION: High policy divergence ({divergence:.2f}) for node {node_id}")
                
                # Punish the brain (RL Signal)
                current_reward = agent.memory.get("reward_total", 0.0)
                agent.memory["reward_total"] = current_reward + self.tarpit_penalty
                
                # Emotional response
                agent.emotions.anxiety = 1.0
                agent.emotions.curiosity = 0.1
                
                agent.last_thought = f"DIVERGENCE ALERT ({divergence:.2f}). Node {node_id} shows synthetic/DGA markers. Aborting investigation to prevent bot-trap entanglement."
                
                return {
                    "suggest_action": "standby",
                    "tarpit_intervention": True,
                    "target": node_id,
                    "divergence_score": divergence
                }

        return {}
