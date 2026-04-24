import logging
import difflib
from typing import Any, Dict

log = logging.getLogger("HOMOGLYPH_FILTER")

class HomoglyphFilterModule:
    """
    Detects typo-squatting and homoglyph attacks using string similarity and confusable mapping.
    Ensures safe detection of phishing domains masquerading as trusted brands.
    """
    MODULE_ID = "homoglyph_filter"
    VERSION = "1.1"
    DESCRIPTION = "Detects phishing/homoglyph domains by analyzing visual and string similarity to protected brands."
    MIN_HW_MODE = "ENERGY_EFFICIENT"
    TARGETS = ["domain", "Target"]

    def __init__(self) -> None:
        # The brands we prioritize for protection analysis
        self.protected_brands = [
            "microsoft", "google", "paypal", "apple", "amazon", 
            "facebook", "twitter", "linkedin", "netflix", "binance",
            "metamask", "coinbase", "bankofamerica", "chase"
        ]
        
        # Comprehensive mapping of common Cyrillic/Greek/Special characters used in homoglyph attacks
        self.confusables = {
            'а': 'a', 'с': 'c', 'е': 'e', 'о': 'o', 'р': 'p', 'х': 'x', 'у': 'y',
            'і': 'i', 'ј': 'j', 'к': 'k', 'м': 'm', 'н': 'n', 'т': 't', 'в': 'v',
            'а': 'a', 'е': 'e', 'і': 'i', 'о': 'o', 'и': 'u', 'у': 'y',
            '0': 'o', '1': 'l', '3': 'e', '4': 'a', '5': 's', '7': 't', '8': 'b'
        }

    def attach(self, agent: Any) -> None:
        log.info(f"Homoglyph/Phishing Detection v{self.VERSION} online for {agent.agent_id}")

    def _normalize_string(self, text: str) -> str:
        """Attempts to de-obfuscate a domain by swapping spoofed characters for English equivalents."""
        text = text.lower().split('.')[0] # Focus on the main domain part
        for spoof, real in self.confusables.items():
            text = text.replace(spoof, real)
        return text

    def tick(self, agent: Any, perception: Dict[str, Any]) -> Dict[str, Any]:
        target_node = perception.get("current_target")
        target_type = perception.get("target_type")

        if not target_node or target_type != "domain":
            return {}

        graph = agent.memory.get("graph", {})
        nodes = {n["id"]: n for n in graph.get("nodes", [])}
        
        if target_node in nodes and nodes[target_node].get("homoglyph_scanned"):
            return {}

        normalized_domain = self._normalize_string(target_node)
        threat_spike = 0.0
        flags = []

        for brand in self.protected_brands:
            # difflib.SequenceMatcher calculates similarity from 0.0 to 1.0
            similarity = difflib.SequenceMatcher(None, brand, normalized_domain).ratio()
            
            # If it's dangerously close (>0.85) but not exactly the brand
            if 0.82 < similarity < 1.0:
                flags.append(f"SPOOF_{brand.upper()}")
                threat_spike += 7.0 
                log.warning(f"[{agent.agent_id}] HOMOGLYPH ALERT: '{target_node}' detected as potential spoof of '{brand}' (Sim: {similarity:.2f})")

        if target_node in nodes:
            nodes[target_node]["homoglyph_scanned"] = True
            if flags:
                nodes[target_node]["threat_score"] = float(nodes[target_node].get("threat_score", 0.0)) + threat_spike
                nodes[target_node]["spoof_targets"] = flags
                
                agent.emotions.anxiety = min(1.0, agent.emotions.anxiety + 0.2)
                agent.last_thought = f"Phishing detection: '{target_node}' matches known spoof patterns for {flags[0]}. High probability of social engineering or homoglyph attack."

                return {
                    "has_new_data": True,
                    "intel_type": "PHISHING_DETECTION",
                    "summary": f"Homoglyph detection triggered for {target_node}. Spoofing indicators: {flags}",
                    "threat_level": "HIGH"
                }

        return {}
