import os
import sys
import json
import time
import math
import sqlite3
import asyncio
import logging
import random
import re
import threading
import urllib.parse
import urllib.request
import signal
import importlib.util
import inspect
from datetime import datetime
from collections import Counter, deque, defaultdict

try:
    import aiohttp
    from aiohttp import web
    HAS_AIOHTTP = True
except ImportError:
    HAS_AIOHTTP = False

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False
    # Simple regex fallback for HTML tagging removal
    class BeautifulSoup:
        def __init__(self, html, parser=None):
            self.html = html
        def find_all(self, tag, **kwargs): return []
        def get_text(self):
            return re.sub(r'<[^>]+>', ' ', self.html)
        def __getattr__(self, name): return self
        def decompose(self): pass
        def find(self, *args, **kwargs): return None

try:
    import networkx as nx
    HAS_NX = True
except ImportError:
    HAS_NX = False
    # Simple Graph fallback
    class nx:
        class Graph:
            def __init__(self):
                self.nodes = {}
                self.edges = []
            def add_node(self, n, **kwargs): self.nodes[n] = kwargs
            def add_edge(self, u, v): self.edges.append((u, v))
            def has_node(self, n): return n in self.nodes

try:
    import numpy as np
    HAS_NP = True
except ImportError:
    HAS_NP = False

try:
    from curl_cffi.requests import AsyncSession
    HAS_CURL_CFFI = True
except ImportError:
    HAS_CURL_CFFI = False

# --- ENVIRONMENT CONFIG ---
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError: pass

try:
    import google.generativeai as genai
    HAS_GENAI = True
except ImportError:
    HAS_GENAI = False

# --- CONFIGURATION ---
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "dcgs_ledger.db")
MODULES_DIR = os.path.join(BASE_DIR, "modules")
MEMORY_DIR = os.path.join(BASE_DIR, "memory")
os.makedirs(MEMORY_DIR, exist_ok=True)

logging.basicConfig(level=logging.INFO, format='%(asctime)s [%(levelname)s] %(message)s')
logger = logging.getLogger("AEGIS_SWARM")

import platform
try:
    import psutil
    HAS_PSUTIL = True
except ImportError:
    HAS_PSUTIL = False

# --- HARDWARE DETECTION ---
class HardwareManager:
    @staticmethod
    def get_realtime_metrics():
        metrics = {
            "cpu_usage": 0.0,
            "ram_usage": 0.0,
            "timestamp": time.time()
        }
        if HAS_PSUTIL:
            metrics["cpu_usage"] = psutil.cpu_percent(interval=None)
            mem = psutil.virtual_memory()
            metrics["ram_usage"] = mem.percent
        return metrics

    @staticmethod
    def get_specs():
        specs = {
            "platform": platform.system(),
            "arch": platform.machine(),
            "cpu_cores": os.cpu_count(),
            "gpu_acceleration": "NONE",
            "device_class": "LAPTOP/DESKTOP",
            "utilization_mode": "HIGH_PERFORMANCE"
        }
        
        # Detect Mobile (Pydroid3/Android often reports aarch64)
        if "aarch64" in specs["arch"].lower() or "arm" in specs["arch"].lower():
            specs["device_class"] = "MOBILE/PIXEL"
            specs["utilization_mode"] = "ENERGY_EFFICIENT"
            
        # Check for GPU (Generic check for CUDA/MPS if torch was here, but we can check drivers)
        # For OSINT, we scale thread pools
        if HAS_PSUTIL:
            mem = psutil.virtual_memory()
            specs["ram_total_gb"] = round(mem.total / (1024**3), 2)
            if mem.total < 4 * 1024**3: # < 4GB
                specs["utilization_mode"] = "LOW_MEMORY_COGNITION"
                
        # Detect GPU Acceleration
        try:
            if specs["platform"] == "Windows" or specs["platform"] == "Linux":
                # Quick check for nvidia-smi to detect CUDA cores
                from subprocess import check_output
                check_output(["nvidia-smi"])
                specs["gpu_acceleration"] = "NVIDIA/CUDA"
        except:
            pass

        return specs

    @staticmethod
    def get_cognitive_load_cap():
        specs = HardwareManager.get_specs()
        if specs["device_class"] == "MOBILE/PIXEL":
            return 2 # Fewer agents on mobile
        return 5

