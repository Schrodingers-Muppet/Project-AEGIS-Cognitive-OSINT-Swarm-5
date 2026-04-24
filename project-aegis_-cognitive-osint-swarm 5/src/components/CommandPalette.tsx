import * as React from 'react';
import {
  CommandDialog,
  CommandEmpty,
  CommandGroup,
  CommandInput,
  CommandItem,
  CommandList,
  CommandSeparator,
} from "@/components/ui/command";
import { Brain, Terminal, ShieldAlert } from 'lucide-react';

interface Props {
  agents: string[];
  isOpen: boolean;
  onClose: () => void;
  onDispatch: (agentId: string, directive: string) => void;
}

export function CommandPalette({ agents, isOpen, onClose, onDispatch }: Props) {
  const [directive, setDirective] = React.useState('');
  const [selectedAgent, setSelectedAgent] = React.useState<string | null>(null);

  React.useEffect(() => {
    const down = (e: KeyboardEvent) => {
      if (e.key === "k" && (e.metaKey || e.ctrlKey)) {
        e.preventDefault();
        onClose(); // Toggle mechanism is handled by parent, but let's be safe
      }
    };
    document.addEventListener("keydown", down);
    return () => document.removeEventListener("keydown", down);
  }, [onClose]);

  const handleSelect = (agentId: string) => {
    setSelectedAgent(agentId);
  };

  const handleExecute = () => {
    if (selectedAgent && directive.trim()) {
      onDispatch(selectedAgent, directive);
      setDirective('');
      setSelectedAgent(null);
      onClose();
    }
  };

  return (
    <CommandDialog open={isOpen} onOpenChange={onClose}>
      <CommandInput 
        placeholder={selectedAgent ? `Directive for ${selectedAgent.toUpperCase()}...` : "Select agent to direct..."} 
        value={directive}
        onValueChange={setDirective}
        onKeyDown={(e) => {
           if (e.key === 'Enter' && selectedAgent) handleExecute();
        }}
      />
      <CommandList className="bg-neutral-950 text-emerald-500 border-none">
        <CommandEmpty>No combat units detected.</CommandEmpty>
        {!selectedAgent ? (
          <CommandGroup heading="Active Swarm Units">
            {agents.map((agent) => (
              <CommandItem 
                key={agent} 
                onSelect={() => handleSelect(agent)}
                className="hover:bg-emerald-950/40 cursor-pointer"
              >
                <Brain className="mr-2 h-4 w-4" />
                <span>{agent.toUpperCase()} UNIT</span>
              </CommandItem>
            ))}
          </CommandGroup>
        ) : (
          <CommandGroup heading={`Directing ${selectedAgent.toUpperCase()}`}>
            <CommandItem onSelect={handleExecute} className="text-emerald-400 font-bold">
              <Terminal className="mr-2 h-4 w-4" />
              <span>Execute Override: "{directive || '...'}"</span>
            </CommandItem>
            <CommandItem onSelect={() => setSelectedAgent(null)} className="text-red-800">
              <ShieldAlert className="mr-2 h-4 w-4" />
              <span>Cancel/Pivot Unit</span>
            </CommandItem>
          </CommandGroup>
        )}
        <CommandSeparator className="bg-emerald-900/20" />
      </CommandList>
    </CommandDialog>
  );
}
