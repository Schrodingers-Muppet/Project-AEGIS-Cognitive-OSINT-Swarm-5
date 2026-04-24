import * as React from 'react';
import { Card } from '@/components/ui/card';
import { Button } from '@/components/ui/button';
import { ListChecks, Plus, Trash2 } from 'lucide-react';
import { cn } from "@/lib/utils";

interface Task {
  id: string;
  agent: string;
  description: string;
  status: 'pending' | 'in_progress' | 'completed' | 'failed';
  timestamp: number;
}

interface Props {
  agents: string[];
  tasks: Task[];
  onAddTask: (agent: string, description: string) => void;
  onRemoveTask: (taskId: string) => void;
}

export const TaskQueue = React.memo(({ agents, tasks, onAddTask, onRemoveTask }: Props) => {
  const [newTask, setNewTask] = React.useState('');
  const [selectedAgent, setSelectedAgent] = React.useState(agents[0] || '');

  React.useEffect(() => {
    if (!selectedAgent && agents.length > 0) {
      setSelectedAgent(agents[0]);
    }
  }, [agents, selectedAgent]);

  const getStatusColor = (status: Task['status']) => {
    switch (status) {
      case 'pending': return 'bg-neutral-800 text-neutral-400';
      case 'in_progress': return 'bg-blue-900/40 text-blue-400 border-blue-900/50';
      case 'completed': return 'bg-emerald-900/40 text-emerald-400 border-emerald-900/50';
      case 'failed': return 'bg-red-900/40 text-red-400 border-red-900/50';
      default: return '';
    }
  };

  return (
    <Card className="bg-neutral-950 border-emerald-900/30 p-4 m-0 flex-1 flex flex-col min-h-0">
      <div className="flex items-center gap-2 mb-4 text-emerald-400 font-bold text-xs uppercase tracking-widest">
        <ListChecks className="h-4 w-4" /> Tactical Ledger
      </div>
      
      <div className="flex flex-col gap-2 mb-4 bg-black/40 p-3 rounded border border-emerald-900/10">
        <select 
          className="bg-black border border-emerald-900/30 text-[10px] text-emerald-200 p-2 rounded uppercase font-mono outline-none focus:border-emerald-500"
          value={selectedAgent}
          onChange={(e) => setSelectedAgent(e.target.value)}
        >
          {agents.map(a => <option key={a} value={a}>{a.toUpperCase()} UNIT</option>)}
        </select>
        <div className="flex gap-1">
          <input 
            className="flex-1 bg-black border border-emerald-900/30 p-2 text-[10px] text-emerald-100 rounded font-mono placeholder:text-emerald-900/50 focus:border-emerald-500 outline-none"
            placeholder="Input directive..."
            value={newTask}
            onChange={(e) => setNewTask(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Enter' && newTask.trim()) {
                onAddTask(selectedAgent, newTask);
                setNewTask('');
              }
            }}
          />
          <Button 
            size="sm" 
            className="bg-emerald-600 hover:bg-emerald-400 text-black h-7 px-3"
            onClick={() => {
              if (newTask.trim()) {
                onAddTask(selectedAgent, newTask);
                setNewTask('');
              }
            }}
          >
            <Plus className="h-3 w-3" />
          </Button>
        </div>
      </div>

      <div className="flex-1 overflow-y-auto space-y-2 pr-1 custom-scrollbar">
        {tasks.length === 0 && (
          <div className="text-[10px] text-emerald-900 italic text-center py-8">
            No active directives in queue.
          </div>
        )}
        {tasks.map(task => (
          <div key={task.id} className="group flex flex-col gap-2 bg-neutral-900/40 p-2.5 rounded border border-emerald-900/10 text-[10px] transition-all hover:border-emerald-900/40">
            <div className="flex items-center justify-between">
              <span className="text-emerald-500 font-bold bg-emerald-950/40 px-1 rounded">{task.agent.toUpperCase()}</span>
              <div className="flex items-center gap-2">
                 <div className={cn("text-[8px] px-1.5 py-0.5 rounded border uppercase font-bold tracking-tighter", getStatusColor(task.status))}>
                   {task.status.replace('_', ' ')}
                 </div>
                 <Button 
                   variant="ghost" 
                   size="sm" 
                   className="h-5 w-5 p-0 text-emerald-900 hover:text-red-500 hover:bg-transparent transition-colors opacity-0 group-hover:opacity-100" 
                   onClick={() => onRemoveTask(task.id)}
                 >
                   <Trash2 className="h-2.5 w-2.5" />
                 </Button>
              </div>
            </div>
            <div className="text-emerald-100/80 pl-1 leading-relaxed border-l border-emerald-900/30">
              {task.description}
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
});