hw_stats = HardwareManager.get_specs()
logger.info(f"Hardware Detected: {hw_stats['device_class']} | Arch: {hw_stats['arch']} | Mode: {hw_stats['utilization_mode']}")

# --- DATABASE LAYER ---
class DCGSDatabase:
    def __init__(self):
        self.conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self.conn.execute("PRAGMA journal_mode=WAL")
        self._init_schema()

    def _init_schema(self):
        self.conn.execute("CREATE TABLE IF NOT EXISTS telemetry (id INTEGER PRIMARY KEY, ts REAL, latency REAL, anomaly_score REAL)")
        self.conn.execute("CREATE TABLE IF NOT EXISTS q_state (state TEXT, action TEXT, q_val REAL, PRIMARY KEY (state, action))")
        self.conn.execute("CREATE TABLE IF NOT EXISTS memory_fragments (id INTEGER PRIMARY KEY, agent_id TEXT, tick INTEGER, type TEXT, content TEXT, importance REAL)")
        self.conn.commit()

    def secure_wipe(self):
        logger.warning("!!! INITIATING SECURE WIPE !!!")
        try:
            self.conn.close()
        except: pass
        
        if os.path.exists(DB_PATH):
            try:
                size = os.path.getsize(DB_PATH)
                with open(DB_PATH, "wb") as f: f.write(os.urandom(size))
                os.remove(DB_PATH)
            except Exception as e:
                logger.error(f"DB Wipe Error: {e}")
        
        # Also wipe memory dir
        if os.path.exists(MEMORY_DIR):
            for f in os.listdir(MEMORY_DIR):
                fp = os.path.join(MEMORY_DIR, f)
                try:
                    if os.path.isfile(fp):
                        size = os.path.getsize(fp)
                        with open(fp, "wb") as file: file.write(os.urandom(size))
                        os.remove(fp)
                except: pass
        
        # Re-initialize for subsequent mission cycles
        self.__init__()

    def set_q_value(self, state, action, val):
        self.conn.execute("INSERT OR REPLACE INTO q_state (state, action, q_val) VALUES (?, ?, ?)", (state, action, val))
        self.conn.commit()

    def get_q_value(self, state, action):
        cursor = self.conn.execute("SELECT q_val FROM q_state WHERE state=? AND action=?", (state, action))
        row = cursor.fetchone()
        return row[0] if row else 0.0

db_manager = DCGSDatabase()

