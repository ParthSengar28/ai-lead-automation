import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import {
  Plus, Search, Filter, Globe, Mail, Phone,
  ArrowUpRight, Trash2, ChevronLeft, ChevronRight
} from 'lucide-react'
import toast from 'react-hot-toast'
import { getLeads, deleteLead, updateLead, createLead } from '../services/api'
import { StatusBadge, ALL_STATUSES } from '../components/StatusBadge'
import ServiceTag from '../components/ServiceTag'
import ScoreBar from '../components/ScoreBar'

export default function Leads() {
  const qc = useQueryClient()
  const [search, setSearch] = useState('')
  const [status, setStatus] = useState('')
  const [page, setPage] = useState(1)
  const [showAdd, setShowAdd] = useState(false)

  const { data, isLoading } = useQuery({
    queryKey: ['leads', search, status, page],
    queryFn: () => getLeads({ search, status, page, limit: 20 }),
    keepPreviousData: true,
  })

  const deleteMutation = useMutation({
    mutationFn: deleteLead,
    onSuccess: () => { qc.invalidateQueries(['leads']); toast.success('Lead deleted') },
    onError: (e) => toast.error(e.message),
  })

  const updateMutation = useMutation({
    mutationFn: ({ id, data }) => updateLead(id, data),
    onSuccess: () => qc.invalidateQueries(['leads']),
  })

  const leads = data?.results || []
  const total = data?.total || 0
  const totalPages = Math.ceil(total / 20)

  return (
    <div className="p-6 space-y-4">
      {/* Header */}
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-white">CRM — Leads</h1>
          <p className="text-gray-400 text-sm mt-0.5">{total} total leads</p>
        </div>
        <button className="btn-primary" onClick={() => setShowAdd(true)}>
          <Plus size={15} /> Add Lead
        </button>
      </div>

      {/* Filters */}
      <div className="flex gap-3 flex-wrap">
        <div className="relative flex-1 min-w-[200px]">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
          <input
            className="input pl-9"
            placeholder="Search by name, email, city…"
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
          />
        </div>
        <select
          className="input w-44"
          value={status}
          onChange={(e) => { setStatus(e.target.value); setPage(1) }}
        >
          <option value="">All statuses</option>
          {ALL_STATUSES.map((s) => (
            <option key={s.value} value={s.value}>{s.label}</option>
          ))}
        </select>
      </div>

      {/* Table */}
      <div className="card p-0 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-gray-800">
                {['Business', 'Industry / City', 'Score', 'Services', 'Status', 'Contact', ''].map((h) => (
                  <th key={h} className="text-left text-xs text-gray-500 uppercase tracking-wide px-4 py-3 font-medium">
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-800">
              {isLoading ? (
                [...Array(8)].map((_, i) => (
                  <tr key={i}>
                    {[...Array(7)].map((_, j) => (
                      <td key={j} className="px-4 py-3">
                        <div className="h-4 bg-gray-800 rounded animate-pulse w-24" />
                      </td>
                    ))}
                  </tr>
                ))
              ) : leads.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-12 text-center text-gray-500">
                    No leads found.{' '}
                    <Link to="/find" className="text-brand-400 hover:underline">Find leads →</Link>
                  </td>
                </tr>
              ) : (
                leads.map((lead) => (
                  <tr key={lead.id} className="hover:bg-gray-800/40 transition-colors">
                    <td className="px-4 py-3">
                      <Link to={`/leads/${lead.id}`} className="font-medium text-white hover:text-brand-400 flex items-center gap-1">
                        {lead.business_name}
                        <ArrowUpRight size={12} className="opacity-0 group-hover:opacity-100" />
                      </Link>
                      {lead.website && (
                        <a href={lead.website} target="_blank" rel="noreferrer"
                          className="text-xs text-gray-500 hover:text-gray-400 flex items-center gap-1 mt-0.5">
                          <Globe size={10} /> website
                        </a>
                      )}
                    </td>
                    <td className="px-4 py-3 text-gray-400 text-xs">
                      <div>{lead.industry || '—'}</div>
                      <div className="text-gray-600">{lead.city || '—'}</div>
                    </td>
                    <td className="px-4 py-3 w-32">
                      <ScoreBar score={lead.score} />
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex flex-wrap gap-1">
                        {(lead.suggested_services || []).slice(0, 2).map((s) => (
                          <ServiceTag key={s} service={s} />
                        ))}
                        {(lead.suggested_services || []).length > 2 && (
                          <span className="badge bg-gray-700 text-gray-400">
                            +{lead.suggested_services.length - 2}
                          </span>
                        )}
                      </div>
                    </td>
                    <td className="px-4 py-3">
                      <select
                        className="bg-transparent text-xs border-0 p-0 focus:outline-none cursor-pointer"
                        value={lead.status}
                        onChange={(e) => updateMutation.mutate({ id: lead.id, data: { status: e.target.value } })}
                        onClick={(e) => e.stopPropagation()}
                      >
                        {ALL_STATUSES.map((s) => (
                          <option key={s.value} value={s.value}>{s.label}</option>
                        ))}
                      </select>
                      <div className="mt-1"><StatusBadge status={lead.status} /></div>
                    </td>
                    <td className="px-4 py-3 text-xs text-gray-500">
                      {lead.email && (
                        <div className="flex items-center gap-1 truncate max-w-[140px]">
                          <Mail size={10} />{lead.email}
                        </div>
                      )}
                      {lead.phone && (
                        <div className="flex items-center gap-1">
                          <Phone size={10} />{lead.phone}
                        </div>
                      )}
                    </td>
                    <td className="px-4 py-3">
                      <div className="flex items-center gap-1">
                        <Link to={`/leads/${lead.id}`} className="btn-ghost text-xs py-1 px-2">
                          View
                        </Link>
                        <button
                          className="btn-ghost text-red-400 hover:text-red-300 text-xs py-1 px-2"
                          onClick={() => {
                            if (confirm(`Delete ${lead.business_name}?`))
                              deleteMutation.mutate(lead.id)
                          }}
                        >
                          <Trash2 size={13} />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Pagination */}
        {totalPages > 1 && (
          <div className="flex items-center justify-between px-4 py-3 border-t border-gray-800">
            <span className="text-xs text-gray-500">
              Page {page} of {totalPages} · {total} leads
            </span>
            <div className="flex gap-2">
              <button className="btn-ghost" disabled={page === 1} onClick={() => setPage(p => p - 1)}>
                <ChevronLeft size={15} />
              </button>
              <button className="btn-ghost" disabled={page === totalPages} onClick={() => setPage(p => p + 1)}>
                <ChevronRight size={15} />
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Add Lead Modal */}
      {showAdd && <AddLeadModal onClose={() => setShowAdd(false)} />}
    </div>
  )
}

function AddLeadModal({ onClose }) {
  const qc = useQueryClient()
  const [form, setForm] = useState({
    business_name: '', email: '', phone: '', website: '',
    city: '', industry: '', description: '', notes: '',
  })

  const mutation = useMutation({
    mutationFn: createLead,
    onSuccess: () => {
      qc.invalidateQueries(['leads'])
      qc.invalidateQueries(['stats'])
      toast.success('Lead added!')
      onClose()
    },
    onError: (e) => toast.error(e.message),
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    mutation.mutate(form)
  }

  return (
    <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
      <div className="bg-gray-900 border border-gray-800 rounded-xl w-full max-w-lg p-6">
        <h2 className="text-lg font-semibold text-white mb-4">Add Lead Manually</h2>
        <form onSubmit={handleSubmit} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <div>
              <label className="text-xs text-gray-400 block mb-1">Business Name *</label>
              <input className="input" required value={form.business_name}
                onChange={(e) => setForm({ ...form, business_name: e.target.value })} />
            </div>
            <div>
              <label className="text-xs text-gray-400 block mb-1">Email</label>
              <input className="input" type="email" value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })} />
            </div>
            <div>
              <label className="text-xs text-gray-400 block mb-1">Phone</label>
              <input className="input" value={form.phone}
                onChange={(e) => setForm({ ...form, phone: e.target.value })} />
            </div>
            <div>
              <label className="text-xs text-gray-400 block mb-1">Website</label>
              <input className="input" value={form.website}
                onChange={(e) => setForm({ ...form, website: e.target.value })} />
            </div>
            <div>
              <label className="text-xs text-gray-400 block mb-1">City</label>
              <input className="input" value={form.city}
                onChange={(e) => setForm({ ...form, city: e.target.value })} />
            </div>
            <div>
              <label className="text-xs text-gray-400 block mb-1">Industry</label>
              <input className="input" value={form.industry}
                onChange={(e) => setForm({ ...form, industry: e.target.value })} />
            </div>
          </div>
          <div>
            <label className="text-xs text-gray-400 block mb-1">Description / Notes</label>
            <textarea className="input h-20 resize-none" value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })} />
          </div>
          <div className="flex justify-end gap-3 pt-2">
            <button type="button" className="btn-secondary" onClick={onClose}>Cancel</button>
            <button type="submit" className="btn-primary" disabled={mutation.isPending}>
              {mutation.isPending ? 'Adding…' : 'Add Lead'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
