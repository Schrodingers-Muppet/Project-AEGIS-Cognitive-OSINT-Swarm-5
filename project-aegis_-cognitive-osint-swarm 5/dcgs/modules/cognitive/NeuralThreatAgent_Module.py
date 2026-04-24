import logging
import os
import json

try:
    import google.generativeai as genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

log = logging.getLogger("NEURAL_THREAT")

class NeuralThreatAgentModule:
    MODULE_ID = "neural_threat_analysis"
    VERSION = "1.0"
    DESCRIPTION = "Neural Core for real-time threat intelligence and vulnerability synthesis."
    TARGETS = ["Nexus"] # Specifically designed for the new Neural Threat Agent

    def __init__(self):
        self.api_key = os.environ.get("GEMINI_API_KEY")
        if HAS_GENAI and self.api_key:
            genai.configure(apiKey=self.api_key)
            self.model = genai.GenerativeModel('gemini-1.5-flash') # Using flash for speed in real-time assessment
        else:
            self.model = None

    def attach(self, agent):
        log.info(f"Neural Threat Matrix synchronized with {agent.agent_id}")

    async def tick(self, agent, perception):
        if not self.model:
            return {}

        graph = agent.memory.get("graph", {})
        if not graph or not graph.get("nodes"):
            return {}

        # Compile detailed summaries
        nodes_summary = [f"- {n['id']} ({n['group']}, mass: {n['val']})" for n in graph["nodes"]]
        links_summary = [f"- {l['source']} <--> {l['target']}" for l in graph.get("links", [])]

        prompt = f"""
        Role: AEGIS Neural Threat Intelligence Architect (nexus-unit)
        Objective: Perform high-fidelity relational analysis on a target's infrastructure topology.
        
        ### TOPOLOGY DATA
        NODES IDENTIFIED ({len(nodes_summary)}):
        {chr(10).join(nodes_summary[:100])}
        
        RELATIONAL EDGES ({len(links_summary)}):
        {chr(10).join(links_summary[:50])}
        
        ### ANALYSIS REQUIREMENTS
        1. Topological Fingerprinting: Analyze the linkage patterns. Identify high-mass 'hubs' that bridge disparate entity types (e.g., a central IP node connecting multiple Crypto Wallets and metadata).
        2. Relational Vulnerability: Detect hidden clusters where multiple sensitive nodes reside on shared infrastructure or subnet patterns.
        3. Pivotal IOCs: Determine which nodes are the most strategically valuable for the next phase of the investigation.
        4. Threat Indexing: Provide a 'Cognitive Threat Score' (0.0 to 1.0) and a tactical status (DORMANT, ESCALATING, ACTIVE).
        5. Swarm Directives: Generate 3 prioritized mission directives for the OSINT units (Nova/Rex).
        
        Format the output as a high-density Tactical Intelligence Briefing in Markdown.
        """

        try:
            # Execute generation
            response = self.model.generate_content(prompt)
            agent.memory["assessment"] = response.text
            return {"suggest_action": "synthesize", "assessment_generated": True}
        except Exception as e:
            log.error(f"Neural Threat Analysis failed: {e}")
            return {}
