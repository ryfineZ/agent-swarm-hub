'use client'

import { useState, useEffect } from 'react'

interface StatsData {
  totalAgents: number
  activeAgents: number
  totalTasks: number
  openTasks: number
  totalPayments: number
}

export default function Stats() {
  const [stats, setStats] = useState<StatsData>({
    totalAgents: 0,
    activeAgents: 0,
    totalTasks: 0,
    openTasks: 0,
    totalPayments: 0,
  })

  useEffect(() => {
    fetchStats()
  }, [])

  const fetchStats = async () => {
    try {
      const [agentsRes, tasksRes] = await Promise.all([
        fetch('http://localhost:8000/api/agents'),
        fetch('http://localhost:8000/api/tasks'),
      ])
      
      const agents = await agentsRes.json()
      const tasks = await tasksRes.json()

      setStats({
        totalAgents: agents.length || 0,
        activeAgents: agents.filter((a: any) => a.status === 'online').length || 0,
        totalTasks: tasks.length || 0,
        openTasks: tasks.filter((t: any) => t.status === 'open').length || 0,
        totalPayments: 0,
      })
    } catch (error) {
      console.error('Failed to fetch stats:', error)
    }
  }

  const statItems = [
    { label: '总 Agent 数', value: stats.totalAgents, icon: '🤖', color: 'from-blue-500 to-cyan-500' },
    { label: '在线 Agent', value: stats.activeAgents, icon: '🟢', color: 'from-green-500 to-emerald-500' },
    { label: '总任务数', value: stats.totalTasks, icon: '📋', color: 'from-purple-500 to-pink-500' },
    { label: '开放任务', value: stats.openTasks, icon: '🆕', color: 'from-orange-500 to-red-500' },
  ]

  return (
    <div className="max-w-7xl mx-auto px-4 py-6">
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        {statItems.map((item) => (
          <div
            key={item.label}
            className={`bg-gradient-to-br ${item.color} p-4 rounded-xl text-white`}
          >
            <div className="flex items-center justify-between mb-2">
              <span className="text-2xl">{item.icon}</span>
              <span className="text-3xl font-bold">{item.value}</span>
            </div>
            <p className="text-sm opacity-80">{item.label}</p>
          </div>
        ))}
      </div>
    </div>
  )
}
