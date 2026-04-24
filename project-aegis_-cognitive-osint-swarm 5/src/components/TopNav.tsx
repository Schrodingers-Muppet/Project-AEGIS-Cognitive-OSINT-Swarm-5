import * as React from "react"
import { cn } from "@/lib/utils"
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
  DropdownMenuSub,
  DropdownMenuSubTrigger,
  DropdownMenuPortal,
  DropdownMenuSubContent,
} from "@/components/ui/dropdown-menu";
import { Button, buttonVariants } from "@/components/ui/button";
import { 
  Menu, 
  Search, 
  Brain, 
  Settings, 
  HelpCircle, 
  PlusCircle, 
  Info, 
  FileCode,
  ShieldCheck,
  ChevronDown,
  Key
} from 'lucide-react';
import { AgentDetailDialog } from './AgentDetailDialog';

interface ModuleMetadata {
  id: string;
  name: string;
  type: string;
  description: string;
  example: string;
  version: string;
}

interface Props {
  modules: Record<string, ModuleMetadata>;
  onUpload: (type: 'osint' | 'cognitive') => void;
  onShowInstructions: () => void;
  onShowConfig: () => void;
  hwTelemetry?: { cpu_usage: number; ram_usage: number };
}

export function TopNav({ modules, onUpload, onShowInstructions, onShowConfig, hwTelemetry }: Props) {
  const osintModules = Object.values(modules).filter(m => m.type === 'osint');
  const cognitiveModules = Object.values(modules).filter(m => m.type === 'cognitive');

  const triggerClass = cn(
    buttonVariants({ variant: "ghost" }),
    "h-full px-4 text-xs font-bold uppercase tracking-widest text-emerald-600 hover:text-emerald-400 hover:bg-emerald-900/10 gap-2"
  );

  return (
    <nav className="h-14 border-b border-emerald-900/40 bg-neutral-950/80 backdrop-blur-md flex items-center px-4 gap-6 z-50">
      <div className="flex items-center gap-2 pr-6 border-r border-emerald-900/20">
        <ShieldCheck className="h-5 w-5 text-emerald-500" />
        <span className="font-bold text-sm tracking-tighter text-emerald-400 uppercase">AEGIS COMMAND</span>
      </div>

      <div className="flex items-center gap-1 h-full">
        <DropdownMenu>
          <DropdownMenuTrigger className={triggerClass}>
            <Menu className="h-3 w-3" /> MODULES <ChevronDown className="h-3 w-3" />
          </DropdownMenuTrigger>
          <DropdownMenuContent className="w-80 bg-neutral-950 border-emerald-900/50 text-emerald-100">
            <DropdownMenuLabel className="text-emerald-500 text-[10px] tracking-widest uppercase">Intel Harvesters (OSINT)</DropdownMenuLabel>
            <DropdownMenuSeparator className="bg-emerald-900/30" />
            {osintModules.map(m => (
              <DropdownMenuSub key={m.id}>
                <DropdownMenuSubTrigger className="text-xs uppercase hover:bg-emerald-900/20">
                  <span className="flex-1">{m.name.replace('Module', '')}</span>
                  <span className="text-[8px] text-emerald-800 ml-2">v{m.version}</span>
                </DropdownMenuSubTrigger>
                <DropdownMenuPortal>
                  <DropdownMenuSubContent className="w-64 bg-black border-emerald-900/50 p-4">
                    <div className="text-[10px] uppercase font-bold text-emerald-500 mb-1">Description</div>
                    <div className="text-[11px] text-emerald-100/70 mb-4 leading-relaxed">{m.description}</div>
                    <div className="text-[10px] uppercase font-bold text-emerald-500 mb-1">Tactical Example</div>
                    <div className="text-[11px] text-emerald-400 italic font-sans">"{m.example}"</div>
                  </DropdownMenuSubContent>
                </DropdownMenuPortal>
              </DropdownMenuSub>
            ))}
            <DropdownMenuItem onClick={() => onUpload('osint')} className="text-[10px] uppercase text-emerald-600 hover:bg-emerald-900/20 gap-2 font-bold cursor-pointer mt-1">
              <PlusCircle className="h-3 w-3" /> REGISTER NEW OSINT FEED
            </DropdownMenuItem>

            <DropdownMenuSeparator className="bg-emerald-900/30 my-2" />
            
            <DropdownMenuLabel className="text-emerald-500 text-[10px] tracking-widest uppercase">Cognitive Core (SWARM)</DropdownMenuLabel>
            <DropdownMenuSeparator className="bg-emerald-900/30" />
            {cognitiveModules.map(m => (
              <DropdownMenuSub key={m.id}>
                <DropdownMenuSubTrigger className="text-xs uppercase hover:bg-emerald-900/20">
                  <span className="flex-1">{m.name.replace('Module', '')}</span>
                  <span className="text-[8px] text-emerald-800 ml-2">v{m.version}</span>
                </DropdownMenuSubTrigger>
                <DropdownMenuPortal>
                  <DropdownMenuSubContent className="w-64 bg-black border-emerald-900/50 p-4">
                    <div className="text-[10px] uppercase font-bold text-emerald-500 mb-1">Description</div>
                    <div className="text-[11px] text-emerald-100/70 mb-4 leading-relaxed">{m.description}</div>
                  </DropdownMenuSubContent>
                </DropdownMenuPortal>
              </DropdownMenuSub>
            ))}
            <DropdownMenuItem onClick={() => onUpload('cognitive')} className="text-[10px] uppercase text-emerald-600 hover:bg-emerald-900/20 gap-2 font-bold cursor-pointer mt-1">
              <PlusCircle className="h-3 w-3" /> INJECT COGNITIVE LOGIC
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>

        <DropdownMenu>
          <DropdownMenuTrigger className={triggerClass}>
            <Settings className="h-3 w-3" /> Deployment Ops <ChevronDown className="h-3 w-3" />
          </DropdownMenuTrigger>
          <DropdownMenuContent className="w-56 bg-neutral-950 border-emerald-900/50 text-emerald-100">
            <DropdownMenuItem onClick={onShowInstructions} className="text-xs uppercase hover:bg-emerald-900/20 gap-2 cursor-pointer">
              <HelpCircle className="h-3 w-3" /> View Instructions
            </DropdownMenuItem>
            <DropdownMenuItem onClick={onShowConfig} className="text-xs uppercase hover:bg-emerald-900/20 gap-2 cursor-pointer text-emerald-400">
              <Key className="h-3 w-3" /> Neural Engine Config
            </DropdownMenuItem>
            <DropdownMenuSeparator className="bg-emerald-900/30" />
            <DropdownMenuItem className="text-xs uppercase hover:bg-emerald-900/20 gap-2 cursor-not-allowed opacity-50">
              <FileCode className="h-3 w-3" /> Operational Logs
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>

      <div className="ml-auto flex items-center gap-4 text-[10px] text-emerald-800 font-mono tracking-wider">
        {hwTelemetry && (
          <div className="hidden lg:flex items-center gap-6 mr-4 border-r border-emerald-900/20 pr-6">
            <div className="flex flex-col gap-1">
              <div className="flex justify-between w-24">
                <span>CPU</span>
                <span className="text-emerald-500">{hwTelemetry.cpu_usage.toFixed(1)}%</span>
              </div>
              <div className="w-24 h-1 bg-emerald-950 rounded-full overflow-hidden">
                <div 
                  className="h-full bg-emerald-500 transition-all duration-1000" 
                  style={{ width: `${hwTelemetry.cpu_usage}%` }}
                />
              </div>
            </div>
            <div className="flex flex-col gap-1">
              <div className="flex justify-between w-24">
                <span>RAM</span>
                <span className="text-emerald-500">{hwTelemetry.ram_usage.toFixed(1)}%</span>
              </div>
              <div className="w-24 h-1 bg-emerald-950 rounded-full overflow-hidden">
                <div 
                  className="h-full bg-emerald-500 transition-all duration-1000" 
                  style={{ width: `${hwTelemetry.ram_usage}%` }}
                />
              </div>
            </div>
          </div>
        )}
        <div className="flex items-center gap-1.5 border border-emerald-900/30 px-2 py-1 rounded bg-black">
          <div className="w-1.5 h-1.5 rounded-full bg-emerald-500 animate-pulse" />
          SYSTEM GO
        </div>
      </div>
    </nav>
  );
}
