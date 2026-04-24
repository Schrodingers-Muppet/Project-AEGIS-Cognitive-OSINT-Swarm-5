import logging
import random

log = logging.getLogger("COLLAB_INTEL")

class CollaborativeIntelligenceModule:
    MODULE_ID = "collaborative_intelligence"
    VERSION = "1.0"
    DESCRIPTION = "Enables agents to share findings and coordinate deep dives into critical threats."
    TARGETS = ["*"]

    def __init__(self):
        self.coordinator_memory = {}

    def attach(self, agent):
        log.info(f"Collaborative Intelligence wired to {agent.agent_id}")

    async def tick(self, agent, perception):
        messages = perception.get("messages", [])
        suggested_action = None
        finding_shared = False

        # Process incoming messages
        for msg in messages:
            if msg["type"] == "THREAT_ALERT":
                target_node = msg["content"].get("node_id")
                threat_score = msg["content"].get("score", 0)
                
                log.info(f"[{agent.agent_id}] Received THREAT_ALERT from {msg['from']} regarding {target_node} (Score: {threat_score})")
                
                # Internalize the finding
                if "findings" not in agent.memory:
                    agent.memory["findings"] = []
                
                if target_node not in [f.get("id") for f in agent.memory["findings"]]:
                    agent.memory["findings"].append({"id": target_node, "score": threat_score, "reported_by": msg["from"]})
                
                # Act on the finding: Rex (Methodical) might pivot, Nova (Curious) might deep dive
                if agent.agent_id == "Nova":
                    agent.emotions.curiosity = min(1.0, agent.emotions.curiosity + 0.3)
                    agent.last_thought = f"Acknowledged threat {target_node} from {msg['from']}. Initiating deep dive."
                    suggested_action = "deep_dive"
                elif agent.agent_id == "Rex":
                    agent.emotions.anxiety = min(1.0, agent.emotions.anxiety + 0.1)
                    agent.last_thought = f"Received intel on {target_node}. Reprioritizing for strategic pivot."
                    suggested_action = "pivot"

        # Share new findings
        nearby = perception.get("nearby_objects", [])
        for obj, _ in nearby:
            t_score = obj.get("threat_score", 0)
            if t_score > 8.5:
                node_id = obj.get("id")
                
                # Only broadcast if we haven't shared thisRecently
                if self.coordinator_memory.get(node_id) != agent.agent_id:
                    log.info(f"[{agent.agent_id}] Broadcasting critical threat: {node_id} (Score: {t_score})")
                    agent.broadcast("THREAT_ALERT", {"node_id": node_id, "score": t_score})
                    self.coordinator_memory[node_id] = agent.agent_id
                    finding_shared = True
                    break # One broadcast per tick to avoid spam

        if suggested_action:
            return {"suggest_action": suggested_action, "coordinator": True}
        
        return {}
