import clsx from 'clsx'

const STATUS_CONFIG = {
  new: { label: 'New', cls: 'bg-blue-500/20 text-blue-400 border border-blue-500/30' },
  contacted: { label: 'Contacted', cls: 'bg-yellow-500/20 text-yellow-400 border border-yellow-500/30' },
  replied: { label: 'Replied', cls: 'bg-purple-500/20 text-purple-400 border border-purple-500/30' },
  qualified: { label: 'Qualified', cls: 'bg-cyan-500/20 text-cyan-400 border border-cyan-500/30' },
  proposal: { label: 'Proposal', cls: 'bg-orange-500/20 text-orange-400 border border-orange-500/30' },
  closed_won: { label: 'Won ✓', cls: 'bg-green-500/20 text-green-400 border border-green-500/30' },
  closed_lost: { label: 'Lost', cls: 'bg-red-500/20 text-red-400 border border-red-500/30' },
}

const EMAIL_STATUS = {
  draft: { label: 'Draft', cls: 'bg-gray-700 text-gray-400' },
  sent: { label: 'Sent', cls: 'bg-blue-500/20 text-blue-400' },
  opened: { label: 'Opened', cls: 'bg-yellow-500/20 text-yellow-400' },
  replied: { label: 'Replied', cls: 'bg-green-500/20 text-green-400' },
}

export function StatusBadge({ status }) {
  const cfg = STATUS_CONFIG[status] || { label: status, cls: 'bg-gray-700 text-gray-400' }
  return (
    <span className={clsx('badge', cfg.cls)}>{cfg.label}</span>
  )
}

export function EmailStatusBadge({ status }) {
  const cfg = EMAIL_STATUS[status] || { label: status, cls: 'bg-gray-700 text-gray-400' }
  return (
    <span className={clsx('badge', cfg.cls)}>{cfg.label}</span>
  )
}

export const ALL_STATUSES = Object.entries(STATUS_CONFIG).map(([value, { label }]) => ({ value, label }))
