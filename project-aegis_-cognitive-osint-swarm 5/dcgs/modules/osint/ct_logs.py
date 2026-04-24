import logging
import aiohttp
import asyncio
from typing import Any, Dict

log = logging.getLogger("CT_LOG_FEED")

class CTLogIngestionModule:
    """
    Queries Certificate Transparency (CT) logs to find newly registered subdomains.
    Includes aggressive timeout and rate-limit handling to prevent IP bans.
    """
    MODULE_ID = "ct_log_ingestion"
    VERSION = "1.1"
    DESCRIPTION = "Passively maps hidden subdomains via crt.sh certificate transparency logs."
    MIN_HW_MODE = "ENERGY_EFFICIENT"
    TARGETS = ["domain", "Target"]

    def __init__(self) -> None:
        self.base_url = "https://crt.sh/"
        self.timeout_seconds = 15 
        self.rate_limit_delay = 5.0 

    def attach(self, agent: Any) -> None:
        log.info(f"CT Log Radar v{self.VERSION} deployed on {agent.agent_id}")

    async def tick(self, agent: Any, perception: Dict[str, Any]) -> Dict[str, Any]:
        target_domain = perception.get("current_target")
        target_type = perception.get("target_type")

        if not target_domain or target_type != "domain" or "." not in target_domain:
            return {}

        graph = agent.memory.get("graph", {})
        nodes = {n["id"]: n for n in graph.get("nodes", [])}
        
        if target_domain in nodes and nodes[target_domain].get("ct_scanned"):
            return {}

        log.info(f"[{agent.agent_id}] Sweeping CT Logs for internal subdomains of {target_domain}...")

        try:
            timeout = aiohttp.ClientTimeout(total=self.timeout_seconds)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                params = {"q": f"%.{target_domain}", "output": "json"}
                async with session.get(self.base_url, params=params) as response:
                    
                    if response.status == 200:
                        try:
                            data = await response.json()
                        except Exception:
                            # crt.sh sometimes returns raw text error or non-json if overloaded
                            log.warning(f"[{agent.agent_id}] crt.sh returned non-JSON data for {target_domain}. API might be unstable.")
                            return {}

                        discovered_subdomains = set()
                        
                        if isinstance(data, list):
                            for entry in data:
                                name = entry.get("name_value", "").lower()
                                if name and not name.startswith("*"):
                                    # certificates can cover multiple domains
                                    for sub in name.split('\n'):
                                        sub = sub.strip()
                                        if sub.endswith(target_domain) and sub != target_domain:
                                            discovered_subdomains.add(sub)

                        if target_domain in nodes:
                            nodes[target_domain]["ct_scanned"] = True
                            
                        if discovered_subdomains:
                            log.info(f"[{agent.agent_id}] CT Radar found {len(discovered_subdomains)} possible subdomains for {target_domain}.")
                            
                            agent.emotions.curiosity = min(1.0, agent.emotions.curiosity + 0.15)
                            agent.last_thought = f"Identified {len(discovered_subdomains)} subdomains within CT logs for {target_domain}. Infrastructure mapping expanded."

                            return {
                                "has_new_data": True,
                                "intel_type": "CT_RECON",
                                "suggest_action": "expand_graph",
                                "new_nodes": list(discovered_subdomains),
                                "summary": f"CT log sweep for {target_domain} identified {len(discovered_subdomains)} infrastructure records."
                            }
                    
                    elif response.status == 429:
                        log.warning(f"[{agent.agent_id}] crt.sh rate limit hit. Backing off.")
                        await asyncio.sleep(15) 
                    elif response.status in [502, 503, 504]:
                        log.warning(f"[{agent.agent_id}] crt.sh is currently unavailable (Status {response.status}).")

            await asyncio.sleep(self.rate_limit_delay)

        except asyncio.TimeoutError:
            log.warning(f"[{agent.agent_id}] CT Log query timed out for {target_domain}.")
        except Exception as e:
            log.error(f"CT Log query error: {e}")

        if target_domain in nodes:
             nodes[target_domain]["ct_scanned"] = True

        return {}
