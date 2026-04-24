import React, { useState, useEffect, useRef, useMemo } from 'react';
import ForceGraph3D from 'react-force-graph-3d';
import { GoogleGenAI } from "@google/genai";
import { 
  Zap, 
  Brain, 
  Target, 
  Database, 
  ShieldAlert, 
  Terminal, 
  Activity,
  Trash2,
  Play,
  Sparkles,
  Loader2,
  Share2,
  CircleDot
} from 'lucide-react';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Input } from '@/components/ui/input';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';
import { ScrollArea } from '@/components/ui/scroll-area';
import { 
  ResponsiveContainer, 
  AreaChart, 
  Area, 
  YAxis 
} from 'recharts';
import { useDebounce } from 'use-debounce';
import * as ReactWindow from 'react-window';
import { AgentDetailDialog } from './components/AgentDetailDialog';

export interface AgentTelemetry {
  emotions: {
    curiosity: number;
    happiness: number;
    boredom: number;
    social_need: number;
    anxiety: number;
  };
  thought: string;
  action: string;
  memory: {
    articles: any[];
    graph: any;
    beliefs: Record<string, any>;
    reward_total: number;
  };
}

interface GraphData {
  nodes: any[];
  links: any[];
}

import { TopNav } from './components/TopNav';
import { InstructionsDialog } from './components/InstructionsDialog';
import { ModuleUploadDialog } from './components/ModuleUploadDialog';
import { GeminiConfigDialog } from './components/GeminiConfigDialog';
import { TaskQueue } from './components/TaskQueue';
import { CommandPalette } from './components/CommandPalette';

interface Task {
  id: string;
  agent: string;
  description: string;
  status: 'pending' | 'in_progress' | 'completed' | 'failed';
  timestamp: number;
}

interface HistoryEntry {
  curiosity: number;
  anxiety: number;
  timestamp: string;
}

const List: any = (ReactWindow as any).FixedSizeList || 
             (ReactWindow as any).default?.FixedSizeList || 
             (typeof ReactWindow === 'function' ? ReactWindow : null) ||
             (({ children, itemCount, itemSize }: any) => {
               if (typeof children === 'function') {
                 return (
                   <div className="flex flex-col gap-2">
                     {Array.from({ length: itemCount || 0 }).map((_, index) => (
                       <React.Fragment key={index}>
                         {children({ index, style: {} })}
                       </React.Fragment>
                     ))}
                   </div>
                 );
               }
               return <div className="flex flex-col gap-2">{children}</div>;
             });

const ForceGraph: any = (ForceGraph3D as any).default || ForceGraph3D;

const AgentCard = React.memo(({ name, telemetry, history, onClick }: { name: string; telemetry: AgentTelemetry; history: HistoryEntry[]; onClick: () => void }) => {
  return (
    <Card className="bg-black/40 border-emerald-900/30 p-4 cursor-pointer hover:border-emerald-500 group transition-all" onClick={onClick}>
      <div className="flex justify-between items-start mb-2">
        <div>
          <div className="flex items-center gap-2 mb-1">
            <CardTitle className="text-sm text-emerald-400">{name.toUpperCase()} UNIT</CardTitle>
            {(telemetry.memory as any).findings?.length > 0 && (
              <Badge className="bg-amber-900/30 text-amber-400 border-amber-900/50 text-[7px] h-3 px-1">COORD</Badge>
            )}
          </div>
          <div className="flex gap-2 mt-1">
            <span className="text-[8px] text-emerald-700 font-bold uppercase tracking-widest">
              CUR: {(telemetry.emotions.curiosity * 100).toFixed(0)}%
            </span>
            <span className="text-[8px] text-red-900 font-bold uppercase tracking-widest">
              ANX: {(telemetry.emotions.anxiety * 100).toFixed(0)}%
            </span>
            <span className="text-[8px] text-emerald-400 font-bold ml-auto uppercase tracking-tighter">
              Yield: +{(telemetry.memory.reward_total || 0).toFixed(1)}
            </span>
          </div>
        </div>
        <div className="w-20 h-8 opacity-40 group-hover:opacity-100 transition-opacity">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={history}>
              <defs>
                <linearGradient id="colorCur" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#10b981" stopOpacity={0.8}/>
                  <stop offset="95%" stopColor="#10b981" stopOpacity={0}/>
                </linearGradient>
                <linearGradient id="colorAnx" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="5%" stopColor="#ef4444" stopOpacity={0.8}/>
                  <stop offset="95%" stopColor="#ef4444" stopOpacity={0}/>
                </linearGradient>
              </defs>
              <YAxis hide domain={[0, 1]} />
              <Area 
                type="monotone" 
                dataKey="curiosity" 
                stroke="#10b981" 
                fillOpacity={1} 
                fill="url(#colorCur)" 
                strokeWidth={1}
                isAnimationActive={false}
              />
              <Area 
                type="monotone" 
                dataKey="anxiety" 
                stroke="#ef4444" 
                fillOpacity={0.3} 
                fill="url(#colorAnx)" 
                strokeWidth={1}
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </div>
      <div className="text-[10px] text-emerald-800 italic line-clamp-2">"{telemetry.thought}"</div>
    </Card>
  );
});