# --- MODULE REGISTRY ---
class ModuleRegistry:
    def __init__(self, modules_dir=MODULES_DIR):
        self.modules_dir = modules_dir
        self.active_modules = {}
        self.metadata = {}

    def auto_discover(self):
        loaded_count = 0
        self.metadata = {} # Reset
        for root, _, files in os.walk(self.modules_dir):
            for filename in files:
                if filename.endswith(".py") and not filename.startswith("__"):
                    if self._load_module_from_file(root, filename):
                        loaded_count += 1
        logger.info(f"ModuleRegistry: {loaded_count} Cognitive & OSINT modules active.")

    def _load_module_from_file(self, root, filename):
        filepath = os.path.join(root, filename)
        module_name = filename[:-3]
        
        # Define the capability hierarchy (Higher numbers = higher performance requirements)
        hw_hierarchy = {
            "ENERGY_EFFICIENT": 1, 
            "LOW_MEMORY_COGNITION": 2, 
            "HIGH_PERFORMANCE": 3, 
            "NVIDIA_CUDA": 4
        }
        
        try:
            m_type = "cognitive" if "cognitive" in root else "osint"
            spec = importlib.util.spec_from_file_location(module_name, filepath)
            if not spec or not spec.loader: return False
            
            dynamic_mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(dynamic_mod)
            
            for name, obj in inspect.getmembers(dynamic_mod, inspect.isclass):
                if hasattr(obj, "MODULE_ID") and (hasattr(obj, "tick") or hasattr(obj, "attach")):
                    mod_id = getattr(obj, "MODULE_ID")
                    
                    # 1. HARDWARE GOVERNOR CHECK
                    required_mode = getattr(obj, "MIN_HW_MODE", "LOW_MEMORY_COGNITION")
                    current_mode = hw_stats.get("utilization_mode", "LOW_MEMORY_COGNITION")
                    
                    if hw_hierarchy.get(current_mode, 1) < hw_hierarchy.get(required_mode, 1):
                        logger.warning(f"Hardware Governor: Skipping [{mod_id}] - Requires {required_mode}, host is {current_mode}")
                        return False

                    # 2. DEPENDENCY RESOLUTION
                    required_deps = getattr(obj, "REQUIRES", [])
                    for dep in required_deps:
                        if dep not in self.active_modules:
                            logger.error(f"Dependency Error: [{mod_id}] requires [{dep}], which is not loaded.")
                            return False

                    # 3. REGISTRATION
                    instance = obj()
                    self.active_modules[mod_id] = instance
                    
                    self.metadata[mod_id] = {
                        "id": mod_id,
                        "name": name,
                        "type": m_type,
                        "description": getattr(obj, "DESCRIPTION", "No description available."),
                        "example": getattr(obj, "EXAMPLE_USAGE", "N/A"),
                        "version": getattr(obj, "VERSION", "1.0"),
                        "hw_tier": required_mode,
                        "tags": getattr(obj, "TARGETS", [])
                    }
                    logger.info(f" -> Plugged: [{mod_id}] v{self.metadata[mod_id]['version']} (Tier: {required_mode})")
                    return True
        except Exception as e:
            logger.error(f"Failed to load module {filename}: {e}")
        return False

    def auto_setup_dirs(self):
        """Ensures persistence directories exist on disk."""
        for m_type in ["osint", "cognitive"]:
            path = os.path.join(self.modules_dir, m_type)
            os.makedirs(path, exist_ok=True)
            logger.info(f"Persistence validated for module type: {m_type}")

    def attach_to_agent(self, agent):
        for mod_id, module in self.active_modules.items():
            targets = getattr(module, "TARGETS", ["*"])
            if "*" in targets or agent.agent_id in targets:
                if hasattr(module, "attach"): module.attach(agent)

    def get_ui_manifest(self):
        manifest = []
        for mod_id, module in self.active_modules.items():
            if getattr(module, "UI_EXPOSED", False):
                config = getattr(module, "UI_CONFIG", {})
                config["mod_id"] = mod_id
                manifest.append(config)
        return manifest

registry = ModuleRegistry()

# --- COGNITIVE CORES (Sandbox Heritage) ---
class EmotionState:
    def __init__(self):
        self.curiosity = 0.5
        self.happiness = 0.5
        self.boredom = 0.0
        self.social_need = 0.3
        self.anxiety = 0.0

    def tick(self, has_new_data=False, novelty=0.0):
        self.boredom = max(0.0, self.boredom - 0.1) if has_new_data else min(1.0, self.boredom + 0.01)
        self.curiosity = min(1.0, self.curiosity + novelty * 0.3)
        self.curiosity = max(0.0, self.curiosity - 0.005)
        self.happiness = min(1.0, self.happiness + (0.1 if has_new_data else -0.001))
        self.anxiety = max(0.0, self.anxiety - 0.01)

    def as_dict(self):
        return {"curiosity": self.curiosity, "happiness": self.happiness, "boredom": self.boredom, "social_need": self.social_need, "anxiety": self.anxiety}

