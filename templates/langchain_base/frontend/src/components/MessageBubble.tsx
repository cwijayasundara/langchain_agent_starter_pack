"use client";

import { useState } from "react";
import ReactMarkdown from "react-markdown";
import { Message } from "@/lib/api";
import { ChevronDown, ChevronUp, Wrench } from "lucide-react";

interface MessageBubbleProps {
  message: Message;
}

export function MessageBubble({ message }: MessageBubbleProps) {
  const [showSteps, setShowSteps] = useState(false);
  const isUser = message.role === "user";

  return (
    <div className={`flex ${isUser ? "justify-end" : "justify-start"}`}>
      <div
        className={`max-w-[80%] rounded-lg px-4 py-2 ${
          isUser
            ? "bg-blue-600 text-white"
            : "bg-white border border-gray-200 text-gray-900"
        }`}
      >
        <div className="prose prose-sm max-w-none">
          <ReactMarkdown>{message.content}</ReactMarkdown>
        </div>

        {message.intermediateSteps && message.intermediateSteps.length > 0 && (
          <div className="mt-2 pt-2 border-t border-gray-200">
            <button
              onClick={() => setShowSteps(!showSteps)}
              className="flex items-center gap-1 text-xs text-gray-500 hover:text-gray-700"
            >
              <Wrench className="h-3 w-3" />
              <span>{message.intermediateSteps.length} tool calls</span>
              {showSteps ? (
                <ChevronUp className="h-3 w-3" />
              ) : (
                <ChevronDown className="h-3 w-3" />
              )}
            </button>

            {showSteps && (
              <div className="mt-2 space-y-2">
                {message.intermediateSteps.map((step, index) => (
                  <div
                    key={index}
                    className="bg-gray-50 rounded p-2 text-xs font-mono"
                  >
                    <div className="font-semibold text-blue-600">
                      {step.tool}
                    </div>
                    <div className="text-gray-500">
                      Input: {JSON.stringify(step.input)}
                    </div>
                    <div className="text-gray-700 mt-1 truncate">
                      Output: {step.output.slice(0, 100)}
                      {step.output.length > 100 && "..."}
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