export default function AEGISDashboard() {
  const [target, setTarget] = useState('');
  const [debouncedTarget] = useDebounce(target, 500);
  const [isOptimizing, setIsOptimizing] = useState(false);
  const [graphData, setGraphData] = useState<GraphData>({ nodes: [], links: [] });
  const [agents, setAgents] = useState<Record<string, AgentTelemetry>>({});
  const [agentHistory, setAgentHistory] = useState<Record<string, HistoryEntry[]>>({});
  const [modules, setModules] = useState<Record<string, any>>({});
  const [selectedAgent, setSelectedAgent] = useState<string | null>(null);
  const [uploadType, setUploadType] = useState<'osint' | 'cognitive' | null>(null);
  const [showInstructions, setShowInstructions] = useState(false);
  const [showConfig, setShowConfig] = useState(false);
  const [showPalette, setShowPalette] = useState(false);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [hwTelemetry, setHwTelemetry] = useState<{ cpu_usage: number; ram_usage: number } | null>(null);
  const [geminiKey, setGeminiKey] = useState<string>(() => localStorage.getItem('AEGIS_GEMINI_KEY') || '');
  const [isGathering, setIsGathering] = useState(false);
  const [logs, setLogs] = useState<string[]>([]);
  const [lastQuery, setLastQuery] = useState<string>('');
  const [assessment, setAssessment] = useState('');
  const [hwSpecs, setHwSpecs] = useState<any>(null);
  const fgRef = useRef<any>(null);

  const addLog = (msg: string) => {
    setLogs(prev => [`[${new Date().toLocaleTimeString()}] ${msg}`, ...prev].slice(0, 50));
  };

  const fetchModules = async () => {
    try {
      const res = await fetch('/api/modules');
      const data = await res.json();
      setModules(data);
    } catch {}
  };

  const optimizeQuery = async () => {
    if (!target || isOptimizing) return;
    
    const activeKey = geminiKey;
    if (!activeKey) {
      addLog("ERROR: Gemini API Key not configured. Check Deployment Ops.");
      setShowConfig(true);
      return;
    }

    setIsOptimizing(true);
    addLog("Optimizing query via Gemini Neural NLP...");
    try {
      const ai = new GoogleGenAI({ apiKey: activeKey });
      
      // Construct context from current graph and recent logs
      const nodeTypes = Array.from(new Set(graphData.nodes.map(n => n.group))).join(', ');
      const topNodes = graphData.nodes
        .sort((a, b) => (b.val || 0) - (a.val || 0))
        .slice(0, 5)
        .map(n => `${n.id} (${n.group})`)
        .join(', ');
      
      const contextPrompt = `
        Current Investigation State:
        - Last Optimized Query: "${lastQuery || 'None'}"
        - Discovered Entity Types: [${nodeTypes}]
        - High-Priority Nodes in Graph: [${topNodes}]
        - Recent Intelligence Logs: ${logs.slice(0, 3).join(' | ')}
        
        Task: Based on the current graph state and the user's new intent "${target}", generate a high-fidelity OSINT search query. 
        If the user provides a new specific target, optimize it. 
        If the user input is vague, use the current graph context to pivot or deep-dive into the most relevant entities found so far.
        Return ONLY the optimized query string.
      `;

      const response = await ai.models.generateContent({
        model: "gemini-3-flash-preview",
        contents: contextPrompt,
      });
      
      const optimized = response.text?.trim() || target;
      setTarget(optimized);
      setLastQuery(optimized);
      addLog(`Query Contextually Optimized: ${optimized}`);
    } catch (err) {
      addLog(`NLP Optimization Failed: ${err instanceof Error ? err.message : 'Unknown Error'}`);
    } finally {
      setIsOptimizing(false);
    }
  };

  useEffect(() => {
    fetchModules();
    
    // Background Telemetry Polling
    const pollTelemetry = async () => {
      try {
        const res = await fetch('/api/telemetry');
        if (!res.ok) return;
        const data = await res.json();
        if (!data) return;

        if (data.hardware) setHwTelemetry(data.hardware);
        
        // Update agents and track task progress
        if (data.agents) {
          setAgents(prev => {
            if (!prev) return prev;
            const next = { ...prev };
            Object.entries(data.agents).forEach(([aid, telemetry]: [string, any]) => {
              if (next[aid]) {
                next[aid] = {
                  ...next[aid],
                  emotions: telemetry.emotions || next[aid].emotions,
                  action: telemetry.action || next[aid].action,
                  thought: telemetry.thought || next[aid].thought
                };
              }
            });
            return next;
          });

          // Update task statuses based on agent state
          setTasks(prev => {
            if (!prev) return prev;
            return prev.map(task => {
              const agentState = data.agents[task.agent];
              if (!agentState) return task;

              // If agent is currently executing this directive
              const isWorkingOnIt = agentState.action === 'deep_dive' && (agentState.thought || '').toLowerCase().includes(task.description.substring(0, 15).toLowerCase());
              
              if (task.status === 'pending' && isWorkingOnIt) {
                return { ...task, status: 'in_progress' };
              }
              
              if (task.status === 'in_progress' && !isWorkingOnIt) {
                return { ...task, status: 'completed' };
              }

              return task;
            });
          });
        }
      } catch (e) {
        // Silent fail for telemetry
      }
    };

    const interval = setInterval(pollTelemetry, 3000);
    
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'k' && (e.ctrlKey || e.metaKey)) {
        e.preventDefault();
        setShowPalette(prev => !prev);
      }
    };
    
    window.addEventListener('keydown', handleKeyDown);
    return () => {
      clearInterval(interval);
      window.removeEventListener('keydown', handleKeyDown);
    };
  }, []);

  const handleSweep = async () => {
    if (!target) return;
    setIsGathering(true);
    addLog(`Deploying AEGIS Swarm [${hwSpecs?.utilization_mode || 'AUTODETECT'}]...`);
    try {
      const res = await fetch('/api/sweep', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: target, plugin_params: {} })
      });
      const data = await res.json();
      if (data.error) {
        addLog(`Error: ${data.error}`);
      } else {
        setGraphData(data.graph);
        setAgents(data.agents);
        
        // Update history
        setAgentHistory(prev => {
          const newHistory = { ...prev };
          Object.entries(data.agents as Record<string, AgentTelemetry>).forEach(([name, telemetry]) => {
            const entry: HistoryEntry = {
              curiosity: telemetry.emotions.curiosity,
              anxiety: telemetry.emotions.anxiety,
              timestamp: new Date().toLocaleTimeString()
            };
            newHistory[name] = [...(newHistory[name] || []), entry].slice(-20);
          });
          return newHistory;
        });

        setAssessment(data.assessment);
        setHwSpecs(data.hw_telemetry);
        addLog(`Intel gathered. Target surface expanded.`);
      }
    } catch {
      addLog("Swarm Communication Failure.");
    } finally {
      setIsGathering(false);
    }
  };

  const triggerWipe = async () => {
    if (confirm("CRITICAL: This will perform a secure overwrite of all operational ledgers. Proceed?")) {
      await fetch('/api/wipe', { method: 'POST' });
      setGraphData({ nodes: [], links: [] });
      setAgents({});
      setAssessment('');
      addLog("SECURE WIPE COMPLETE. SYSTEM PURGED.");
    }
  };

  const saveGeminiKey = (key: string) => {
    setGeminiKey(key);
    localStorage.setItem('AEGIS_GEMINI_KEY', key);
    addLog("Gemini Neural Engine key updated and authorized.");
  };

  const handleDispatchTask = async (agent: string, desc: string) => {
    const taskId = Math.random().toString(36).substring(7);
    setTasks(prev => [...prev, { 
      id: taskId, 
      agent, 
      description: desc, 
      status: 'pending',
      timestamp: Date.now()
    }]);
    
    try {
      const res = await fetch('/api/tasks', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ agent_id: agent, description: desc })
      });
      
      const data = await res.json();
      if (data.error) {
        addLog(`COMMAND REJECTED by ${agent}: ${data.error}`);
        setTasks(prev => prev.map(t => t.id === taskId ? { ...t, status: 'failed' } : t));
      } else {
        addLog(`Directive synchronized with ${agent.toUpperCase()} unit.`);
      }
    } catch (e) {
      addLog(`ERROR: Network rupture during dispatch to ${agent}.`);
      setTasks(prev => prev.map(t => t.id === taskId ? { ...t, status: 'failed' } : t));
    }
  };

  return (
    <div className="flex flex-col h-screen bg-neutral-950 text-emerald-500 font-mono overflow-hidden">
      <GeminiConfigDialog 
        isOpen={showConfig} 
        onClose={() => setShowConfig(false)} 
        apiKey={geminiKey} 
        onSave={saveGeminiKey} 
      />

      <CommandPalette 
        agents={agents ? Object.keys(agents) : []}
        isOpen={showPalette}
        onClose={() => setShowPalette(false)}
        onDispatch={handleDispatchTask}
      />
      <TopNav 
        modules={modules} 
        onUpload={(type) => setUploadType(type)} 
        onShowInstructions={() => setShowInstructions(true)} 
        onShowConfig={() => setShowConfig(true)}
        hwTelemetry={(hwTelemetry && typeof hwTelemetry === 'object') ? hwTelemetry : undefined}
      />

      <AgentDetailDialog 
        agentName={selectedAgent || ''} 
        telemetry={selectedAgent ? agents[selectedAgent] : null} 
        isOpen={!!selectedAgent} 
        onClose={() => setSelectedAgent(null)} 
      />

      <InstructionsDialog 
        isOpen={showInstructions} 
        onClose={() => setShowInstructions(false)} 
      />

      <ModuleUploadDialog 
        type={uploadType} 
        isOpen={!!uploadType} 
        onClose={() => setUploadType(null)} 
        onSuccess={fetchModules} 
      />
      
      <div className="flex flex-col md:flex-row flex-1 overflow-hidden">
        <aside className="w-full md:w-96 border-b md:border-b-0 md:border-r border-emerald-900/30 bg-neutral-950/50 backdrop-blur-md flex flex-col z-20 h-1/3 md:h-full transition-all duration-500 overflow-hidden">
        <div className="p-4 md:p-6 border-b border-emerald-900/30">
          <div className="flex items-center justify-between mb-4">
            <h1 className="text-xl font-bold text-emerald-400">PROJECT AEGIS</h1>
            {hwSpecs && (
              <Badge variant="outline" className="text-[9px] border-emerald-800 text-emerald-600">
                {hwSpecs.device_class === 'MOBILE/PIXEL' ? '📱 PIXEL-OPTIMIZED' : '💻 DESKTOP-POWER'}
              </Badge>
            )}
          </div>
          
          <div className="flex gap-2 mb-2">
            <Button 
              className="bg-emerald-950 border border-emerald-900/50 hover:bg-emerald-900 text-emerald-400 px-3" 
              onClick={optimizeQuery} 
              disabled={isOptimizing || !target || isGathering}
              title="Optimize Query with Gemini NLP"
            >
              {isOptimizing ? <Loader2 className="h-4 w-4 animate-spin" /> : <Sparkles className="h-4 w-4" />}
            </Button>
            <Input 
              placeholder="Target..." 
              className="bg-black border-emerald-900/50"
              value={target}
              onChange={(e) => setTarget(e.target.value)}
              onKeyDown={(e) => e.key === 'Enter' && handleSweep()}
            />
            <Button className="bg-emerald-600 hover:bg-emerald-400 text-black px-3" onClick={handleSweep} disabled={isGathering || isOptimizing}>
              <Play className="h-4 w-4" />
            </Button>
          </div>

          <div className="grid grid-cols-2 gap-2 mb-4">
            <div className="bg-emerald-950/20 border border-emerald-900/30 rounded px-2 py-1.5 flex items-center justify-between">
              <div className="flex items-center gap-1.5 overflow-hidden">
                <CircleDot className="h-3 w-3 text-emerald-500 shrink-0" />
                <span className="text-[10px] text-emerald-700 font-bold uppercase tracking-tighter truncate">Nodes</span>
              </div>
              <span className="text-[11px] font-mono text-emerald-400 font-bold ml-1">{graphData.nodes.length}</span>
            </div>
            <div className="bg-emerald-950/20 border border-emerald-900/30 rounded px-2 py-1.5 flex items-center justify-between">
              <div className="flex items-center gap-1.5 overflow-hidden">
                <Share2 className="h-3 w-3 text-emerald-500 shrink-0" />
                <span className="text-[10px] text-emerald-700 font-bold uppercase tracking-tighter truncate">Links</span>
              </div>
              <span className="text-[11px] font-mono text-emerald-400 font-bold ml-1">{graphData.links.length}</span>
            </div>
          </div>

          <TaskQueue 
            agents={agents ? Object.keys(agents) : []}
            tasks={tasks}
            onAddTask={handleDispatchTask}
            onRemoveTask={(id) => setTasks(prev => prev.filter(t => t.id !== id))}
          />

          {hwSpecs && (
            <div className="grid grid-cols-2 gap-2 mt-2">
              <div className="bg-black/40 border border-emerald-900/20 rounded p-1.5 flex items-center gap-2">
                <Brain className="h-3 w-3 text-emerald-700" />
                <span className="text-[9px] text-emerald-500">{hwSpecs.cpu_cores} CORES</span>
              </div>
              <div className="bg-black/40 border border-emerald-900/20 rounded p-1.5 flex items-center gap-2">
                <Activity className="h-3 w-3 text-emerald-700" />
                <span className="text-[9px] text-emerald-500 uppercase">{hwSpecs.arch}</span>
              </div>
            </div>
          )}
        </div>

        <ScrollArea className="flex-1 p-4 h-full">
          <div className="text-xs font-bold uppercase text-emerald-600 flex items-center gap-2 mb-4">
            <Target className="h-3 w-3" /> Swarm Telemetry
          </div>
          
          <div className="h-[300px]">
             {agents && Object.entries(agents).length > 0 ? (
               <List
                 height={300}
                 itemCount={Object.entries(agents).length}
                 itemSize={130}
                 width="100%"
               >
                 {({ index, style }) => {
                   const [name, data] = Object.entries(agents)[index];
                   return (
                     <div style={style} className="pr-4 pb-3">
                       <AgentCard 
                         name={name} 
                         telemetry={data} 
                         history={agentHistory[name] || []}
                         onClick={() => setSelectedAgent(name)} 
                       />
                     </div>
                   );
                 }}
               </List>
             ) : (
               <div className="text-[10px] text-emerald-900 italic p-4 border border-dashed border-emerald-900/20 rounded">
                 No operational units deployed.
               </div>
             )}
          </div>
          
          <div className="text-xs font-bold uppercase text-emerald-600 mt-6 mb-2">Operational Feed</div>
          <div className="h-32 bg-black/80 rounded border border-emerald-900/20 text-[10px] text-emerald-800 font-mono overflow-hidden">
            <List
              height={128}
              itemCount={logs.length}
              itemSize={16}
              width="100%"
            >
              {({ index, style }) => (
                <div style={style} className="px-2 whitespace-nowrap overflow-hidden text-ellipsis border-b border-emerald-950/20">
                  {logs[index]}
                </div>
              )}
            </List>
          </div>
        </ScrollArea>
        
        <div className="p-4 border-t border-emerald-900/30 flex gap-2">
          <Button variant="destructive" className="flex-1 text-[10px] h-8" onClick={triggerWipe}>SECURE WIPE</Button>
        </div>
      </aside>

      <main className="flex-1 bg-black relative">
        <ForceGraph
            ref={fgRef}
            graphData={graphData}
            backgroundColor="#000000"
            nodeColor={(node: any) => ({ source: '#e11d48', entity: '#3b82f6', ip: '#10b981', hash: '#8b5cf6', crypto: '#f59e0b', email: '#ec4899' }[node.group] || '#666')}
            nodeLabel={(node: any) => `
              <div style="padding: 12px; background: rgba(5, 5, 5, 0.98); border: 1px solid ${node.threat_score > 7 ? '#ef4444' : '#059669'}; border-radius: 8px; color: #d1d5db; font-family: 'JetBrains Mono', monospace; font-size: 11px; min-width: 180px; box-shadow: 0 10px 15px -3px rgba(0, 0, 0, 0.5);">
                <div style="font-weight: bold; border-bottom: 2px solid ${node.threat_score > 7 ? '#ef4444' : '#065f46'}; margin-bottom: 6px; color: #f3f4f6; display: flex; justify-content: space-between; align-items: center;">
                  <span>${node.id}</span>
                  <div style="display: flex; align-items: center; gap: 6px;">
                    ${node.threat_score > 8 ? '<span style="width: 6px; height: 6px; background: #ef4444; border-radius: 50%; box-shadow: 0 0 4px #ef4444; animation: pulse 1s infinite;"></span>' : ''}
                    <span style="background: ${node.threat_score > 7 ? '#ef4444' : '#059669'}; color: #fff; padding: 1px 6px; border-radius: 4px; font-size: 10px;">RL-${node.threat_score || 0}</span>
                  </div>
                </div>
                <div style="margin-bottom: 4px;">TYPE: <span style="color: #34d399;">${node.group?.toUpperCase()}</span></div>
                <div style="margin-bottom: 4px;">MASS: <span style="color: #34d399;">${(node.val || 0).toFixed(2)}</span></div>
                
                ${node.intel_correlation ? `
                  <div style="margin-top: 8px; padding-top: 8px; border-top: 1px solid #1f2937;">
                    <div style="color: #fbbf24; font-weight: bold; font-size: 10px; margin-bottom: 4px; letter-spacing: 0.05em;">EXTRACTED INTEL:</div>
                    ${node.intel_correlation.shodan_ports ? `<div style="color: #9ca3af;">• SHODAN: <span style="color: #60a5fa;">${node.intel_correlation.shodan_ports.length} PORTS OPEN</span></div>` : ''}
                    ${node.intel_correlation.vulnerabilities ? `<div style="color: #f87171;">• CVEs: ${node.intel_correlation.vulnerabilities.join(', ')}</div>` : ''}
                    ${node.intel_correlation.otx_pulses ? `<div style="color: #9ca3af;">• OTX: <span style="color: #fbbf24;">${node.intel_correlation.otx_pulses} SIGNATURES</span></div>` : ''}
                  </div>
                ` : ''}

                ${node.is_anomalous ? `
                  <div style="color:#ef4444; font-weight:bold; margin-top:8px; display: flex; items-center gap: 1; border: 1px solid #ef444422; padding: 4px; border-radius: 4px; background: #ef44440a;">
                    <span style="display:inline-block; width:8px; height:8px; background:#ef4444; border-radius:50%; margin-right:6px; margin-top:3px;"></span>
                    CORE ANOMALY DETECTED
                  </div>
                ` : '<div style="color:#059669; font-weight:bold; margin-top:8px;">STATUS: STABLE</div>'}
              </div>
            `}
            nodeVal={(node: any) => node.val || 1}
            nodeResolution={hwSpecs?.device_class === 'MOBILE/PIXEL' ? 6 : 16}
            linkColor={() => '#064e3b'}
            linkOpacity={0.2}
            cooldownTicks={100}
            warmupTicks={20}
            enablePointerInteraction={true}
          />
          <div className="absolute top-4 right-4 bg-neutral-900/80 p-3 rounded-lg border border-emerald-900/50 text-[10px]">
            <div className="text-emerald-400 font-bold mb-2">LEGEND</div>
            {[
              { label: 'Source', color: '#e11d48' },
              { label: 'Entity', color: '#3b82f6' },
              { label: 'IP', color: '#10b981' },
              { label: 'Hash', color: '#8b5cf6' },
              { label: 'Crypto', color: '#f59e0b' },
              { label: 'Email', color: '#ec4899' },
            ].map((item) => (
              <div key={item.label} className="flex items-center gap-2 mb-1">
                <div className="w-3 h-3 rounded-full" style={{ backgroundColor: item.color }} />
                <span className="uppercase text-emerald-200">{item.label}</span>
              </div>
            ))}
          </div>
      </main>
    </div>
  </div>
  );
}
