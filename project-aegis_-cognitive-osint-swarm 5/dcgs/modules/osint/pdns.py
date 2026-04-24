import logging
import aiohttp
import asyncio
import json
from typing import Any, Dict

log = logging.getLogger("PASSIVE_DNS")

class PassiveDNSIngestionModule:
    """
    Queries historical DNS records to find origin IPs behind Cloudflare or WAFs.
    Implements strict rate-limit handling for the HackerTarget free tier.
    """
    MODULE_ID = "passive_dns_ingestion"
    VERSION = "1.1"
    DESCRIPTION = "Bypasses current DNS to find historical 'ghost' IPs via HackerTarget."
    MIN_HW_MODE = "ENERGY_EFFICIENT"
    TARGETS = ["domain", "Target"]

    def __init__(self) -> None:
        self.base_url = "https://api.hackertarget.com/hostsearch/?q="
        self.rate_limit_delay = 3.0
        self._disabled = False

    def attach(self, agent: Any) -> None:
        log.info(f"Passive DNS Ghost tracking v{self.VERSION} activated for {agent.agent_id}")

    async def tick(self, agent: Any, perception: Dict[str, Any]) -> Dict[str, Any]:
        if self._disabled:
            return {}

        target_domain = perception.get("current_target")
        target_type = perception.get("target_type")

        # Basic validation for domain
        if not target_domain or target_type != "domain":
            return {}

        if "." not in target_domain:
            return {}

        graph = agent.memory.get("graph", {})
        nodes = {n["id"]: n for n in graph.get("nodes", [])}
        
        if target_domain in nodes and nodes[target_domain].get("pdns_scanned"):
            return {}

        log.info(f"[{agent.agent_id}] Querying Passive DNS for historical IPs of {target_domain}...")

        try:
            timeout = aiohttp.ClientTimeout(total=15)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                async with session.get(f"{self.base_url}{target_domain}") as response:
                    
                    if response.status == 200:
                        raw_text = await response.text()
                        
                        # HackerTarget returns "error request blocked" or "API count exceeded"
                        if "error" in raw_text.lower() or "exceeded" in raw_text.lower():
                            log.warning(f"[{agent.agent_id}] HackerTarget free quota exhausted or blocked. Disabling Passive DNS module.")
                            self._disabled = True
                            return {}

                        discovered_ips = set()
                        # Parse the CSV return (format: subdomain.domain.com,192.168.1.1)
                        for line in raw_text.splitlines():
                            parts = line.split(',')
                            if len(parts) == 2:
                                ip_address = parts[1].strip()
                                # Basic IP validation
                                if ip_address and "." in ip_address:
                                    discovered_ips.add(ip_address)

                        if target_domain in nodes:
                            nodes[target_domain]["pdns_scanned"] = True
                        
                        if discovered_ips:
                            log.info(f"[{agent.agent_id}] Found {len(discovered_ips)} historical IP ghosts for {target_domain}.")
                            
                            # Emotional response: Success in uncovering hidden data
                            agent.emotions.curiosity = min(1.0, agent.emotions.curiosity + 0.1)
                            agent.last_thought = f"Passive DNS analysis of {target_domain} revealed {len(discovered_ips)} distinct historical IP records. Potential origin IPs detected."

                            return {
                                "has_new_data": True,
                                "intel_type": "PASSIVE_DNS",
                                "suggest_action": "expand_graph",
                                "new_nodes": list(discovered_ips),
                                "summary": f"Historical DNS resolution for {target_domain} returned {len(discovered_ips)} IPs."
                            }
                            
                    elif response.status == 429:
                        log.warning(f"[{agent.agent_id}] Passive DNS rate limited (429).")
                        await asyncio.sleep(10)

            await asyncio.sleep(self.rate_limit_delay)

        except asyncio.TimeoutError:
            log.warning(f"[{agent.agent_id}] Passive DNS query timed out.")
        except Exception as e:
            log.error(f"Passive DNS query failed: {e}")

        # Mark as scanned even on some errors to prevent retry loops
        if target_domain in nodes:
             nodes[target_domain]["pdns_scanned"] = True

        return {}
