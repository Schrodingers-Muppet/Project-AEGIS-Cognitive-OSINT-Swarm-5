import logging
import json
import urllib.request
import urllib.parse
import asyncio
from typing import Any, Dict

log = logging.getLogger("LEAKIX_FEED")

try:
    import aiohttp
    HAS_AIOHTTP = True
except ImportError:
    HAS_AIOHTTP = False

class LeakIXModule:
    """
    Ingests live infrastructure data from LeakIX.
    Targets IPs and domains to find exposed databases, open panels, and leaked credentials.
    """
    MODULE_ID = "leakix_ingestion"
    VERSION = "1.2"
    DESCRIPTION = "Queries the LeakIX API to map exposed services and leaks on target infrastructure."
    MIN_HW_MODE = "ENERGY_EFFICIENT" 
    TARGETS = ["*"]

    def __init__(self) -> None:
        self.base_url = "https://leakix.net/api/public/host/"
        self.rate_limit_delay = 3.0 
        self._session = None # Lazy load session

    def attach(self, agent: Any) -> None:
        log.info(f"[{agent.agent_id}] LeakIX Capability v{self.VERSION} online.")

    async def _get_session(self):
        if HAS_AIOHTTP:
            if self._session is None or self._session.closed:
                self._session = aiohttp.ClientSession(headers={"Accept": "application/json", "User-Agent": f"AEGIS-Swarm/{self.VERSION}"})
            return self._session
        return None

    async def tick(self, agent: Any, perception: Dict[str, Any]) -> Dict[str, Any]:
        current_target = perception.get("current_target")
        target_type = perception.get("target_type")
        
        if not current_target:
            return {}

        # Scan if it's explicitly an IP or Domain, or if it looks like one
        is_infra = target_type in ["ip", "domain"]
        looks_like_infra = "." in current_target or ":" in current_target
        
        if not (is_infra or looks_like_infra):
            return {}

        graph = agent.memory.get("graph", {})
        nodes = {n["id"]: n for n in graph.get("nodes", [])}
        
        # Avoid duplicate work
        if current_target in nodes and nodes[current_target].get("leakix_scanned"):
            return {}

        log.info(f"[{agent.agent_id}] LeakIX: OSINT investigation started for {current_target}")

        try:
            url = f"{self.base_url}{current_target}"
            data = None

            if HAS_AIOHTTP:
                session = await self._get_session()
                async with session.get(url, timeout=10) as r:
                    if r.status == 200:
                        data = await r.json()
                    elif r.status == 429:
                        log.warning(f"[{agent.agent_id}] LeakIX: Rate limited (429). Backing off.")
                        await asyncio.sleep(10)
                        return {}
                    elif r.status == 404:
                        log.debug(f"[{agent.agent_id}] LeakIX: No host data for {current_target}")
                        if current_target in nodes: nodes[current_target]["leakix_scanned"] = True
                        return {}
            else:
                req = urllib.request.Request(url, headers={"Accept": "application/json"})
                with urllib.request.urlopen(req, timeout=8) as r:
                    data = json.loads(r.read().decode('utf-8'))

            if data:
                services = data.get("services", [])
                ports = []
                leaks = []
                software = []
                raw_dump = ""

                for s in services:
                    p = s.get("port")
                    ports.append(str(p))
                    
                    if s.get("software"):
                        software.append(f"{s.get('software')} {s.get('version', '')}".strip())

                    events = s.get("events", [])
                    if "leak" in events:
                        leaks.append(f"{s.get('plugin')} on {p}")
                        raw_dump += f"[!] LEAK FOUND: {s.get('plugin')} (Port {p}): {s.get('summary', 'No summary')}\n"

                # Update Graph Node
                if current_target in nodes:
                    node = nodes[current_target]
                    node["leakix_scanned"] = True
                    if ports: node["exposed_ports"] = list(set(ports))
                    if software: node["software_stack"] = list(set(software))
                    if leaks:
                        node["leaks"] = leaks
                        node["threat_score"] = node.get("threat_score", 0.0) + 7.5
                        log.error(f"[{agent.agent_id}] CRITICAL INTELLIGENCE: {len(leaks)} database/panel leaks found on {current_target}")
                    else:
                        log.info(f"[{agent.agent_id}] LeakIX: No active leaks detected on {current_target} ({len(ports)} ports open).")

                # Respectful delay
                await asyncio.sleep(self.rate_limit_delay)

                if raw_dump:
                    agent.emotions.curiosity = min(1.0, agent.emotions.curiosity + 0.3)
                    return {
                        "has_new_data": True,
                        "raw_content": raw_dump,
                        "intel_type": "LEAKIX_EXFIL",
                        "leaks_confirmed": leaks
                    }

        except Exception as e:
            log.debug(f"[{agent.agent_id}] LeakIX Skip ({current_target}): {str(e)}")

        return {}
