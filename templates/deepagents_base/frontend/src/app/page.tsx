'use client'

import { useState, useRef, useEffect } from 'react'
import ReactMarkdown from 'react-markdown'
import { TaskProgress } from '@/components/TaskProgress'
import { FileExplorer } from '@/components/FileExplorer'

interface Message {
  role: 'user' | 'assistant'
  content: string
}

interface StreamEvent {
  type: 'token' | 'tool_start' | 'tool_end' | 'done' | 'error'
  content?: string
  tool?: string
  output?: string
  task_id?: string
}

export default function Home() {
  const [messages, setMessages] = useState<Message[]>([])
  const [input, setInput] = useState('')
  const [isLoading, setIsLoading] = useState(false)
  const [currentTool, setCurrentTool] = useState<string | null>(null)
  const [taskId, setTaskId] = useState<string | null>(null)
  const messagesEndRef = useRef<HTMLDivElement>(null)

  const apiUrl = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' })
  }, [messages])

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!input.trim() || isLoading) return

    const userMessage = input.trim()
    setInput('')
    setMessages(prev => [...prev, { role: 'user', content: userMessage }])
    setIsLoading(true)
    setCurrentTool(null)

    try {
      const response = await fetch(`${apiUrl}/api/v1/task/stream`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ message: userMessage }),
      })

      if (!response.ok) throw new Error('Request failed')

      const reader = response.body?.getReader()
      if (!reader) throw new Error('No response body')

      const decoder = new TextDecoder()
      let assistantContent = ''

      setMessages(prev => [...prev, { role: 'assistant', content: '' }])

      while (true) {
        const { done, value } = await reader.read()
        if (done) break

        const chunk = decoder.decode(value)
        const lines = chunk.split('\n').filter(line => line.startsWith('data: '))

        for (const line of lines) {
          const json = line.slice(6)
          if (!json) continue

          try {
            const event: StreamEvent = JSON.parse(json)

            if (event.type === 'token' && event.content) {
              assistantContent += event.content
              setMessages(prev => {
                const newMessages = [...prev]
                newMessages[newMessages.length - 1] = {
                  role: 'assistant',
                  content: assistantContent,
                }
                return newMessages
              })
            } else if (event.type === 'tool_start') {
              setCurrentTool(event.tool || null)
            } else if (event.type === 'tool_end') {
              setCurrentTool(null)
            } else if (event.type === 'done') {
              setTaskId(event.task_id || null)
            } else if (event.type === 'error') {
              throw new Error(event.content || 'Unknown error')
            }
          } catch (parseError) {
            console.error('Parse error:', parseError)
          }
        }
      }
    } catch (error) {
      console.error('Error:', error)
      setMessages(prev => [
        ...prev,
        { role: 'assistant', content: `Error: ${error}` },
      ])
    } finally {
      setIsLoading(false)
      setCurrentTool(null)
    }
  }

  return (
    <div className="flex h-screen">
      {/* Sidebar */}
      <div className="w-80 bg-white border-r overflow-y-auto">
        <div className="p-4 border-b">
          <h1 className="text-xl font-bold">DeepAgents</h1>
          <p className="text-sm text-gray-500">Autonomous Task Execution</p>
        </div>

        <div className="p-4">
          <h2 className="font-semibold mb-2">Files</h2>
          <FileExplorer apiUrl={apiUrl} />
        </div>

        {taskId && (
          <div className="p-4 border-t">
            <h2 className="font-semibold mb-2">Task Progress</h2>
            <TaskProgress apiUrl={apiUrl} taskId={taskId} />
          </div>
        )}
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 && (
            <div className="text-center text-gray-500 mt-20">
              <h2 className="text-2xl font-bold mb-2">Welcome to DeepAgents</h2>
              <p>Give me a complex task and I'll break it down and execute it step by step.</p>
            </div>
          )}

          {messages.map((message, idx) => (
            <div
              key={idx}
              className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-3xl rounded-lg px-4 py-2 ${
                  message.role === 'user'
                    ? 'bg-blue-600 text-white'
                    : 'bg-gray-100 text-gray-900'
                }`}
              >
                {message.role === 'assistant' ? (
                  <ReactMarkdown className="prose prose-sm max-w-none">
                    {message.content || '...'}
                  </ReactMarkdown>
                ) : (
                  message.content
                )}
              </div>
            </div>
          ))}

          {currentTool && (
            <div className="flex justify-start">
              <div className="bg-yellow-50 border border-yellow-200 rounded-lg px-4 py-2 text-sm">
                Using tool: <span className="font-mono">{currentTool}</span>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Input */}
        <form onSubmit={handleSubmit} className="p-4 border-t bg-white">
          <div className="flex space-x-4">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Describe a task..."
              className="flex-1 px-4 py-2 border rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              disabled={isLoading}
            />
            <button
              type="submit"
              disabled={isLoading || !input.trim()}
              className="px-6 py-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {isLoading ? 'Working...' : 'Send'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