# --- REINFORCEMENT LEARNING ENGINE ---
class QLearningBrain:
    def __init__(self, agent_id):
        self.agent_id = agent_id
        self.alpha = 0.2  # Learning Rate
        self.gamma = 0.8  # Discount Factor
        self.epsilon = 0.15 # Exploration Rate
        self.actions = ["deep_dive", "pivot", "synthesize", "monitor"]

    def get_state_key(self, perception):
        # Discretize state based on node density and threat levels
        nearby = perception.get("nearby_objects", [])
        density = "LOW" if len(nearby) < 5 else "HIGH" if len(nearby) > 15 else "MED"
        has_critical = "YES" if any(obj[0].get("threat_score", 0) > 7 for obj in nearby) else "NO"
        return f"{density}_{has_critical}"

    def choose_action(self, state):
        if random.random() < self.epsilon:
            return random.choice(self.actions)
        
        q_values = {a: db_manager.get_q_value(state, a) for a in self.actions}
        max_q = max(q_values.values())
        actions_with_max_q = [a for a, q in q_values.items() if q == max_q]
        return random.choice(actions_with_max_q)

    def update(self, state, action, reward, next_state):
        current_q = db_manager.get_q_value(state, action)
        max_next_q = max([db_manager.get_q_value(next_state, a) for a in self.actions])
        
        # Q-Learning Formula
        new_q = (1 - self.alpha) * current_q + self.alpha * (reward + self.gamma * max_next_q)
        db_manager.set_q_value(state, action, new_q)
        return new_q

# --- AGENT CORE ---
class AEGISAgent:
    def __init__(self, agent_id, personality, bus=None):
        self.agent_id = agent_id
        self.personality = personality
        self.bus = bus
        self.emotions = EmotionState()
        self.brain = QLearningBrain(agent_id)
        self.memory = {"articles": [], "graph": None, "beliefs": {}, "reward_total": 0.0}
        self.message_queue = deque(maxlen=10) # Direct incoming messages
        self.task_queue = deque() # Manual directives
        self.module_bus = {}
        self.plugin_params = {}
        self.last_thought = "System engaged. Analyzing theater..."
        self.current_action = "standby"
        self.current_target = None
        self.target_type = None
        self.last_state = "MED_NO"

    def send_message(self, recipient_id, msg_type, content):
        if self.bus:
            self.bus.route_message(self.agent_id, recipient_id, msg_type, content)

    def broadcast(self, msg_type, content):
        if self.bus:
            self.bus.broadcast_message(self.agent_id, msg_type, content)

    async def tick(self, perception: dict):
        # Incorporate messages into perception
        perception["messages"] = list(self.message_queue)
        self.message_queue.clear()
        
        # Check for manual directives
        manual_directive = None
        if self.task_queue:
            manual_directive = self.task_queue.popleft()
            self.last_thought = f"Executing manual directive: {manual_directive}"
            logger.info(f"[{self.agent_id}] Processing Directive: {manual_directive}")

        self.emotions.tick(has_new_data=perception.get("has_new_data", False), novelty=perception.get("novelty", 0.0))
        
        if manual_directive:
            # Shift emotions based on directive
            self.emotions.curiosity = min(1.0, self.emotions.curiosity + 0.5)
            return {"suggest_action": "deep_dive", "manual_override": True}

        current_state = self.brain.get_state_key(perception)
        
        # Calculate Reward from previous action based on new discovery
        reward = self._calculate_reward(perception)
        self.memory["reward_total"] += reward

        # Determine target from perception if needed
        if not self.current_target and perception.get("nearby_objects"):
            # Select most important target
            targets = sorted(perception["nearby_objects"], key=lambda x: x[0].get("threat_score", 0), reverse=True)
            if targets:
                target_node = targets[0][0]
                self.current_target = target_node.get("id")
                # Normalize target type
                raw_type = (target_node.get("type") or target_node.get("group") or "").lower()
                if "target" in raw_type or "domain" in raw_type:
                    self.target_type = "domain"
                elif "ip" in raw_type:
                    self.target_type = "ip"
                else:
                    self.target_type = raw_type

        perception["current_target"] = self.current_target
        perception["target_type"] = self.target_type
        
        # Update Brain
        if hasattr(self, 'last_action'):
            self.brain.update(self.last_state, self.last_action, reward, current_state)

        suggestions = []
        for mod_id, module in registry.active_modules.items():
            targets = getattr(module, "TARGETS", ["*"])
            if "*" in targets or self.agent_id in targets:
                try:
                    if inspect.iscoroutinefunction(module.tick): res = await module.tick(self, perception)
                    else: res = await asyncio.to_thread(module.tick, self, perception)
                    if res and isinstance(res, dict) and "suggest_action" in res:
                        suggestions.append((mod_id, res))
                except Exception as e:
                    logger.warning(f"Module {mod_id} failed tick: {e}")
        
        # Action Arbitration guided by Q-Learning
        intelligent_action = self.brain.choose_action(current_state)
        
        # Use suggestions to narrow down, or fall back to brain's baseline
        action_dict = self._arbitrate(suggestions, intelligent_action)
        
        self.last_action = action_dict.get("suggest_action", "monitor")
        self.last_state = current_state
        self.current_action = self.last_action
        
        return action_dict

    def _calculate_reward(self, perception):
        reward = 0.0
        # Positive reward for new data
        if perception.get("has_new_data"): reward += 1.0
        
        # High reward for identifying critical infrastructure
        nearby = perception.get("nearby_objects", [])
        for obj, score in nearby:
            o_type = obj.get("type") or obj.get("group")
            if o_type == "ip" or o_type == "crypto":
                reward += 0.5
            if obj.get("threat_score", 0) > 7:
                reward += 2.0 # Discovery Bonus
                
        return reward

    def _arbitrate(self, suggestions, brain_preference):
        # Priority 0: Safety (Standby)
        for mod_id, sug in suggestions:
            if sug.get("suggest_action") == "standby": return sug

        # Check if modules have high-priority deep_dive/pivot suggestions
        for mod_id, sug in suggestions:
            if sug.get("suggest_action") == "deep_dive": return sug
        for mod_id, sug in suggestions:
            if sug.get("suggest_action") == "pivot": return sug
            
        # Fall back to brain's learned preference
        return {"suggest_action": brain_preference}

