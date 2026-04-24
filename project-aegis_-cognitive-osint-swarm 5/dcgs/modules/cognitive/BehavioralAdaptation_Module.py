import hashlib
import logging
import random
from collections import defaultdict
from typing import Any, Dict, Optional, Tuple

log = logging.getLogger("BEHAVIORAL_ADAPTATION")

class BehavioralAdaptation:
    MODULE_ID = "behavioral_adaptation"
    TARGETS   = ["*"]
    VERSION   = "1.0"

    def __init__(self):
        self._states = {}

    def attach(self, agent):
        self._states[agent.agent_id] = {
            "q_table": defaultdict(lambda: defaultdict(float)),
            "last_state": None,
            "last_action": None
        }
        log.info(f"Q-Learning Unit active for {agent.agent_id}")

    def tick(self, agent, perception):
        st = self._states.get(agent.agent_id)
        state_key = self._get_state_key(agent, perception)
        
        # Reward calculation: focus on discovery and threat detection
        reward = 0.0
        if perception.get("has_new_data"): reward += 1.0
        
        # High reward for identifying high-threat nodes
        nearby = perception.get("nearby_objects", [])
        max_threat = 0.0
        for obj, _ in nearby:
            t_score = obj.get("threat_score", 0)
            if t_score > max_threat: max_threat = t_score
            if t_score > 7: reward += 2.0
        
        if st["last_state"] and st["last_action"]:
            # Standard Q-Update with reward weighting
            old_q = st["q_table"][st["last_state"]][st["last_action"]]
            st["q_table"][st["last_state"]][st["last_action"]] = old_q + 0.2 * (reward - old_q)
            
        # Action choice (with exploration)
        if random.random() < 0.15: # Epsilon-greedy
            action = random.choice(["scan", "pivot", "deep_dive", "synthesize"])
        else:
            q_vals = st["q_table"][state_key]
            if not q_vals:
                action = "scan"
            else:
                action = max(q_vals, key=q_vals.get)
        
        st["last_state"] = state_key
        st["last_action"] = action
        
        return {"suggest_action": action}

    def _get_state_key(self, agent, p):
        # Discretize emotions to 0.1 resolution for more nuanced states
        emo = agent.emotions.as_dict()
        emo_state = tuple(round(v * 10) / 10 for v in emo.values())
        
        # Integrate max threat score from perception (discretized to integers 0-10)
        nearby = p.get("nearby_objects", [])
        max_threat = 0
        for obj, _ in nearby:
            t_score = int(obj.get("threat_score", 0))
            if t_score > max_threat: max_threat = t_score
            
        return (emo_state, max_threat)
