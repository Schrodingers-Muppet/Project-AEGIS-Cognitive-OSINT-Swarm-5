import logging
import random
import re
from typing import Any, Dict

log = logging.getLogger("REPUTATION_INTEL")

class DomainReputationModule:
    """
    Threat Intelligence (OSINT) Module.
    Assesses domain/IP reputation using heuristic risk patterns, local IOC cache,
    and simulated global threat intelligence (OTX, AbuseIPDB, MISP).
    """
    MODULE_ID = "domain_reputation"
    VERSION = "1.3"
    DESCRIPTION = "DNS/IP Reputation Engine. Correlates local IOCs with global threat feeds (OTX, MISP, AbuseIPDB)."
    MIN_HW_MODE = "LOW_MEMORY_COGNITION"
    TARGETS = ["ip", "domain", "Target"]

    def __init__(self) -> None:
        self.risk_threshold = 7.0
        # Common malicious indicators in domains
        self.malicious_keywords = [
            "login", "verify", "secure", "update", "banking", 
            "signin", "payout", "wallet", "binance", "metamask"
        ]
        
        # Simulated Local Cache of known Malicious IOCs (Indicators of Compromise)
        self.known_iocs = {
            "192.168.1.100": {"reason": "Known C2 Beacon", "type": "IP"},
            "malicious-site.xyz": {"reason": "Phishing Gateway", "type": "DOMAIN"},
            "cryptolock.net": {"reason": "Ransomware Payload Host", "type": "DOMAIN"},
            "8.8.8.8": {"reason": "Suspicious DNS Tunneling observed in swarm history", "type": "IP", "risk_mod": 2.0}
        }

    def attach(self, agent: Any) -> None:
        log.info(f"Reputation Scoring Engine v{self.VERSION} attached to {agent.agent_id}")

    def _calculate_heuristic_risk(self, target: str) -> float:
        risk = 0.0
        
        # 1. Keyword Squatting
        for kw in self.malicious_keywords:
            if kw in target.lower():
                risk += 3.5
        
        # 2. Entropy / Randomness (DGA check)
        if len(target) > 15 and len(set(target)) / len(target) > 0.6:
            risk += 2.0
            
        # 3. TLD Analysis
        high_risk_tlds = [".top", ".xyz", ".club", ".monster", ".pw", ".tk"]
        for tld in high_risk_tlds:
            if target.endswith(tld):
                risk += 2.5
                
        return min(10.0, risk)

    async def tick(self, agent: Any, perception: Dict[str, Any]) -> Dict[str, Any]:
        target = perception.get("current_target")
        t_type = perception.get("target_type")
        
        if not target or t_type not in ["ip", "domain", "Target"]:
            return {}

        graph = agent.memory.get("graph", {})
        nodes = {n["id"]: n for n in graph.get("nodes", [])}
        
        if target in nodes and nodes[target].get("reputation_scored"):
            return {}

        log.info(f"[{agent.agent_id}] Deep Intelligence Analysis for {target}...")

        reputation_tags = []
        score_boost = 0.0

        # 1. HEURISTIC ANALYSIS
        h_risk = self._calculate_heuristic_risk(target)
        if h_risk > 3.0: reputation_tags.append("SUSPICIOUS_HEURISTICS")
        if h_risk > 7.0: reputation_tags.append("CRITICAL_HEURISTICS")

        # 2. LOCAL IOC CACHE CORRELATION
        ioc_match = self.known_iocs.get(target)
        if ioc_match:
            log.warning(f"[{agent.agent_id}] IOC MATCH: {target} is a verified {ioc_match['reason']}")
            reputation_tags.append("IOC_VERIFIED")
            reputation_tags.append(f"SIG_{ioc_match['type']}")
            score_boost += ioc_match.get("risk_mod", 6.0)

        # 3. SIMULATED EXTERNAL THREAT FEEDS (OTX, AbuseIPDB, MISP)
        # We simulate hits based on target characteristics or randomness for demo consistency
        
        # AbuseIPDB Simulation (IP specific)
        if t_type == "ip" or (target[0].isdigit() if target else False):
            # If it's suspicious already, check AbuseIPDB
            if h_risk > 4.0 or ioc_match:
                 if random.random() > 0.3: # 70% chance of a hit in external feeds if suspicious
                    reputation_tags.append("ABUSE_IP_DB_MATCH")
                    score_boost += 2.5

        # MISP Threat Sharing Simulation
        if h_risk > 6.0 or ioc_match:
            if random.random() > 0.5:
                reputation_tags.append("MISP_INDICATOR")
                score_boost += 1.5

        # OTX Pulse Simulation
        intel_hit = False
        pulse_count = 0
        if h_risk > 5.0 or ioc_match:
            intel_hit = random.random() > 0.4
            pulse_count = random.randint(1, 15) if intel_hit else 0
            if intel_hit:
                reputation_tags.append("OTX_PULSE_MATCH")
                score_boost += 1.0

        # CALCULATE FINAL SCORE
        total_risk = min(10.0, h_risk + score_boost)

        # Update Node
        if target in nodes:
            node = nodes[target]
            node["reputation_scored"] = True
            node["reputation_score"] = total_risk
            node["threat_score"] = max(node.get("threat_score", 0.0), total_risk)
            node["reputation_tags"] = reputation_tags

            # Emotional Feed
            if total_risk > 6.0:
                agent.emotions.anxiety = min(1.0, agent.emotions.anxiety + 0.25)
                msg = f"Reputation score CRITICAL ({total_risk:.1f}) for {target}."
                if ioc_match: msg += f" Verified signature found: {ioc_match['reason']}."
                if pulse_count: msg += f" {pulse_count} OTX pulses detected."
                agent.last_thought = msg
            
            if total_risk > 4.0:
                 return {
                    "has_new_data": True,
                    "intel_type": "REPUTATION",
                    "summary": f"Target {target} flagged with score {total_risk:.1f}. Tags: {reputation_tags}",
                    "tags": reputation_tags,
                    "ioc_match": ioc_match is not None
                }

        return {}
