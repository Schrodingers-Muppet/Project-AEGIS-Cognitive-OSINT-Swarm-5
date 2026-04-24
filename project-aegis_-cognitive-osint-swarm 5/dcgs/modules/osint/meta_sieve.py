import logging
import aiohttp
import re
import asyncio
from typing import Any, Dict

log = logging.getLogger("METADATA_FILTER")

class MetadataFilterModule:
    """
    Extracts embedded metadata from documents and images without downloading the entire file.
    Uses HTTP Range requests and binary regex for extreme efficiency.
    """
    MODULE_ID = "metadata_filter"
    VERSION = "1.1"
    DESCRIPTION = "Scrapes author, software, and timestamp metadata from file headers using Range requests."
    MIN_HW_MODE = "ENERGY_EFFICIENT"
    TARGETS = ["domain", "Target"]

    def __init__(self) -> None:
        # Regex to find standard PDF metadata tags in binary streams
        self.pdf_author_rx = re.compile(b'/Author\s*\((.*?)\)')
        self.pdf_creator_rx = re.compile(b'/Creator\s*\((.*?)\)')
        self.pdf_creation_date_rx = re.compile(b'/CreationDate\s*\((.*?)\)')
        # Simple JPEG comment/creator hunt
        self.jpeg_comment_rx = re.compile(b'\xFF\xFE(..)(.*)', re.DOTALL)

    def attach(self, agent: Any) -> None:
        log.info(f"Binary Metadata Sieve v{self.VERSION} attached to {agent.agent_id}")

    async def tick(self, agent: Any, perception: Dict[str, Any]) -> Dict[str, Any]:
        target_url = perception.get("current_target", "")
        
        # Only trigger if the target looks like a URL or file path we can parse
        if not (target_url.startswith("http") or "." in target_url):
            return {}
            
        ext_match = re.search(r'\.(pdf|jpg|jpeg|png)$', target_url.lower())
        if not ext_match:
            return {}

        graph = agent.memory.get("graph", {})
        nodes = {n["id"]: n for n in graph.get("nodes", [])}
        
        if target_url in nodes and nodes[target_url].get("metadata_scanned"):
            return {}

        log.info(f"[{agent.agent_id}] Fingerprinting metadata for {target_url}...")

        try:
            timeout = aiohttp.ClientTimeout(total=10)
            async with aiohttp.ClientSession(timeout=timeout) as session:
                # THE TRICK: Only ask for the first 8KB of the file to save bandwidth
                headers = {"Range": "bytes=0-8192", "User-Agent": "AEGIS-Swarm/1.0"}
                
                async with session.get(target_url, headers=headers) as response:
                    if response.status in (200, 206): # 206 is 'Partial Content'
                        raw_bytes = await response.read()
                        extracted_intel = {}

                        # PDF Metadata Extraction
                        if ".pdf" in target_url.lower():
                            author = self.pdf_author_rx.search(raw_bytes)
                            creator = self.pdf_creator_rx.search(raw_bytes)
                            date = self.pdf_creation_date_rx.search(raw_bytes)
                            
                            if author: extracted_intel["author"] = author.group(1).decode('utf-8', errors='ignore')
                            if creator: extracted_intel["software"] = creator.group(1).decode('utf-8', errors='ignore')
                            if date: extracted_intel["creation_date"] = date.group(1).decode('utf-8', errors='ignore')

                        # JPEG Comment Extraction (primitive)
                        if ".jpg" in target_url.lower() or ".jpeg" in target_url.lower():
                            comment = self.jpeg_comment_rx.search(raw_bytes)
                            if comment:
                                extracted_intel["comment"] = comment.group(2)[:64].decode('utf-8', errors='ignore')

                        if target_url in nodes:
                            nodes[target_url]["metadata_scanned"] = True
                            if extracted_intel:
                                log.warning(f"[{agent.agent_id}] OPSEC FAILURE: Metadata found in {target_url} -> {extracted_intel}")
                                nodes[target_url]["threat_score"] = float(nodes[target_url].get("threat_score", 0.0)) + 3.5
                                nodes[target_url]["metadata_leaks"] = list(extracted_intel.values())
                                nodes[target_url]["metadata_raw"] = extracted_intel
                                
                                agent.emotions.vigilance = min(1.0, agent.emotions.vigilance + 0.15)
                                agent.last_thought = f"Discovered metadata leaks for {target_url}. Author: {extracted_intel.get('author', 'Unknown')}. This could identify internal users."

                                return {
                                    "has_new_data": True,
                                    "intel_type": "METADATA_LEAK",
                                    "summary": f"Metadata extracted from {target_url}: {extracted_intel}",
                                    "leaks": extracted_intel
                                }

        except Exception as e:
            log.debug(f"Metadata filter error ({target_url}): {e}")

        # Mark as scanned even on failure
        if target_url in nodes:
            nodes[target_url]["metadata_scanned"] = True

        return {}