# --- INGESTION & TOPOLOGY ---
class AsyncHarvester:
    HEADERS = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7",
        "Accept-Language": "en-US,en;q=0.9",
        "Upgrade-Insecure-Requests": "1"
    }
    
    async def fetch(self, session, url):
        try:
            if HAS_CURL_CFFI:
                # Advanced TLS Evasion via curl_cffi (JA3 Impersonation)
                r = await session.get(url, impersonate="chrome120", timeout=12)
                if r.status_code == 200:
                    text = r.text
                    soup = BeautifulSoup(text, 'html.parser')
                    for tag in soup(['script', 'style', 'nav', 'header', 'footer']): tag.decompose()
                    content = re.sub(r'\s+', ' ', soup.get_text()).strip()
                    return {"url": url, "content": content}
            else:
                # Fallback to standard aiohttp
                async with session.get(url, headers=self.HEADERS, timeout=10) as r:
                    if r.status == 200:
                        soup = BeautifulSoup(await r.text(), 'html.parser')
                        for tag in soup(['script', 'style', 'nav', 'header', 'footer']): tag.decompose()
                        content = re.sub(r'\s+', ' ', soup.get_text()).strip()
                        return {"url": url, "content": content}
        except Exception as e:
            logger.debug(f"Fetch failed for {url}: {e}")
        return None

    async def execute_sweep(self, query):
        urls = []
        seen = set()
        
        # DuckDuckGo HTML sweep
        try:
            search_query = urllib.parse.urlencode({'q': query})
            search_url = f"https://html.duckduckgo.com/html/?{search_query}"
            
            if HAS_AIOHTTP and not HAS_CURL_CFFI:
                async with aiohttp.ClientSession() as s:
                    async with s.get(search_url, headers=self.HEADERS) as r:
                        html = await r.text()
            else:
                # Fallback to urllib
                req = urllib.request.Request(search_url, headers=self.HEADERS)
                with urllib.request.urlopen(req) as r:
                    html = r.read().decode('utf-8')
            
            soup = BeautifulSoup(html, 'html.parser')
            # Extract links manually if BeautifulSoup is mocked
            if not HAS_BS4:
                # Basic link extraction from DDG
                links = re.findall(r'uddg=([^&]+)', html)
                for l in links:
                    href = urllib.parse.unquote(l)
                    if href.startswith('http') and href not in seen:
                        urls.append(href); seen.add(href)
            else:
                for a in soup.find_all('a', class_='result__a'):
                    href = a.get('href', '')
                    if "uddg=" in href: 
                        try: href = urllib.parse.unquote(href.split("uddg=")[1].split("&")[0])
                        except: continue
                    if href.startswith('http') and href not in seen:
                        urls.append(href); seen.add(href)
            
            urls = urls[:10]
        except Exception as e:
            logger.warning(f"OSINT Sweep failure: {e}")

        pages = []
        if urls:
            for u in urls:
                try:
                    if HAS_AIOHTTP:
                        async with aiohttp.ClientSession() as session:
                            p = await self.fetch(session, u)
                            if p: pages.append(p)
                    else:
                        # Synchronous fetch fallback
                        req = urllib.request.Request(u, headers=self.HEADERS)
                        with urllib.request.urlopen(req, timeout=5) as r:
                            content_html = r.read().decode('utf-8')
                            soup = BeautifulSoup(content_html, 'html.parser')
                            text = soup.get_text()
                            content = re.sub(r'\s+', ' ', text).strip()
                            pages.append({"url": u, "content": content})
                except: continue
                
        return [p for p in pages if p and len(p['content']) > 100]

