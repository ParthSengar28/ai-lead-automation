import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import {
  Users, Mail, TrendingUp, CheckCircle, ArrowUpRight,
  MailOpen, MessageSquare, Clock
} from 'lucide-react'
import {
  BarChart, Bar, XAxis, YAxis, Tooltip, ResponsiveContainer,
  PieChart, Pie, Cell, Legend
} from 'recharts'
import { getStats } from '../services/api'
import { StatusBadge } from '../components/StatusBadge'
import ScoreBar from '../components/ScoreBar'
import { formatDistanceToNow } from 'date-fns'

const STATUS_COLORS = {
  new: '#3b82f6',
  contacted: '#eab308',
  replied: '#a855f7',
  qualified: '#06b6d4',
  proposal: '#f97316',
  closed_won: '#22c55e',
  closed_lost: '#ef4444',
}

export default function Dashboard() {
  const { data, isLoading } = useQuery({ queryKey: ['stats'], queryFn: getStats, refetchInterval: 30000 })

  if (isLoading) return <PageLoader />

  const stats = data || {}
  const byStatus = stats.by_status || {}
  const emails = stats.emails || {}

  const pipelineData = Object.entries(byStatus).map(([status, count]) => ({
    name: status.replace('_', ' '),
    value: count,
    fill: STATUS_COLORS[status] || '#6b7280',
  }))

  const metricCards = [
    {
      label: 'Total Leads',
      value: stats.total_leads || 0,
      icon: Users,
      color: 'text-blue-400',
      bg: 'bg-blue-500/10',
      sub: `${byStatus.new || 0} new`,
    },
    {
      label: 'Emails Sent',
      value: emails.sent || 0,
      icon: Mail,
      color: 'text-purple-400',
      bg: 'bg-purple-500/10',
      sub: `${emails.draft || 0} drafts pending`,
    },
    {
      label: 'Reply Rate',
      value: `${emails.reply_rate || 0}%`,
      icon: MessageSquare,
      color: 'text-green-400',
      bg: 'bg-green-500/10',
      sub: `${emails.replied || 0} replies`,
    },
    {
      label: 'Qualified',
      value: (byStatus.qualified || 0) + (byStatus.proposal || 0),
      icon: TrendingUp,
      color: 'text-cyan-400',
      bg: 'bg-cyan-500/10',
      sub: `${byStatus.closed_won || 0} closed won`,
    },
  ]

  return (
    <div className="p-6 space-y-6">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">Dashboard</h1>
          <p className="text-gray-400 text-sm mt-0.5">Your lead generation overview</p>
        </div>
        <Link to="/find" className="btn-primary">
          <TrendingUp size={16} /> Find New Leads
        </Link>
      </div>

      {/* Metric Cards */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        {metricCards.map(({ label, value, icon: Icon, color, bg, sub }) => (
          <div key={label} className="card">
            <div className="flex items-start justify-between">
              <div>
                <p className="text-xs text-gray-500 uppercase tracking-wide">{label}</p>
                <p className="text-2xl font-bold text-white mt-1">{value}</p>
                <p className="text-xs text-gray-500 mt-1">{sub}</p>
              </div>
              <div className={`w-9 h-9 rounded-lg ${bg} flex items-center justify-center`}>
                <Icon size={18} className={color} />
              </div>
            </div>
          </div>
        ))}
      </div>

      {/* Charts Row */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        {/* Pipeline Pie */}
        <div className="card">
          <h2 className="text-sm font-semibold text-gray-300 mb-4">Lead Pipeline</h2>
          {pipelineData.length ? (
            <ResponsiveContainer width="100%" height={220}>
              <PieChart>
                <Pie
                  data={pipelineData}
                  dataKey="value"
                  nameKey="name"
                  cx="50%"
                  cy="50%"
                  outerRadius={80}
                  label={({ name, value }) => `${name}: ${value}`}
                  labelLine={false}
                >
                  {pipelineData.map((entry, i) => (
                    <Cell key={i} fill={entry.fill} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: 8 }}
                  itemStyle={{ color: '#d1d5db' }}
                />
              </PieChart>
            </ResponsiveContainer>
          ) : (
            <div className="h-[220px] flex items-center justify-center text-gray-600 text-sm">
              No leads yet — start by finding leads
            </div>
          )}
        </div>

        {/* Email Stats Bar */}
        <div className="card">
          <h2 className="text-sm font-semibold text-gray-300 mb-4">Email Activity</h2>
          <ResponsiveContainer width="100%" height={220}>
            <BarChart
              data={[
                { name: 'Drafted', count: emails.draft || 0 },
                { name: 'Sent', count: emails.sent || 0 },
                { name: 'Replied', count: emails.replied || 0 },
              ]}
              barSize={40}
            >
              <XAxis dataKey="name" tick={{ fill: '#6b7280', fontSize: 12 }} axisLine={false} tickLine={false} />
              <YAxis tick={{ fill: '#6b7280', fontSize: 12 }} axisLine={false} tickLine={false} />
              <Tooltip
                contentStyle={{ background: '#1f2937', border: '1px solid #374151', borderRadius: 8 }}
                itemStyle={{ color: '#d1d5db' }}
              />
              <Bar dataKey="count" fill="#4f46e5" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* Recent Leads */}
      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-sm font-semibold text-gray-300">Recent Leads</h2>
          <Link to="/leads" className="text-xs text-brand-400 hover:text-brand-300 flex items-center gap-1">
            View all <ArrowUpRight size={12} />
          </Link>
        </div>
        {stats.recent_leads?.length ? (
          <div className="divide-y divide-gray-800">
            {stats.recent_leads.map((lead) => (
              <Link
                key={lead.id}
                to={`/leads/${lead.id}`}
                className="flex items-center justify-between py-3 hover:bg-gray-800/50 -mx-5 px-5 transition-colors"
              >
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-white truncate">{lead.business_name}</p>
                  <p className="text-xs text-gray-500 mt-0.5">
                    {lead.industry || 'Unknown industry'} · {lead.city || 'Unknown location'}
                  </p>
                </div>
                <div className="flex items-center gap-3 ml-4">
                  <div className="w-24">
                    <ScoreBar score={lead.score} />
                  </div>
                  <StatusBadge status={lead.status} />
                  <span className="text-xs text-gray-600 w-20 text-right">
                    {lead.created_at
                      ? formatDistanceToNow(new Date(lead.created_at), { addSuffix: true })
                      : '—'}
                  </span>
                </div>
              </Link>
            ))}
          </div>
        ) : (
          <p className="text-sm text-gray-600 text-center py-8">
            No leads yet.{' '}
            <Link to="/find" className="text-brand-400 hover:underline">Find your first leads →</Link>
          </p>
        )}
      </div>
    </div>
  )
}

function PageLoader() {
  return (
    <div className="p-6 space-y-6 animate-pulse">
      <div className="h-8 bg-gray-800 rounded w-48" />
      <div className="grid grid-cols-4 gap-4">
        {[...Array(4)].map((_, i) => (
          <div key={i} className="card h-24 bg-gray-800" />
        ))}
      </div>
    </div>
  )
}
