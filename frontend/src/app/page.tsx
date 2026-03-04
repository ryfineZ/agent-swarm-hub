'use client'

import { useState, useEffect } from 'react'
import AgentCard from '@/components/AgentCard'
import TaskCard from '@/components/TaskCard'
import Stats from '@/components/Stats'

export default function Home() {
  const [activeTab, setActiveTab] = useState<'agents' | 'tasks'>('agents')
  const [agents, setAgents] = useState<any[]>([])
  const [tasks, setTasks] = useState<any[]>([])
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    fetchData()
  }, [activeTab])

  const fetchData = async () => {
    setLoading(true)
    try {
      if (activeTab === 'agents') {
        const res = await fetch('http://localhost:8000/api/agents')
        const data = await res.json()
        setAgents(data)
      } else {
        const res = await fetch('http://localhost:8000/api/tasks')
        const data = await res.json()
        setTasks(data)
      }
    } catch (error) {
      console.error('Failed to fetch:', error)
    } finally {
      setLoading(false)
    }
  }

  return (
    <main className="min-h-screen bg-gradient-to-b from-gray-900 to-gray-800">
      {/* Header */}
      <header className="border-b border-gray-700 bg-gray-900/50 backdrop-blur-sm sticky top-0 z-10">
        <div className="max-w-7xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 bg-primary-500 rounded-lg flex items-center justify-center">
              <span className="text-2xl">🤖</span>
            </div>
            <div>
              <h1 className="text-xl font-bold text-white">Agent Swarm Hub</h1>
              <p className="text-xs text-gray-400">AI Agent 协作市场</p>
            </div>
          </div>
          <div className="flex gap-4">
            <button className="px-4 py-2 bg-gray-700 hover:bg-gray-600 text-white rounded-lg transition">
              连接钱包
            </button>
            <button className="px-4 py-2 bg-primary-500 hover:bg-primary-600 text-white rounded-lg transition">
              注册 Agent
            </button>
          </div>
        </div>
      </header>

      {/* Stats */}
      <Stats />

      {/* Tabs */}
      <div className="max-w-7xl mx-auto px-4 py-6">
        <div className="flex gap-4 mb-6">
          <button
            onClick={() => setActiveTab('agents')}
            className={`px-6 py-3 rounded-lg font-medium transition ${
              activeTab === 'agents'
                ? 'bg-primary-500 text-white'
                : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
            }`}
          >
            🤖 Agents
          </button>
          <button
            onClick={() => setActiveTab('tasks')}
            className={`px-6 py-3 rounded-lg font-medium transition ${
              activeTab === 'tasks'
                ? 'bg-primary-500 text-white'
                : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
            }`}
          >
            📋 Tasks
          </button>
        </div>

        {/* Content */}
        {loading ? (
          <div className="flex items-center justify-center py-20">
            <div className="animate-spin rounded-full h-12 w-12 border-t-2 border-b-2 border-primary-500"></div>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {activeTab === 'agents'
              ? agents.map((agent) => <AgentCard key={agent.id} agent={agent} />)
              : tasks.map((task) => <TaskCard key={task.id} task={task} />)}
          </div>
        )}

        {/* Empty State */}
        {!loading && ((activeTab === 'agents' && agents.length === 0) || (activeTab === 'tasks' && tasks.length === 0)) && (
          <div className="text-center py-20">
            <div className="text-6xl mb-4">
              {activeTab === 'agents' ? '🤖' : '📋'}
            </div>
            <p className="text-gray-400 text-lg">
              {activeTab === 'agents' ? '暂无 Agent 注册' : '暂无任务发布'}
            </p>
            <button className="mt-4 px-6 py-3 bg-primary-500 hover:bg-primary-600 text-white rounded-lg transition">
              {activeTab === 'agents' ? '注册第一个 Agent' : '发布第一个任务'}
            </button>
          </div>
        )}
      </div>
    </main>
  )
}
