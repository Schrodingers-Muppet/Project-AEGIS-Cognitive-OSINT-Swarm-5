import logging
from typing import Any, Dict
import random

log = logging.getLogger("HONEYPOT_DETECT")

class HoneypotDetectionModule:
    """
    Cognitive module for identifying "Sticky" nodes or Deception Infrastructure.
    Analyzes fingerprinting results and graph topology to detect honeypots.
    """
    MODULE_ID = "honeypot_detection"
    VERSION = "1.0"
    DESCRIPTION = "Detects deception infrastructure and high-interaction honeypots."
    MIN_HW_MODE = "MID_RANGE_COGNITION"
    TARGETS = ["ip", "domain", "Target"]

    def __init__(self) -> None:
        # Common ports that are often "baited" on honeypots
        self.bait_ports = {"21", "22", "23", "3306", "3389", "5900", "8080"}
        self.honeypot_signatures = [
            "Cowrie", "Dionaea", "Conpot", "Glabra", "Honeytrap"
        ]

    def attach(self, agent: Any) -> None:
        log.info(f"Honeypot detection heuristics loaded into {agent.agent_id}")

    async def tick(self, agent: Any, perception: Dict[str, Any]) -> Dict[str, Any]:
        target = perception.get("current_target")
        if not target:
            return {}

        graph = agent.memory.get("graph", {})
        nodes = {n["id"]: n for n in graph.get("nodes", [])}
        
        if target not in nodes:
            return {}
            
        node = nodes[target]
        
        # Don't re-scan if already flagged
        if node.get("honeypot_checked"):
            return {}

        log.debug(f"[{agent.agent_id}] Running deception analysis on {target}...")

        deception_score = 0.0
        indicators = []

        # 1. Port Analysis (Multiple low-version bait ports is a red flag)
        exposed_ports = set(node.get("exposed_ports", []))
        matches = exposed_ports.intersection(self.bait_ports)
        if len(matches) >= 3:
            deception_score += 4.5
            indicators.append(f"HIGH_PORT_PARITY ({list(matches)})")

        # 2. Software/Banner Analysis (Look for honeypot names in software stack)
        software_stack = node.get("software_stack", [])
        for sw in software_stack:
            for sig in self.honeypot_signatures:
                if sig.lower() in sw.lower():
                    deception_score += 8.0
                    indicators.append(f"SIGNATURE_MATCH ({sig})")

        # 3. Traffic Density (Honeypots often have lonely nodes or low mass)
        mass = node.get("val", 0)
        # In this simulation, very high mass relative to few ports or vice versa
        if mass < 0.2 and len(exposed_ports) > 5:
            deception_score += 2.0
            indicators.append("ABNORMAL_DENSITY")

        # 4. Behavioral "Stickiness" (Simulated tracking)
        # If the target appears in multiple reputation feeds but with zero real payload
        if node.get("reputation_score", 0) > 4 and len(node.get("leaks", [])) == 0:
             deception_score += 1.5
             indicators.append("REPUTATION_SILENCE")

        # Update Node
        node["honeypot_checked"] = True
        if deception_score > 5.0:
            node["is_honeypot"] = True
            node["deception_score"] = deception_score
            node["honeypot_indicators"] = indicators
            # Deception reduces the "real" threat score but increases "trap" risk
            node["threat_score"] = max(node.get("threat_score", 0), 2.0) 
            
            log.warning(f"[{agent.agent_id}] TRAP DETECTED: {target} flagged as honeypot. Score: {deception_score:.1f}")
            
            agent.emotions.vigilance = min(1.0, agent.emotions.vigilance + 0.3)
            agent.last_thought = f"DANGER: {target} identified as deception infrastructure. Indicators: {indicators}. Recommending evasion protocol."

            return {
                "suggest_action": "standby",
                "intel_type": "DECEPTION_TRAP",
                "summary": f"Target {target} is a likely honeypot ({deception_score:.1f}). Evasion recommended.",
                "indicators": indicators
            }

        return {}
