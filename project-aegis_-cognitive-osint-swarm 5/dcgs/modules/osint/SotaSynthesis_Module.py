import sys
import os
import logging
import asyncio
import aiohttp
import json

log = logging.getLogger("SOTA_SYNTHESIS")

class SotaSynthesisModule:
    MODULE_ID = "sota_synthesis_upgrade"
    VERSION = "2.5"
    DESCRIPTION = "Human-readable intelligence synthesis engine. Utilizes LLM reasoning to identify strategic patterns across the topology graph."
    EXAMPLE_USAGE = "Generates the 'Intelligence Briefing' panel content seen in the Command Center."

    def attach(self, agent):
        log.info(f"Cognitive Synthesis Upgraded for {agent.agent_id}")

    async def tick(self, agent, perception):
        # Trigger assessment if we have enough nodes and curiosity is low
        if len(agent.memory.get("graph", {}).get("nodes", [])) > 15:
            # We monkey-patch the assessment into the agent memory for the GUI to pick up
            if not hasattr(agent, "awaiting_assessment"):
                agent.awaiting_assessment = True
                asyncio.create_task(self.generate_assessment(agent))
        return {}

    async def generate_assessment(self, agent):
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            agent.memory["assessment"] = "Synthesis Engine Offline: Missing GEMINI_API_KEY."
            return

        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={api_key}"
        
        payload = {
            "contents": [{
                "parts": [{
                    "text": f"Analyze this OSINT topology: {json.dumps(agent.memory['graph']['nodes'][:30])}. Provide a strategic tactical briefing."
                }]
            }]
        }

        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=payload, timeout=60) as response:
                    if response.status == 200:
                        res_json = await response.json()
                        agent.memory["assessment"] = res_json['candidates'][0]['content']['parts'][0]['text']
                    else:
                        agent.memory["assessment"] = f"Synthesis Error: {response.status}"
        except Exception as e:
            agent.memory["assessment"] = f"Synthesis Failed: {e}"
        finally:
            delattr(agent, "awaiting_assessment")
