import * as React from "react"
import {
  Dialog,
  DialogContent,
  DialogHeader,
  DialogTitle,
  DialogDescription,
} from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Button } from "@/components/ui/button"
import { Key, Eye, EyeOff, ShieldCheck } from "lucide-react"

interface Props {
  isOpen: boolean;
  onClose: () => void;
  apiKey: string;
  onSave: (key: string) => void;
}

export function GeminiConfigDialog({ isOpen, onClose, apiKey, onSave }: Props) {
  const [localKey, setLocalKey] = React.useState(apiKey);
  const [showKey, setShowKey] = React.useState(false);

  React.useEffect(() => {
    setLocalKey(apiKey);
  }, [apiKey, isOpen]);

  const handleSave = () => {
    onSave(localKey);
    onClose();
  };

  return (
    <Dialog open={isOpen} onOpenChange={onClose}>
      <DialogContent className="bg-neutral-950 border-emerald-900/50 text-emerald-100 sm:max-w-[425px]">
        <DialogHeader>
          <DialogTitle className="text-emerald-400 flex items-center gap-2">
            <Key className="h-4 w-4" /> NEURAL ENGINE CONFIGURATION
          </DialogTitle>
          <DialogDescription className="text-emerald-800 text-[11px] uppercase tracking-wider">
            Provide your Gemini API Key to authorize advanced neural NLP and OSINT orchestration.
          </DialogDescription>
        </DialogHeader>
        
        <div className="space-y-4 py-4">
          <div className="space-y-2">
            <label className="text-[10px] font-bold text-emerald-600 uppercase tracking-widest">
              Gemini API Key
            </label>
            <div className="relative">
              <Input
                type={showKey ? "text" : "password"}
                value={localKey}
                onChange={(e) => setLocalKey(e.target.value)}
                placeholder="AIzaSy..."
                className="bg-black border-emerald-900/30 text-emerald-100 placeholder:text-emerald-950 pr-10 font-mono text-xs focus-visible:ring-emerald-500"
              />
              <button
                type="button"
                onClick={() => setShowKey(!showKey)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-emerald-700 hover:text-emerald-500 transition-colors"
                title={showKey ? "Hide key" : "Show key"}
              >
                {showKey ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
            <p className="text-[9px] text-emerald-800 leading-relaxed italic">
              * The key is stored locally in your browser's encrypted storage (localStorage) and is used strictly for client-side neural optimization.
            </p>
          </div>
        </div>

        <div className="flex justify-end gap-3 mt-4 border-top border-emerald-900/20 pt-4">
          <Button
            variant="ghost"
            onClick={onClose}
            className="text-xs uppercase tracking-widest text-emerald-700 hover:text-emerald-500 hover:bg-emerald-950"
          >
            Cancel
          </Button>
          <Button
            onClick={handleSave}
            className="bg-emerald-600 hover:bg-emerald-500 text-black font-bold text-xs uppercase tracking-widest gap-2"
          >
            <ShieldCheck className="h-4 w-4" /> Authorize
          </Button>
        </div>
      </DialogContent>
    </Dialog>
  );
}