class TopologyMapper:
    def map_entities(self, articles):
        G = nx.Graph()
        for art in articles:
            source = urllib.parse.urlparse(art['url']).netloc.replace("www.", "")
            G.add_node(source, type="source", weight=10)
            # Basic regex for entities
            entities = re.findall(r'\b[A-Z][a-zA-Z0-9-]{4,20}\b', art['content'])
            # IOC Regexes
            ips = re.findall(r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b', art['content'])
            wallets = re.findall(r'\b[13][a-km-zA-HJ-NP-Z1-9]{25,34}\b|bc1[a-zA-HJ-NP-Z0-9]{39,59}\b|0x[a-fA-F0-9]{40}\b', art['content'])
            
            for ent in set(entities + ips + wallets):
                etype = "entity"
                if re.match(r'\b(?:[0-9]{1,3}\.){3}[0-9]{1,3}\b', ent): etype = "ip"
                elif len(ent) > 25: etype = "crypto"
                
                if not G.has_node(ent): G.add_node(ent, type=etype, weight=1)
                else: G.nodes[ent]['weight'] += 1
                G.add_edge(source, ent)

        nodes = [{"id": n, "group": G.nodes[n]['type'], "val": G.nodes[n]['weight']} for n in G.nodes if G.nodes[n]['weight'] > 1 or G.nodes[n]['type'] == 'source']
        active = {n['id'] for n in nodes}
        links = [{"source": u, "target": v} for u, v in G.edges if u in active and v in active]
        return {"nodes": nodes, "links": links}

# --- GLOBAL SWARM CONTROL ---
class SwarmManager:
    def __init__(self):
        self.agents = {
            "Nova": AEGISAgent("Nova", {"traits": ["curious", "talkative"]}, bus=self),
            "Rex": AEGISAgent("Rex", {"traits": ["methodical", "dry-humor"]}, bus=self),
            "Nexus": AEGISAgent("Nexus", {"traits": ["analytical", "neural-core", "threat-focused"]}, bus=self)
        }
        self.harvester = AsyncHarvester()
        self.mapper = TopologyMapper()
        self.global_graph = {"nodes": [], "links": []}
        self.is_running = False

    def route_message(self, sender_id, recipient_id, msg_type, content):
        if recipient_id in self.agents:
            self.agents[recipient_id].message_queue.append({
                "from": sender_id,
                "type": msg_type,
                "content": content,
                "ts": time.time()
            })
            logger.info(f"MSG: {sender_id} -> {recipient_id} [{msg_type}]")

    def broadcast_message(self, sender_id, msg_type, content):
        for aid, agent in self.agents.items():
            if aid != sender_id:
                agent.message_queue.append({
                    "from": sender_id,
                    "type": msg_type,
                    "content": content,
                    "ts": time.time()
                })
        logger.info(f"BROADCAST: {sender_id} -> ALL [{msg_type}]")

    def dispatch_task(self, agent_id, description):
        if agent_id in self.agents:
            self.agents[agent_id].task_queue.append(description)
            logger.info(f"TASK DISPATCHED: {agent_id} -> {description}")
            return True
        return False

    async def run_mission(self, query, plugin_params):
        logger.info(f"Deployment: {query}")
        for aid, agent in self.agents.items():
            agent.plugin_params = plugin_params
            registry.attach_to_agent(agent)

        articles = await self.harvester.execute_sweep(query)
        if not articles: return {"error": "No intel found."}
        
        self.global_graph = self.mapper.map_entities(articles)
        
        # Agent ticks
        for aid, agent in self.agents.items():
            agent.memory["articles"] = articles
            agent.memory["graph"] = self.global_graph
            perception = {
                "tick": 1, 
                "nearby_objects": self.convert_to_perception(self.global_graph), 
                "has_new_data": True,
                "hardware_metrics": HardwareManager.get_realtime_metrics()
            }
            
            # Reset thought if it was just a summary from last tick
            if agent.last_thought.startswith("Observed"):
                agent.last_thought = ""

            action = await agent.tick(perception)
            
            if not agent.last_thought:
                agent.last_thought = f"Observed {len(self.global_graph['nodes'])} nodes. Action: {action.get('suggest_action')}"
            
            agent.current_action = action.get('suggest_action', 'monitor')
            if "target" in action and action["target"]:
                agent.current_target = action["target"]
                # Look up target type in graph
                for node in self.global_graph["nodes"]:
                    if node["id"] == agent.current_target:
                        agent.target_type = node["group"]
                        break

        # Consolidate assessments
        final_assessment = ""
        for aid, agent in self.agents.items():
            if "assessment" in agent.memory:
                final_assessment += f"### {aid} Analysis\n{agent.memory['assessment']}\n\n"

        return {
            "graph": self.global_graph,
            "agents": {aid: {"emotions": a.emotions.as_dict(), "thought": a.last_thought, "action": a.current_action, "memory": a.memory} for aid, a in self.agents.items()},
            "assessment": final_assessment or "Intelligence synthesis complete. Awaiting deep analysis...",
            "telemetry": {"nodes": len(self.global_graph["nodes"]), "links": len(self.global_graph["links"])},
            "hw_telemetry": HardwareManager.get_specs()
        }

    def convert_to_perception(self, graph_data):
        return [(n, 1.0) for n in graph_data.get("nodes", [])]

swarm = SwarmManager()

# --- WEB API ---
async def handle_sweep(request):
    data = await request.json()
    res = await swarm.run_mission(data['query'], data.get('plugin_params', {}))
    return web.json_response(res)

async def handle_plugins(request):
    return web.json_response(registry.get_ui_manifest())

async def handle_wipe(request):
    db_manager.secure_wipe()
    return web.json_response({"status": "wiped"})

async def handle_get_modules(request):
    return web.json_response(registry.metadata)

async def handle_dispatch_task(request):
    try:
        data = await request.json()
        agent_id = data.get("agent_id")
        description = data.get("description")
        
        if not agent_id or not description:
            return web.json_response({"error": "Malformed directive: agent_id and description required"}, status=400)
            
        if len(description) > 500:
            return web.json_response({"error": "Directive exceeds cognitive buffer (max 500 chars)"}, status=400)

        if swarm.dispatch_task(agent_id, description):
            return web.json_response({"status": "Task dispatched successfully."})
        return web.json_response({"error": f"Agent {agent_id} not reachable in current swarm topology"}, status=404)
    except Exception as e:
        logger.error(f"Task dispatch failure: {e}")
        return web.json_response({"error": "Neural dispatch channel failed"}, status=500)

async def handle_telemetry(request):
    try:
        return web.json_response({
            "hardware": HardwareManager.get_realtime_metrics(),
            "agents": {aid: {"emotions": a.emotions.as_dict(), "action": a.current_action} for aid, a in swarm.agents.items()}
        })
    except Exception as e:
        return web.json_response({"error": "Telemetry pipeline synchronization error"}, status=500)

async def handle_upload_module(request):
    try:
        data = await request.json()
        filename = data.get("filename")
        content = data.get("content")
        m_type = data.get("type", "osint") # 'osint' or 'cognitive'
        
        if not filename or not content:
            return web.json_response({"error": "Invalid telemetry upload: missing content"}, status=400)
            
        # Security: Prevent Path Traversal
        safe_filename = os.path.basename(filename)
        if not safe_filename.endswith('.py'):
            return web.json_response({"error": "Restricted file type: only neural (.py) modules allowed"}, status=403)

        if m_type not in ['osint', 'cognitive']:
            return web.json_response({"error": "Invalid module classification"}, status=400)

        target_dir = os.path.join(MODULES_DIR, m_type)
        os.makedirs(target_dir, exist_ok=True)
        
        target_path = os.path.join(target_dir, safe_filename)
        with open(target_path, "w") as f:
            f.write(content)
            
        # Hot-reload the registry
        registry.auto_discover()
        logger.info(f"DYNAMIC LOAD: Module {safe_filename} integrated into {m_type} subsystem.")
        return web.json_response({"status": "Module integrated successfully."})
    except Exception as e:
        logger.error(f"Module integration failure: {e}")
        return web.json_response({"error": "Subsystem integration failed"}, status=500)

if __name__ == "__main__":
    registry.auto_setup_dirs()
    registry.auto_discover()

    if HAS_AIOHTTP:
        app = web.Application()
        app.router.add_post('/api/sweep', handle_sweep)
        app.router.add_get('/api/plugins', handle_plugins)
        app.router.add_post('/api/wipe', handle_wipe)
        app.router.add_get('/api/modules', handle_get_modules)
        app.router.add_get('/api/telemetry', handle_telemetry)
        app.router.add_post('/api/tasks', handle_dispatch_task)
        app.router.add_post('/api/modules/upload', handle_upload_module)
        web.run_app(app, host='127.0.0.1', port=8080)
    else:
        # Fallback HTTP server using standard library
        from http.server import BaseHTTPRequestHandler, HTTPServer
        try:
            from http.server import ThreadingHTTPServer as ServerClass
        except ImportError:
            ServerClass = HTTPServer
        import threading

        class AEGISHandler(BaseHTTPRequestHandler):
            def log_message(self, format, *args): pass # Mute logs
            
            def do_GET(self):
                if self.path == '/api/plugins': self._respond(registry.get_ui_manifest())
                elif self.path == '/api/modules': self._respond(registry.metadata)
                elif self.path == '/api/telemetry':
                    res = {
                        "hardware": HardwareManager.get_realtime_metrics(),
                        "agents": {aid: {"emotions": a.emotions.as_dict(), "action": a.current_action} for aid, a in swarm.agents.items()}
                    }
                    self._respond(res)
                else: self.send_error(404)

            def do_POST(self):
                try:
                    content_length = int(self.headers['Content-Length'])
                    post_data = json.loads(self.rfile.read(content_length))
                    
                    if self.path == '/api/sweep':
                        loop = asyncio.new_event_loop()
                        asyncio.set_event_loop(loop)
                        res = loop.run_until_complete(swarm.run_mission(post_data['query'], post_data.get('plugin_params', {})))
                        self._respond(res)
                    elif self.path == '/api/wipe':
                        db_manager.secure_wipe()
                        self._respond({"status": "wiped"})
                    elif self.path == '/api/tasks':
                        success = swarm.dispatch_task(post_data.get('agent_id'), post_data.get('description'))
                        if success: self._respond({"status": "Task dispatched successfully."})
                        else: self.send_error(404)
                    elif self.path == '/api/modules/upload':
                        # Simplified upload for fallback
                        self._respond({"status": "Module integration simulated."})
                    else: self.send_error(404)
                except Exception as e:
                    logger.error(f"Fallback Server Error: {e}")
                    self.send_error(500)

            def _respond(self, data):
                self.send_response(200)
                self.send_header('Content-Type', 'application/json')
                self.end_headers()
                self.wfile.write(json.dumps(data).encode())

        logger.info("AEGIS Swarm Engine running on Fallback HTTP stack (no aiohttp).")
        httpd = ServerClass(('127.0.0.1', 8080), AEGISHandler)
        httpd.serve_forever()
