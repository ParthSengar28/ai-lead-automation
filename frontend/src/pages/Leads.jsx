import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import {
  Plus, Search, Globe, Mail, Phone,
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
  const [page, setPage]     = useState(1)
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

  const leads      = data?.results || []
  const total      = data?.total || 0
  const totalPages = Math.ceil(total / 20)

  return (
    <div className="page-padding space-y-4">

      {/* Header */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl sm:text-2xl font-bold text-white">CRM — Leads</h1>
          <p className="text-gray-400 text-sm mt-0.5">{total} total leads</p>
        </div>
        <button className="btn-primary w-full sm:w-auto" onClick={() => setShowAdd(true)}>
          <Plus size={15} /> Add Lead
        </button>
      </div>

      {/* Filters */}
      <div className="flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search size={15} className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-500" />
          <input
            className="input pl-9"
            placeholder="Search by name, email, city…"
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1) }}
          />
        </div>
        <select
          className="input sm:w-44"
          value={status}
          onChange={(e) => { setStatus(e.target.value); setPage(1) }}
        >
          <option value="">All statuses</option>
          {ALL_STATUSES.map((s) => (
            <option key={s.value} value={s.value}>{s.label}</option>
          ))}
        </select>
      </div>

      {/* ── Desktop Table (hidden on mobile) ── */}
      <div className="hidden md:block card p-0 overflow-hidden">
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
                [...Array(6)].map((_, i) => (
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
              ) : leads.map((lead) => (
                <tr key={lead.id} className="hover:bg-gray-800/40 transition-colors">
                  <td className="px-4 py-3">
                    <Link to={`/leads/${lead.id}`} className="font-medium text-white hover:text-brand-400 flex items-center gap-1">
                      {lead.business_name}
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
                      className="bg-transparent text-xs border-0 p-0 focus:outline-none cursor-pointer text-gray-300"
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
                        onClick={() => { if (confirm(`Delete ${lead.business_name}?`)) deleteMutation.mutate(lead.id) }}
                      >
                        <Trash2 size={13} />
                      </button>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
        {totalPages > 1 && <Pagination page={page} totalPages={totalPages} total={total} setPage={setPage} />}
      </div>

      {/* ── Mobile Card List (hidden on desktop) ── */}
      <div className="md:hidden space-y-3">
        {isLoading ? (
          [...Array(5)].map((_, i) => (
            <div key={i} className="card animate-pulse h-28 bg-gray-800" />
          ))
        ) : leads.length === 0 ? (
          <div className="card text-center py-10 text-gray-500">
            No leads found.{' '}
            <Link to="/find" className="text-brand-400 hover:underline">Find leads →</Link>
          </div>
        ) : leads.map((lead) => (
          <div key={lead.id} className="card space-y-3">
            {/* Top row */}
            <div className="flex items-start justify-between gap-2">
              <div className="flex-1 min-w-0">
                <Link to={`/leads/${lead.id}`}
                  className="font-semibold text-white hover:text-brand-400 text-sm truncate block">
                  {lead.business_name}
                </Link>
                <p className="text-xs text-gray-500 mt-0.5 truncate">
                  {lead.industry || '—'} · {lead.city || '—'}
                </p>
              </div>
              <StatusBadge status={lead.status} />
            </div>

            {/* Score + services */}
            <div className="flex items-center gap-3">
              <div className="w-24 shrink-0">
                <ScoreBar score={lead.score} />
              </div>
              <div className="flex flex-wrap gap-1 min-w-0">
                {(lead.suggested_services || []).slice(0, 2).map((s) => (
                  <ServiceTag key={s} service={s} />
                ))}
                {(lead.suggested_services || []).length > 2 && (
                  <span className="badge bg-gray-700 text-gray-400">
                    +{lead.suggested_services.length - 2}
                  </span>
                )}
              </div>
            </div>

            {/* Contact info */}
            {(lead.email || lead.phone) && (
              <div className="text-xs text-gray-500 space-y-0.5">
                {lead.email && (
                  <div className="flex items-center gap-1 truncate">
                    <Mail size={10} className="shrink-0" />{lead.email}
                  </div>
                )}
                {lead.phone && (
                  <div className="flex items-center gap-1">
                    <Phone size={10} className="shrink-0" />{lead.phone}
                  </div>
                )}
              </div>
            )}

            {/* Actions */}
            <div className="flex gap-2 pt-1">
              <Link to={`/leads/${lead.id}`} className="btn-secondary text-xs flex-1">
                <ArrowUpRight size={13} /> View
              </Link>
              <select
                className="input text-xs flex-1"
                value={lead.status}
                onChange={(e) => updateMutation.mutate({ id: lead.id, data: { status: e.target.value } })}
              >
                {ALL_STATUSES.map((s) => (
                  <option key={s.value} value={s.value}>{s.label}</option>
                ))}
              </select>
              <button
                className="btn-ghost text-red-400 hover:text-red-300 px-3"
                onClick={() => { if (confirm(`Delete ${lead.business_name}?`)) deleteMutation.mutate(lead.id) }}
              >
                <Trash2 size={15} />
              </button>
            </div>
          </div>
        ))}
        {totalPages > 1 && (
          <div className="card">
            <Pagination page={page} totalPages={totalPages} total={total} setPage={setPage} />
          </div>
        )}
      </div>

      {showAdd && <AddLeadModal onClose={() => setShowAdd(false)} />}
    </div>
  )
}

function Pagination({ page, totalPages, total, setPage }) {
  return (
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
  )
}

function AddLeadModal({ onClose }) {
  const qc = useQueryClient()
  const [form, setForm] = useState({
    business_name: '', email: '', phone: '', website: '',
    city: '', industry: '', description: '',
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

  return (
    <div className="fixed inset-0 bg-black/60 flex items-end sm:items-center justify-center z-50 p-0 sm:p-4">
      <div className="bg-gray-900 border border-gray-800 rounded-t-2xl sm:rounded-xl w-full sm:max-w-lg p-5 sm:p-6 max-h-[90vh] overflow-y-auto">
        <h2 className="text-lg font-semibold text-white mb-4">Add Lead Manually</h2>
        <form onSubmit={(e) => { e.preventDefault(); mutation.mutate(form) }} className="space-y-3">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            {[
              { label: 'Business Name *', key: 'business_name', required: true },
              { label: 'Email',           key: 'email',         type: 'email' },
              { label: 'Phone',           key: 'phone' },
              { label: 'Website',         key: 'website' },
              { label: 'City',            key: 'city' },
              { label: 'Industry',        key: 'industry' },
            ].map(({ label, key, type = 'text', required }) => (
              <div key={key}>
                <label className="text-xs text-gray-400 block mb-1">{label}</label>
                <input
                  className="input"
                  type={type}
                  required={required}
                  value={form[key]}
                  onChange={(e) => setForm({ ...form, [key]: e.target.value })}
                />
              </div>
            ))}
          </div>
          <div>
            <label className="text-xs text-gray-400 block mb-1">Description</label>
            <textarea
              className="input h-20 resize-none"
              value={form.description}
              onChange={(e) => setForm({ ...form, description: e.target.value })}
            />
          </div>
          <div className="flex gap-3 pt-2">
            <button type="button" className="btn-secondary flex-1" onClick={onClose}>Cancel</button>
            <button type="submit" className="btn-primary flex-1" disabled={mutation.isPending}>
              {mutation.isPending ? 'Adding…' : 'Add Lead'}
            </button>
          </div>
        </form>
      </div>
    </div>
  )
}
