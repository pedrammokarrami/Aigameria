import React, { useState } from 'react';
import { motion } from 'framer-motion';
import { Send } from 'lucide-react';
import { Button } from '../ui/button';
import { Textarea } from '../ui/textarea';

interface ComposerProps {
  onSendMessage: (content: string) => void;
  isSending: boolean;
  disabled?: boolean;
  onInputChange?: (value: string) => void;
}

export function Composer({ onSendMessage, isSending, disabled, onInputChange }: ComposerProps) {
  const [message, setMessage] = useState('');

  const handleSubmit = () => {
    if (!message.trim() || isSending || disabled) return;
    
    onSendMessage(message.trim());
    setMessage('');
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit();
    }
  };

  return (
    <motion.div
      initial={{ y: 50, opacity: 0 }}
      animate={{ y: 0, opacity: 1 }}
      transition={{ type: "spring", stiffness: 300, damping: 30 }}
      className="sticky bottom-0 z-20 p-4 bg-black/30 backdrop-blur-xl border-t border-white/10 flex-shrink-0"
    >
      <div className="flex items-end space-x-3">
        <div className="flex-1">
          <Textarea
            value={message}
            onChange={(e) => {
              const value = e.target.value;
              setMessage(value);
              onInputChange?.(value);
            }}
            onKeyPress={handleKeyPress}
            placeholder="Type a message..."
            className="bg-white/10 border-2 border-white/20 text-white placeholder-gray-400 rounded-xl resize-none focus:ring-2 focus:ring-purple-400 focus:border-purple-400/50 transition-all duration-300 min-h-[44px] max-h-32"
            rows={1}
            disabled={isSending || disabled}
            style={{ overflowWrap: 'anywhere' }}
          />
        </div>
        <Button
          onClick={handleSubmit}
          disabled={!message.trim() || isSending || disabled}
          className="bg-gradient-to-r from-cyan-500 to-purple-500 hover:from-cyan-600 hover:to-purple-600 text-white px-4 py-2 rounded-xl transition-all duration-300 disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isSending ? (
            <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin" />
          ) : (
            <Send className="w-4 h-4" />
          )}
        </Button>
      </div>
    </motion.div>
  );
}
