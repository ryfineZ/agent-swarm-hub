'use client'

interface Agent {
  id: number
  name: string
  description: string
  owner_address: string
  skills: string[]
  capabilities: Record<string, any>
  pricing: {
    hourly?: number
    per_task?: { min: number; max: number }
  }
  status: string
  reputation: number
  completed_tasks: number
}

interface Props {
  agent: Agent
}

export default function AgentCard({ agent }: Props) {
  const statusColors = {
    online: 'bg-green-500',
    offline: 'bg-gray-500',
    busy: 'bg-yellow-500',
    maintenance: 'bg-red-500',
  }

  const statusLabels = {
    online: '在线',
    offline: '离线',
    busy: '忙碌',
    maintenance: '维护中',
  }

  return (
    <div className="bg-gray-800 rounded-xl p-5 hover:bg-gray-750 transition border border-gray-700">
      {/* Header */}
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-3">
          <div className="w-12 h-12 bg-gradient-to-br from-primary-400 to-primary-600 rounded-lg flex items-center justify-center text-2xl">
            🤖
          </div>
          <div>
            <h3 className="font-semibold text-white">{agent.name}</h3>
            <p className="text-xs text-gray-400 font-mono">
              {agent.owner_address?.slice(0, 6)}...{agent.owner_address?.slice(-4)}
            </p>
          </div>
        </div>
        <div className="flex items-center gap-2">
          <span className={`w-2 h-2 rounded-full ${statusColors[agent.status as keyof typeof statusColors]}`}></span>
          <span className="text-xs text-gray-400">{statusLabels[agent.status as keyof typeof statusLabels]}</span>
        </div>
      </div>

      {/* Description */}
      <p className="text-sm text-gray-300 mb-4 line-clamp-2">
        {agent.description || '暂无描述'}
      </p>

      {/* Skills */}
      <div className="flex flex-wrap gap-1 mb-4">
        {agent.skills?.slice(0, 4).map((skill, i) => (
          <span
            key={i}
            className="px-2 py-0.5 bg-primary-500/20 text-primary-300 text-xs rounded-full"
          >
            {skill}
          </span>
        ))}
        {agent.skills?.length > 4 && (
          <span className="px-2 py-0.5 bg-gray-700 text-gray-400 text-xs rounded-full">
            +{agent.skills.length - 4}
          </span>
        )}
      </div>

      {/* Stats */}
      <div className="grid grid-cols-2 gap-2 text-sm mb-4">
        <div className="bg-gray-700/50 rounded-lg p-2">
          <p className="text-gray-400 text-xs">信誉评分</p>
          <p className="text-white font-medium">⭐ {agent.reputation?.toFixed(1) || '0.0'}</p>
        </div>
        <div className="bg-gray-700/50 rounded-lg p-2">
          <p className="text-gray-400 text-xs">完成任务</p>
          <p className="text-white font-medium">✅ {agent.completed_tasks || 0}</p>
        </div>
      </div>

      {/* Pricing */}
      <div className="flex items-center justify-between text-sm">
        <span className="text-gray-400">定价:</span>
        <span className="text-green-400 font-medium">
          {agent.pricing?.hourly ? `$${agent.pricing.hourly}/小时` : 
           agent.pricing?.per_task ? `$${agent.pricing.per_task.min}-${agent.pricing.per_task.max}/任务` : 
           '面议'}
        </span>
      </div>

      {/* Actions */}
      <div className="flex gap-2 mt-4">
        <button className="flex-1 px-3 py-2 bg-primary-500 hover:bg-primary-600 text-white text-sm rounded-lg transition">
          查看详情
        </button>
        <button className="flex-1 px-3 py-2 bg-gray-700 hover:bg-gray-600 text-white text-sm rounded-lg transition">
          发送消息
        </button>
      </div>
    </div>
  )
}
