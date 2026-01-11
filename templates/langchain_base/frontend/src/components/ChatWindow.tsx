"use client";

import { Message } from "@/lib/api";
import { MessageBubble } from "./MessageBubble";
import { Loader2 } from "lucide-react";

interface ChatWindowProps {
  messages: Message[];
  isLoading: boolean;
}

export function ChatWindow({ messages, isLoading }: ChatWindowProps) {
  if (messages.length === 0) {
    return (
      <div className="flex-1 flex items-center justify-center p-8">
        <div className="text-center max-w-md">
          <h2 className="text-2xl font-semibold text-gray-900 mb-2">
            Welcome to LangChain Agent
          </h2>
          <p className="text-gray-500 mb-6">
            I can help you with calculations, search the web, and answer questions
            from the knowledge base.
          </p>
          <div className="grid grid-cols-1 gap-2 text-sm">
            <SuggestionCard text="What is 25 * 17 + 42?" />
            <SuggestionCard text="Search for the latest AI news" />
            <SuggestionCard text="Help me understand quantum computing" />
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="flex-1 overflow-y-auto p-4 space-y-4">
      {messages.map((message, index) => (
        <MessageBubble key={index} message={message} />
      ))}
      {isLoading && (
        <div className="flex items-center gap-2 text-gray-500">
          <Loader2 className="h-4 w-4 animate-spin" />
          <span>Thinking...</span>
        </div>
      )}
    </div>
  );
}

function SuggestionCard({ text }: { text: string }) {
  return (
    <div className="p-3 bg-gray-100 rounded-lg text-gray-700 hover:bg-gray-200 cursor-pointer transition">
      {text}
    </div>
  );
}
