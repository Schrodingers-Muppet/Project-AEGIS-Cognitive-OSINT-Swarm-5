import sys
import logging
import os
import aiohttp
import re
from typing import List, Dict

log = logging.getLogger("SOTA_ANOMALY")

class SotaAnomalyModule:
    MODULE_ID = "sota_anomaly_scoring"
    VERSION = "2.2"
    DESCRIPTION = "Neural threat scoring and anomaly correlation with Shodan, OTX, and Censys."

    def __init__(self):
        self.keys = {
            "shodan": os.environ.get("SHODAN_API_KEY"),
            "otx": os.environ.get("OTX_API_KEY"),
            "censys": os.environ.get("CENSYS_TOKEN")
        }

    def attach(self, agent):
        log.info(f"Anomaly Engine with intelligence correlation wired to {agent.agent_id}")

    async def tick(self, agent, perception):
        graph = agent.memory.get("graph", {})
        if not graph: return {}

        nodes = graph.get("nodes", [])
        links = graph.get("links", [])
        
        # Build adjacency map for neighbor lookups
        adj = {n['id']: [] for n in nodes}
        for l in links:
            adj[l['source']].append(l['target'])
            adj[l['target']].append(l['source'])

        # First pass: Base threat score
        for node in nodes:
            val = node.get("val", 0)
            base_score = min(10.0, val * 1.5)
            group_weight = {"ip": 1.5, "crypto": 2.0, "entity": 1.0, "source": 0.5}
            node["threat_score"] = round(min(10.0, base_score * group_weight.get(node.get("group", ""), 1.0)), 2)
            node["is_anomalous"] = val > 5.0

        anomalies_detected = []

        async with aiohttp.ClientSession() as session:
            for node in nodes:
                # Interconnectedness scaling: Contagion from high-threat neighbors
                neighbors = adj.get(node['id'], [])
                if neighbors:
                    neighbor_threat = sum(next((n.get("threat_score", 0) for n in nodes if n['id'] == neighbor), 0) for neighbor in neighbors)
                    node["threat_score"] = round(min(10.0, node["threat_score"] + (neighbor_threat * 0.1)), 2)

                if node["is_anomalous"]:
                    # Intelligence Correlation
                    node_id = node.get("id", "")
                    intel_data = await self.correlate_intel(session, node_id, node.get("group", ""))
                    if intel_data:
                        node["intel_correlation"] = intel_data
                        # Boost threat score if CVEs or high reputation risk found
                        if "vulnerabilities" in intel_data or intel_data.get("reputation", 0) > 5:
                            node["threat_score"] = min(10.0, node["threat_score"] + 2.0)
                    
                    anomalies_detected.append(node_id)
        
        if anomalies_detected:
            log.info(f"Anomalies enriched: {', '.join(anomalies_detected)}")
        
        return {"anomalies_detected": len(anomalies_detected)}

    async def correlate_intel(self, session, target, group):
        intel = {}
        
        # IP Correlation (Shodan/Censys)
        if group == "ip":
            # Shodan
            if self.keys["shodan"]:
                try:
                    url = f"https://api.shodan.io/shodan/host/{target}?key={self.keys['shodan']}"
                    async with session.get(url, timeout=5) as r:
                        if r.status == 200:
                            data = await r.json()
                            intel["shodan_ports"] = data.get("ports", [])
                            intel["vulnerabilities"] = data.get("vulns", [])[:3]
                            intel["org"] = data.get("org")
                except: pass

        # Domain/IP Correlation (OTX)
        if group in ["ip", "source"]:
            if self.keys["otx"]:
                try:
                    otx_type = "IPv4" if group == "ip" else "domain"
                    url = f"https://otx.alienvault.com/api/v1/indicators/{otx_type}/{target}/general"
                    headers = {"X-OTX-API-KEY": self.keys["otx"]}
                    async with session.get(url, headers=headers, timeout=5) as r:
                        if r.status == 200:
                            data = await r.json()
                            intel["otx_pulses"] = data.get("pulse_info", {}).get("count", 0)
                            intel["reputation"] = data.get("reputation", 0)
                except: pass

        return intel if intel else None
