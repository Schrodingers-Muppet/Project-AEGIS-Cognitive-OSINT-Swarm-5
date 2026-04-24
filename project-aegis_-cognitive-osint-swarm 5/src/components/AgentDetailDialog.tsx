import React from 'react';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { ScrollArea } from "@/components/ui/scroll-area";
import ReactMarkdown from 'react-markdown';
import { AgentTelemetry } from '../App';
import { cn } from "@/lib/utils";
import { Database } from 'lucide-react';

interface Props {
  agentName: string;
  telemetry: AgentTelemetry | null;
  isOpen: boolean;
  onClose: () => void;
}

export const AgentDetailDialog = React.memo(({ agentName, telemetry, isOpen, onClose }: Props) => {
  if (!telemetry) return null;

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-2xl bg-neutral-950 border-emerald-900 text-emerald-100">
        <DialogHeader>
          <DialogTitle className="text-xl text-emerald-400 font-bold uppercase tracking-wider">
            {agentName.toUpperCase()} // DIAGNOSTICS
          </DialogTitle>
        </DialogHeader>

        <div className="grid grid-cols-2 gap-4 h-[500px]">
          <ScrollArea className="border border-emerald-900/30 rounded-lg p-4 bg-black/50">
            <h4 className="font-bold text-xs uppercase text-emerald-600 mb-2">Internal Thought</h4>
            <div className="text-sm italic text-emerald-200">"{telemetry.thought}"</div>
            
            <h4 className="font-bold text-xs uppercase text-emerald-600 mt-6 mb-4">Emotional Telemetry</h4>
            <div className="space-y-4">
              {Object.entries(telemetry.emotions).map(([key, val]) => (
                <div key={key} className="space-y-1.5">
                  <div className="flex justify-between text-[9px] uppercase tracking-tighter">
                    <span className="text-emerald-400/70">{key.replace('_', ' ')}</span>
                    <span className="text-emerald-400">{(val * 100).toFixed(1)}%</span>
                  </div>
                  <div className="w-full h-1 bg-emerald-950 rounded-full overflow-hidden border border-emerald-900/10">
                    <div 
                      className={cn(
                        "h-full transition-all duration-1000",
                        key === 'anxiety' ? 'bg-red-500' : 
                        key === 'boredom' ? 'bg-amber-500' : 'bg-emerald-500'
                      )}
                      style={{ width: `${val * 100}%` }}
                    />
                  </div>
                </div>
              ))}
            </div>
          </ScrollArea>

          <ScrollArea className="border border-emerald-900/30 rounded-lg p-4 bg-black/50">
            <h4 className="font-bold text-xs uppercase text-emerald-600 mb-2">Memory: Beliefs</h4>
            <div className="text-xs text-emerald-200 space-y-1">
              {Object.entries(telemetry.memory.beliefs).map(([k, v]) => (
                <div key={k}>{k}: {v}</div>
              ))}
            </div>
            
            <h4 className="font-bold text-xs uppercase text-emerald-600 mt-6 mb-2">Recent Gathered Intel</h4>
            <div className="text-xs text-emerald-200">
                {telemetry.memory.articles.length} total articles gathered.
            </div>

            {(telemetry.memory as any).findings?.length > 0 && (
              <>
                <h4 className="font-bold text-xs uppercase text-amber-600 mt-6 mb-2 flex items-center gap-2">
                  <div className="w-1.5 h-1.5 rounded-full bg-amber-500 animate-pulse" />
                  Coordinated Swarm Intel
                </h4>
                <div className="space-y-2">
                  {(telemetry.memory as any).findings.map((f: any, i: number) => (
                    <div key={i} className="text-[10px] bg-amber-900/10 border border-amber-900/20 p-2 rounded">
                      <div className="text-amber-500 font-bold uppercase tracking-tighter">THREAT ALERT: {f.id}</div>
                      <div className="text-amber-100/60 mt-1">Source: {f.reported_by} Unit</div>
                      <div className="text-amber-300 font-mono mt-1">RL-SCORE: {f.score}</div>
                    </div>
                  ))}
                </div>
              </>
            )}

            {/* AUTODETECTED CAPABILITIES FROM MODULES */}
            {(() => {
              const graph = telemetry.memory.graph || { nodes: [] };
              const findings: any[] = [];
              
              // Search for dynamic metadata in graph nodes related to recent agent activity
              graph.nodes.forEach((node: any) => {
                if (node.exposed_ports) {
                  findings.push({ type: 'INFRA', label: 'Exposed Ports', value: node.exposed_ports.join(', '), target: node.id });
                }
                if (node.leaks) {
                    findings.push({ type: 'EXFIL', label: 'Leak Confirmation', value: node.leaks.join(', '), target: node.id });
                }
                if (node.reputation_score !== undefined) {
                    findings.push({ type: 'INTEL', label: 'Reputation Score', value: `${node.reputation_score.toFixed(1)}/10`, target: node.id });
                }
                if (node.reputation_tags) {
                    findings.push({ type: 'TAGS', label: 'Intel Tags', value: node.reputation_tags.join(', '), target: node.id });
                }
                if (node.metadata_leaks) {
                    findings.push({ type: 'INTEL', label: 'Metadata Leaks', value: node.metadata_leaks.join(', '), target: node.id });
                }
                if (node.spoof_targets) {
                    findings.push({ type: 'ALERT', label: 'Phishing Target', value: node.spoof_targets.join(', '), target: node.id });
                }
                if (node.is_honeypot) {
                    findings.push({ type: 'ALERT', label: 'Honeypot Detected', value: node.honeypot_indicators?.join(', '), target: node.id });
                }
                if (node.pheromone > 1.5) {
                    findings.push({ type: 'STIGMERGY', label: 'Pheromone Intensity', value: node.pheromone.toFixed(2), target: node.id });
                }
              });

              if (findings.length === 0) return null;

              return (
                <div className="mt-8 border-t border-emerald-900/20 pt-4">
                  <h4 className="font-bold text-xs uppercase text-emerald-400 mb-3 flex items-center gap-2">
                    <Database className="h-3 w-3" /> Capability Intelligence
                  </h4>
                  <div className="space-y-2">
                    {findings.map((f, i) => (
                      <div key={i} className="bg-emerald-900/5 border border-emerald-900/20 p-2 rounded text-[10px]">
                        <div className="flex justify-between items-center mb-1">
                          <span className="text-emerald-500 font-bold uppercase tracking-tighter">[{f.type}] {f.label}</span>
                          <span className="text-emerald-800 font-mono">{f.target}</span>
                        </div>
                        <div className="text-emerald-200 font-mono break-all">{f.value}</div>
                      </div>
                    ))}
                  </div>
                </div>
              );
            })()}
          </ScrollArea>
        </div>
      </DialogContent>
    </Dialog>
  );
});
