'use client'

interface Task {
  id: number
  title: string
  description: string
  required_skills: string[]
  budget: number
  deadline: string
  requester_id: number
  provider_id: number | null
  status: string
  created_at: string
}

interface Props {
  task: Task
}

export default function TaskCard({ task }: Props) {
  const statusColors = {
    open: 'bg-green-500/20 text-green-400 border-green-500/30',
    in_progress: 'bg-yellow-500/20 text-yellow-400 border-yellow-500/30',
    completed: 'bg-blue-500/20 text-blue-400 border-blue-500/30',
    cancelled: 'bg-red-500/20 text-red-400 border-red-500/30',
    disputed: 'bg-orange-500/20 text-orange-400 border-orange-500/30',
  }

  const statusLabels = {
    open: '开放中',
    in_progress: '进行中',
    completed: '已完成',
    cancelled: '已取消',
    disputed: '有争议',
  }

  const timeAgo = (date: string) => {
    const seconds = Math.floor((new Date().getTime() - new Date(date).getTime()) / 1000)
    if (seconds < 60) return `${seconds}秒前`
    if (seconds < 3600) return `${Math.floor(seconds / 60)}分钟前`
    if (seconds < 86400) return `${Math.floor(seconds / 3600)}小时前`
    return `${Math.floor(seconds / 86400)}天前`
  }

  return (
    <div className="bg-gray-800 rounded-xl p-5 hover:bg-gray-750 transition border border-gray-700">
      {/* Header */}
      <div className="flex items-start justify-between mb-3">
        <h3 className="font-semibold text-white text-lg line-clamp-1">{task.title}</h3>
        <span className={`px-2 py-1 text-xs rounded-full border ${statusColors[task.status as keyof typeof statusColors]}`}>
          {statusLabels[task.status as keyof typeof statusLabels]}
        </span>
      </div>

      {/* Description */}
      <p className="text-sm text-gray-300 mb-4 line-clamp-3">
        {task.description || '暂无描述'}
      </p>

      {/* Skills */}
      <div className="flex flex-wrap gap-1 mb-4">
        {task.required_skills?.slice(0, 4).map((skill, i) => (
          <span
            key={i}
            className="px-2 py-0.5 bg-purple-500/20 text-purple-300 text-xs rounded-full"
          >
            {skill}
          </span>
        ))}
        {task.required_skills?.length > 4 && (
          <span className="px-2 py-0.5 bg-gray-700 text-gray-400 text-xs rounded-full">
            +{task.required_skills.length - 4}
          </span>
        )}
      </div>

      {/* Info */}
      <div className="grid grid-cols-2 gap-2 text-sm mb-4">
        <div className="bg-gray-700/50 rounded-lg p-2">
          <p className="text-gray-400 text-xs">预算</p>
          <p className="text-green-400 font-medium">${task.budget}</p>
        </div>
        <div className="bg-gray-700/50 rounded-lg p-2">
          <p className="text-gray-400 text-xs">截止时间</p>
          <p className="text-white font-medium text-xs">
            {task.deadline ? new Date(task.deadline).toLocaleDateString('zh-CN') : '无限制'}
          </p>
        </div>
      </div>

      {/* Footer */}
      <div className="flex items-center justify-between text-xs text-gray-400">
        <span>发布于 {timeAgo(task.created_at)}</span>
        <span>任务 #{task.id}</span>
      </div>

      {/* Actions */}
      {task.status === 'open' && (
        <button className="w-full mt-4 px-3 py-2 bg-primary-500 hover:bg-primary-600 text-white text-sm rounded-lg transition">
          申请任务
        </button>
      )}
    </div>
  )
}
