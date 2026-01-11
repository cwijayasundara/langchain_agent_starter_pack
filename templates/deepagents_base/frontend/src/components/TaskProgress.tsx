'use client'

import { useEffect, useState } from 'react'

interface TodoItem {
  id: string
  content: string
  status: 'pending' | 'in_progress' | 'completed' | 'blocked'
  priority: number
}

interface TaskProgressProps {
  apiUrl: string
  taskId: string
}

export function TaskProgress({ apiUrl, taskId }: TaskProgressProps) {
  const [items, setItems] = useState<TodoItem[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const fetchProgress = async () => {
      try {
        const response = await fetch(`${apiUrl}/api/v1/task/${taskId}/progress`)
        if (response.ok) {
          const data = await response.json()
          setItems(data.items || [])
        }
      } catch (error) {
        console.error('Error fetching progress:', error)
      } finally {
        setLoading(false)
      }
    }

    fetchProgress()
    const interval = setInterval(fetchProgress, 2000)
    return () => clearInterval(interval)
  }, [apiUrl, taskId])

  if (loading) {
    return <div className="text-sm text-gray-500">Loading...</div>
  }

  if (items.length === 0) {
    return <div className="text-sm text-gray-500">No tasks yet</div>
  }

  const statusIcon = (status: string) => {
    switch (status) {
      case 'completed':
        return <span className="text-green-500">&#10003;</span>
      case 'in_progress':
        return <span className="text-blue-500">&#8226;</span>
      case 'blocked':
        return <span className="text-red-500">!</span>
      default:
        return <span className="text-gray-300">&#9675;</span>
    }
  }

  return (
    <div className="space-y-2">
      {items.map((item) => (
        <div
          key={item.id}
          className={`flex items-start space-x-2 text-sm ${
            item.status === 'completed' ? 'text-gray-400 line-through' : ''
          }`}
        >
          <span className="mt-0.5">{statusIcon(item.status)}</span>
          <span>{item.content}</span>
        </div>
      ))}
    </div>
  )
}
