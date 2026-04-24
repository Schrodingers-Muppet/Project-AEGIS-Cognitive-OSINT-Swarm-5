import React, { useState } from 'react';
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
  DialogFooter,
} from "@/components/ui/dialog";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { ScrollArea } from "@/components/ui/scroll-area";
import { Upload, FileCode, Check } from 'lucide-react';

interface Props {
  type: 'osint' | 'cognitive' | null;
  isOpen: boolean;
  onClose: () => void;
  onSuccess: () => void;
}

export function ModuleUploadDialog({ type, isOpen, onClose, onSuccess }: Props) {
  const [filename, setFilename] = useState('');
  const [content, setContent] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [done, setDone] = useState(false);

  const handleUpload = async () => {
    if (!filename || !content || !type) return;
    setIsUploading(true);
    try {
      const res = await fetch('/api/modules/upload', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ filename, content, type })
      });
      if (res.ok) {
        setDone(true);
        setTimeout(() => {
          onSuccess();
          onClose();
          setDone(false);
          setFilename('');
          setContent('');
        }, 1500);
      }
    } finally {
      setIsUploading(false);
    }
  };

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="max-w-2xl bg-neutral-950 border-emerald-900 text-emerald-100">
        <DialogHeader>
          <DialogTitle className="text-emerald-400 uppercase tracking-widest flex items-center gap-2">
            <Upload className="h-4 w-4" /> Plug & Play {type?.toUpperCase()} Module
          </DialogTitle>
          <DialogDescription className="text-emerald-800 text-xs">
            Integrated modules are automatically saved to the swarm cognitive core and become functional immediately.
          </DialogDescription>
        </DialogHeader>

        <div className="space-y-4 py-4">
          <div className="space-y-2">
            <label className="text-[10px] uppercase font-bold text-emerald-600">Module Filename (e.g. ExtraHunt_Module.py)</label>
            <Input 
              value={filename} 
              onChange={(e) => setFilename(e.target.value)}
              className="bg-black border-emerald-900/50 text-emerald-400"
              placeholder="Module_ID.py"
            />
          </div>
          
          <div className="space-y-2">
            <label className="text-[10px] uppercase font-bold text-emerald-600">Python Source Code</label>
            <textarea
              value={content}
              onChange={(e) => setContent(e.target.value)}
              className="w-full h-64 bg-black border border-emerald-900/30 rounded-lg p-3 text-xs font-mono text-emerald-300 focus:outline-none focus:border-emerald-500"
              placeholder="class MyModule: ..."
            />
          </div>
        </div>

        <DialogFooter>
          <Button 
            disabled={isUploading || done || !filename || !content}
            onClick={handleUpload}
            className={`w-full ${done ? 'bg-emerald-500' : 'bg-emerald-700'} text-black font-bold uppercase transition-all`}
          >
            {done ? <Check className="mr-2 h-4 w-4" /> : <Upload className="mr-2 h-4 w-4" />}
            {done ? 'INTEGRATED' : isUploading ? 'INJECTING SOURCE...' : 'CONFIRM INTEGRATION'}
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  );
}
