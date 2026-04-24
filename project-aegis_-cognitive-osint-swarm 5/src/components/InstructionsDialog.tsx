import React from 'react';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { ScrollArea } from "@/components/ui/scroll-area";
import { HelpCircle, BookOpen } from 'lucide-react';

interface Props {
  isOpen: boolean;
  onClose: () => void;
}

export function InstructionsDialog({ isOpen, onClose }: Props) {
  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-3xl bg-neutral-950 border-emerald-900 text-emerald-100">
        <DialogHeader>
          <DialogTitle className="text-emerald-400 uppercase tracking-widest flex items-center gap-2">
            <BookOpen className="h-4 w-4" /> Operational Instructions // Project AEGIS
          </DialogTitle>
        </DialogHeader>

        <ScrollArea className="h-[600px] pr-6">
          <div className="space-y-8 py-4 font-sans leading-relaxed text-sm text-emerald-100/80">
            <section>
              <h3 className="text-emerald-400 font-bold uppercase tracking-tight mb-3">1. Executive Overview</h3>
              <p>
                Project AEGIS is a cognitive-driven Open Source Intelligence (OSINT) swarm. Unlike traditional scrapers, AEGIS agents utilize 
                simulated cognitive states (Emotions, BDI Logic) to prioritize investigative vectors based on hardware constraints and mission curiosity.
              </p>
            </section>

            <section>
              <h3 className="text-emerald-400 font-bold uppercase tracking-tight mb-3">2. Core Methodology</h3>
              <ul className="list-disc pl-5 space-y-2">
                <li><span className="font-bold text-emerald-300">Phase I: Harvester Sweep</span> - The Swarm triggers asynchronous collectors across Shodan, Censys, OTX, and blockchain explorers.</li>
                <li><span className="font-bold text-emerald-300">Phase II: Topology Mapping</span> - Entities (IPs, Wallets, Hashes) are mapped into a 3D persistent graph. Anomaly detection weights each relationship.</li>
                <li><span className="font-bold text-emerald-300">Phase III: Cognitive Synthesis</span> - Agents Nova and Rex analyze findings through their respective cognitive filters to produce a Strategic Intelligence Briefing.</li>
              </ul>
            </section>

            <section>
              <h3 className="text-emerald-400 font-bold uppercase tracking-tight mb-3">3. Tactical Graph Control</h3>
              <p className="mb-2">The 3D Topology is not just a visualization; it is an interactive hunt interface:</p>
              <ul className="list-disc pl-5 space-y-2">
                <li><span className="font-bold text-emerald-300">Node Hover</span> - View rich telemetry (Type, Mass, Anomaly Status).</li>
                <li><span className="font-bold text-emerald-300">Node Click</span> - Manually trigger a "Pivot" against that entity, focusing the entire swarm's resources on that specific IOC.</li>
              </ul>
            </section>

            <section>
              <h3 className="text-emerald-400 font-bold uppercase tracking-tight mb-3">4. Modular Integration</h3>
              <p>
                AEGIS supports on-the-fly hot-loading of Python modules. 
                <br /><br />
                <span className="text-emerald-600 font-mono text-xs italic">TIP: Add an OSINT module to increase the breadth of data sources, or a Cognitive module to alter swarm decision-making logic (e.g. adding a "Fear" emotion that causes agents to avoid high-latency nodes).</span>
              </p>
            </section>

            <section className="border-t border-emerald-900/30 pt-6">
              <h3 className="text-red-500 font-bold uppercase tracking-tight mb-3 italic">5. Security & Containment</h3>
              <p className="text-xs">
                Use the <span className="font-bold">SECURE WIPE</span> protocol frequently to overwrite the SQLite ledger with noise. All operational data is stored locally within the system's runtime environment.
              </p>
            </section>
          </div>
        </ScrollArea>
      </DialogContent>
    </Dialog>
  );
}
