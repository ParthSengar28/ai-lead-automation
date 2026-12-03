import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Mail, Sparkles, ArrowUpRight, RefreshCw } from 'lucide-react'
import toast from 'react-hot-toast'
import axios from 'axios'
import { draftEmail } from '../services/api'

export default function EmailCenter() {
  const qc = useQueryClient()
  const [filter, setFilter] = useState('all')

  const { data: leadsData, isLoading } = useQuery({
    queryKey: ['leads-email-center'],
    queryFn: () => axios.get('/api/leads/', { params: { limit: 100 } }).then(r => r.data),
  })

  const leads = leadsData?.results || []

  const draftAllMutation = useMutation({
    mutationFn: async () => {
      const withEmail = leads.filter(l => l.email)
      let count = 0
      for (const lead of withEmail.slice(0, 10)) {
        try { await draftEmail({ lead_id: lead.id, regenerate: false }); count++ } catch {}
      }
      return count
    },
    onSuccess: (count) => {
      toast.success(`Drafted emails for ${count} leads`)
      qc.invalidateQueries(['leads-email-center'])
    },
  })

  const filtered = leads.filter(l =>
    filter === 'all' ? true : filter === 'with_email' ? !!l.email : !l.email
  )

  return (
    <div className="page-padding space-y-5">

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-white flex items-center gap-2">
            <Mail size={20} className="text-brand-400" /> Email Center
          </h1>
          <p className="text-gray-400 text-sm mt-0.5">Manage outreach emails to your leads</p>
        </div>
        <button
          className="btn-primary w-full sm:w-auto"
          onClick={() => draftAllMutation.mutate()}
          disabled={draftAllMutation.isPending}
        >
          {draftAllMutation.isPending
            ? <><RefreshCw size={15} className="animate-spin" /> Drafting…</>
            : <><Sparkles size={15} /> Batch Draft (top 10)</>
          }
        </button>
      </div>

      {/* Filter tabs */}
      <div className="flex border-b border-gray-800 overflow-x-auto">
        {[
          { key: 'all',        label: 'All Leads' },
          { key: 'with_email', label: 'Has Email' },
          { key: 'no_email',   label: 'Missing Email' },
        ].map(({ key, label }) => (
          <button
            key={key}
            onClick={() => setFilter(key)}
            className={`text-sm px-4 py-2.5 border-b-2 -mb-px transition-colors whitespace-nowrap ${
              filter === key
                ? 'border-brand-500 text-brand-400'
                : 'border-transparent text-gray-500 hover:text-gray-300'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {/* Lead rows */}
      {isLoading ? (
        <div className="space-y-3">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="card animate-pulse h-20 bg-gray-800" />
          ))}
        </div>
      ) : (
        <div className="space-y-3">
          {filtered.map((lead) => <LeadEmailRow key={lead.id} lead={lead} />)}
          {filtered.length === 0 && (
            <div className="card text-center py-10 text-gray-500">
              No leads yet.{' '}
              <Link to="/find" className="text-brand-400 hover:underline">Find leads →</Link>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function LeadEmailRow({ lead }) {
  const qc = useQueryClient()

  const draftMutation = useMutation({
    mutationFn: () => draftEmail({ lead_id: lead.id, regenerate: false }),
    onSuccess: () => {
      toast.success('Email drafted! Open the lead to review and send.')
      qc.invalidateQueries(['leads-email-center'])
    },
    onError: (e) => toast.error(e.message),
  })

  return (
    <div className="card flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
      {/* Lead info */}
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2 flex-wrap">
          <Link
            to={`/leads/${lead.id}`}
            className="font-medium text-white hover:text-brand-400 flex items-center gap-1 text-sm"
          >
            {lead.business_name} <ArrowUpRight size={12} />
          </Link>
          {lead.status && <span className="text-xs text-gray-500">{lead.status}</span>}
        </div>
        <div className="flex flex-wrap items-center gap-2 mt-1">
          {lead.email ? (
            <span className="text-xs text-gray-400 flex items-center gap-1 truncate max-w-[200px]">
              <Mail size={10} className="shrink-0" /> {lead.email}
            </span>
          ) : (
            <span className="text-xs text-red-400">No email — add one in lead detail</span>
          )}
          {lead.industry && <span className="text-xs text-gray-600 truncate">{lead.industry}</span>}
        </div>
      </div>

      {/* Actions */}
      <div className="flex gap-2 sm:shrink-0">
        {lead.email ? (
          <>
            <Link to={`/leads/${lead.id}`} className="btn-secondary text-xs flex-1 sm:flex-none">
              <Mail size={13} /> Emails
            </Link>
            <button
              className="btn-primary text-xs flex-1 sm:flex-none"
              onClick={() => draftMutation.mutate()}
              disabled={draftMutation.isPending}
            >
              {draftMutation.isPending
                ? <><RefreshCw size={12} className="animate-spin" /> Drafting…</>
                : <><Sparkles size={12} /> Draft</>
              }
            </button>
          </>
        ) : (
          <Link to={`/leads/${lead.id}`} className="btn-ghost text-xs w-full sm:w-auto justify-center">
            Add email →
          </Link>
        )}
      </div>
    </div>
  )
}
