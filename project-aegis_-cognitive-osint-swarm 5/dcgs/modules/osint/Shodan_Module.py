import os
import logging
import aiohttp

log = logging.getLogger("SHODAN_FEED")

class ShodanModule:
    MODULE_ID = "shodan_intelligence"
    VERSION = "1.0"
    DESCRIPTION = "Direct Shodan integration for device discovery, banner grabbing, and vulnerability correlation."
    EXAMPLE_USAGE = "shodan:8.8.8.8 or automatic pivot on identified IP nodes."

    def __init__(self):
        self.api_key = os.environ.get("SHODAN_API_KEY")

    def attach(self, agent):
        log.info(f"Shodan Engine linked to intelligence swarm.")

    async def tick(self, agent, perception):
        # Background passive discovery
        return {}

    async def query(self, target):
        if not self.api_key:
            return {"error": "SHODAN_API_KEY missing"}
        async with aiohttp.ClientSession() as session:
            url = f"https://api.shodan.io/shodan/host/{target}?key={self.api_key}"
            async with session.get(url) as resp:
                if resp.status == 200:
                    return await resp.json()
                return {"status": resp.status}
