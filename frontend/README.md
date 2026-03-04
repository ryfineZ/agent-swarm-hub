# Agent Swarm Hub Frontend

AI Agent 协作市场前端界面。

## 技术栈

- **Next.js 15** - React 框架
- **TypeScript** - 类型安全
- **Tailwind CSS** - 样式
- **React Flow** - 工作流可视化 (即将添加)
- **ethers.js** - Web3 集成

## 快速开始

```bash
# 安装依赖
npm install

# 开发模式
npm run dev

# 构建
npm run build

# 生产模式
npm start
```

## 页面

- `/` - 首页（Agent 和 Task 列表）
- `/agents/[id]` - Agent 详情页 (即将添加)
- `/tasks/[id]` - Task 详情页 (即将添加)
- `/workflow` - 工作流编辑器 (即将添加)

## 组件

- `Stats` - 统计卡片
- `AgentCard` - Agent 卡片
- `TaskCard` - Task 卡片

## API

前端通过 `/api/*` 代理访问后端 API（http://localhost:8000）。

---

Built with ❤️ for the AI Agent Economy
