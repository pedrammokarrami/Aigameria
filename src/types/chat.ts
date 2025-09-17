export type ChatMessage = {
  id: string; // uuid
  role: 'user' | 'assistant' | 'system';
  content: string;
  createdAt: number;
  pending?: boolean; // true until server confirms
};

export type ChatMessage = {
  id: string; // uuid
  role: 'user' | 'assistant' | 'system';
  content: string;
  createdAt: number;
  pending?: boolean; // true until server confirms
};


