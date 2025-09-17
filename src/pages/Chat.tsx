import React, { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { ArrowLeft, Bot } from 'lucide-react';
import { Button } from '../components/ui/button';
import { chat as chatApi, insights, Message, ChatSendResponse } from '../lib/apiClient';
import { useAuth } from '../lib/auth';
import { extractErrorMessage } from '../lib/errorHandling';
import { MessageList, Composer } from '../components/chat';

interface ChatProps {
  botId: string;
  onBack: () => void;
}

type LocalMessage = Message & {
  clientId?: string;
  status?: 'pending' | 'failed' | 'sent';
  errorMessage?: string;
};

export function Chat({ botId, onBack }: ChatProps) {
  const { user } = useAuth();
  const [messages, setMessages] = useState<LocalMessage[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [lastSentAt, setLastSentAt] = useState<number>(0);

  // Load chat history on mount
  useEffect(() => {
    const loadHistory = async () => {
      if (!user) return;
      
      setIsLoading(true);
      setError(null);
      
      try {
        const response = await chatApi.history(botId, { limit: 100 });
        setMessages(response.messages.map(m => ({ ...m, status: 'sent' })));
      } catch (error: any) {
        console.error('Failed to load chat history:', error);
        const errorMessage = extractErrorMessage(error);
        setError(errorMessage);
      } finally {
        setIsLoading(false);
      }
    };

    loadHistory();
  }, [botId, user]);

  const handleSendMessage = async (content: string) => {
    if (!content.trim() || isSending || !user) return;

    setIsSending(true);
    setError(null);
    setLastSentAt(Date.now());

    // Optimistically add user message (client-only id)
    const clientId = `temp-${Date.now()}`;
    const tempUserMessage: LocalMessage = {
      id: Date.now(), // keep for React key stability; will be replaced
      clientId,
      status: 'pending',
      sender_id: user.id,
      recipient_id: null,
      bot_id: botId,
      content: content.trim(),
      created_at: new Date().toISOString()
    };

    setMessages(prev => [...prev, tempUserMessage]);

    try {
      const response: ChatSendResponse = await chatApi.send(botId, content.trim());

      // Replace temp (by clientId) with persisted user message, append bot reply
      setMessages(prev => {
        const replaced = prev.map(m =>
          m.clientId === clientId ? { ...response.user_message, status: 'sent' } : m
        );
        return [...replaced, { ...response.bot_message, status: 'sent' }];
      });

      // After bot reply arrives, refresh insights once
      try {
        await insights.get();
      } catch (_e) {
        // Ignore insights errors to avoid disrupting chat flow
      }
    } catch (error: any) {
      console.error('Failed to send message:', error);
      
      // Keep the optimistic message but mark it as failed
      const errorMessage = extractErrorMessage(error);
      setMessages(prev =>
        prev.map(m =>
          m.clientId === clientId ? { ...m, status: 'failed', errorMessage } : m
        )
      );
      setError(errorMessage);
    } finally {
      setIsSending(false);
    }
  };

  const handleComposerInput = (value: string) => {
    // Clear visible error as soon as user starts typing again
    if (error) setError(null);
  };

  if (!user) {
    return (
      <div className="flex items-center justify-center h-screen bg-gradient-to-br from-slate-900 via-purple-900 to-slate-900">
        <div className="text-white">Please log in to use chat</div>
      </div>
    );
  }

  return (
    <div className="relative z-10 flex flex-col h-screen">
      {/* Header */}
      <motion.div
        initial={{ y: -50, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ type: "spring", stiffness: 300, damping: 30 }}
        className="relative z-20 flex items-center justify-between p-4 bg-black/20 backdrop-blur-xl border-b border-white/10 flex-shrink-0"
      >
        <div className="flex items-center space-x-3">
          <Button
            onClick={onBack}
            variant="ghost"
            size="sm"
            className="text-white hover:bg-white/10"
          >
            <ArrowLeft className="w-4 h-4 mr-2" />
            Back
          </Button>
          <div className="flex items-center space-x-2">
            <div className="w-8 h-8 rounded-full bg-gradient-to-r from-cyan-400 to-purple-400 flex items-center justify-center">
              <Bot className="w-4 h-4 text-white" />
            </div>
            <div>
              <h2 className="text-white font-medium capitalize">{botId}</h2>
              <p className="text-xs text-gray-400">AI Assistant</p>
            </div>
          </div>
        </div>
      </motion.div>

      {/* Error Display */}
      {error && (
        <div className="relative z-20 p-4 bg-red-500/20 border-b border-red-500/30">
          <p className="text-red-300 text-sm">{error}</p>
        </div>
      )}

      {/* Messages */}
      <MessageList
        messages={messages}
        currentUserId={user.id}
        isLoading={isLoading}
      />

      {/* Composer */}
      <Composer
        onSendMessage={handleSendMessage}
        isSending={isSending}
        disabled={isLoading}
        onInputChange={handleComposerInput}
      />
    </div>
  );
}
