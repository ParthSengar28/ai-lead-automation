import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { Mail, Send, Sparkles, ArrowUpRight, RefreshCw } from 'lucide-react'
import toast from 'react-hot-toast'
import axios from 'axios'
import { sendEmail, draftEmail } from '../services/api'
import { EmailStatusBadge } from '../components/StatusBadge'
import { format } from 'date-fns'

// Fetch all emails directly
const getAllEmails = () =>
  axios.get('/api/leads/', { params: { limit: 100 } }).then((r) => {
    const leads = r.data.results || []
    const emails = []
    // We need individual lead detail for email drafts - use leads with email data
    return leads
  })

export default function EmailCenter() {
  const qc = useQueryClient()
  const [filter, setFilter] = useState('all')

  // Load leads, then show those with emails
  const { data: leadsData, isLoading } = useQuery({
    queryKey: ['leads-email-center'],
    queryFn: () => axios.get('/api/leads/', { params: { limit: 100 } }).then(r => r.data),
  })

  const leads = leadsData?.results || []

  const sendMutation = useMutation({
    mutationFn: sendEmail,
    onSuccess: () => {
      toast.success('Email sent!')
      qc.invalidateQueries(['leads-email-center'])
    },
    onError: (e) => toast.error(e.message),
  })

  const draftAllMutation = useMutation({
    mutationFn: async () => {
      const noEmail = leads.filter(l => !l.email)
      // Draft for all leads that have an email but no emails drafted
      const withEmail = leads.filter(l => l.email)
      let count = 0
      for (const lead of withEmail.slice(0, 10)) {
        try {
          await draftEmail({ lead_id: lead.id, regenerate: false })
          count++
        } catch {}
      }
      return count
    },
    onSuccess: (count) => {
      toast.success(`Drafted emails for ${count} leads`)
      qc.invalidateQueries(['leads-email-center'])
    },
  })

  return (
    <div className="p-6 space-y-5">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white flex items-center gap-2">
            <Mail size={22} className="text-brand-400" /> Email Center
          </h1>
          <p className="text-gray-400 text-sm mt-0.5">Manage and send outreach emails to your leads</p>
        </div>
        <button
          className="btn-primary"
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
      <div className="flex gap-2 border-b border-gray-800 pb-0">
        {['all', 'with_email', 'no_email'].map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`text-sm px-4 py-2 border-b-2 -mb-px transition-colors ${
              filter === f ? 'border-brand-500 text-brand-400' : 'border-transparent text-gray-500 hover:text-gray-300'
            }`}
          >
            {f === 'all' ? 'All Leads' : f === 'with_email' ? 'Has Email' : 'Missing Email'}
          </button>
        ))}
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {[...Array(5)].map((_, i) => (
            <div key={i} className="card animate-pulse h-16 bg-gray-800" />
          ))}
        </div>
      ) : (
        <div className="space-y-3">
          {leads
            .filter(l =>
              filter === 'all' ? true :
              filter === 'with_email' ? !!l.email :
              !l.email
            )
            .map((lead) => (
              <LeadEmailRow key={lead.id} lead={lead} onSend={sendMutation.mutate} />
            ))
          }
          {leads.length === 0 && (
            <div className="text-center py-12 text-gray-500">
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
    <div className="card flex items-center justify-between gap-4">
      <div className="flex-1 min-w-0">
        <div className="flex items-center gap-2">
          <Link to={`/leads/${lead.id}`} className="font-medium text-white hover:text-brand-400 flex items-center gap-1 text-sm">
            {lead.business_name} <ArrowUpRight size={12} />
          </Link>
          {lead.status && (
            <span className="text-xs text-gray-500">{lead.status}</span>
          )}
        </div>
        <div className="flex items-center gap-3 mt-0.5">
          {lead.email ? (
            <span className="text-xs text-gray-400 flex items-center gap-1">
              <Mail size={10} /> {lead.email}
            </span>
          ) : (
            <span className="text-xs text-red-400">No email — add one in lead detail</span>
          )}
          {lead.industry && <span className="text-xs text-gray-600">{lead.industry}</span>}
        </div>
      </div>

      <div className="flex items-center gap-2 shrink-0">
        {lead.email ? (
          <>
            <Link to={`/leads/${lead.id}`} className="btn-secondary text-xs py-1.5">
              <Mail size={13} /> View Emails
            </Link>
            <button
              className="btn-primary text-xs py-1.5"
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
          <Link to={`/leads/${lead.id}`} className="btn-ghost text-xs">
            Add email →
          </Link>
        )}
      </div>
    </div>
  )
}
