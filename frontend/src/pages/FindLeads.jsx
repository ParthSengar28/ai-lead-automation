import { useState, useEffect, useRef } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import {
  Search, MapPin, Briefcase, Loader2, CheckCircle,
  AlertCircle, Sparkles, Users, ArrowRight, Clock
} from 'lucide-react'
import toast from 'react-hot-toast'
import { startSearch, getSearchJob } from '../services/api'

const PRESET_QUERIES = [
  { label: 'Restaurants',     query: 'restaurant',          icon: '🍽️' },
  { label: 'Dental Clinics',  query: 'dental clinic',        icon: '🦷' },
  { label: 'Hair Salons',     query: 'hair salon',           icon: '💇' },
  { label: 'Gyms & Fitness',  query: 'gym fitness center',   icon: '💪' },
  { label: 'Real Estate',     query: 'real estate agency',   icon: '🏠' },
  { label: 'Law Firms',       query: 'law firm',             icon: '⚖️' },
  { label: 'Hotels',          query: 'hotel',                icon: '🏨' },
  { label: 'Startups',        query: 'technology startup',   icon: '🚀' },
  { label: 'Photography',     query: 'photographer studio',  icon: '📷' },
  { label: 'Interior Design', query: 'interior design',      icon: '🛋️' },
]

// Rotating status messages shown while searching
const SEARCHING_MESSAGES = [
  'Contacting Google Places…',
  'Fetching business listings…',
  'Scraping websites for emails…',
  'Analysing each business…',
  'Scoring leads…',
  'Almost there…',
]

export default function FindLeads() {
  const qc = useQueryClient()
  const [query, setQuery]           = useState('')
  const [location, setLocation]     = useState('')
  const [maxResults, setMaxResults] = useState(20)
  const [job, setJob]               = useState(null)       // current job data
  const [elapsed, setElapsed]       = useState(0)          // seconds since search started
  const [msgIndex, setMsgIndex]     = useState(0)          // rotating message index
  const pollRef   = useRef(null)
  const timerRef  = useRef(null)
  const msgRef    = useRef(null)
  const startTime = useRef(null)

  // ── Cleanup all intervals on unmount ──
  useEffect(() => {
    return () => {
      clearInterval(pollRef.current)
      clearInterval(timerRef.current)
      clearInterval(msgRef.current)
    }
  }, [])

  // ── Start polling + timers when a job begins ──
  useEffect(() => {
    if (!job || job.status === 'completed' || job.status === 'failed') {
      clearInterval(pollRef.current)
      clearInterval(timerRef.current)
      clearInterval(msgRef.current)
      return
    }

    // job_id is set on initial response from startSearch ({ job_id, status })
    // subsequent polls return { id, status, leads_found, ... } — normalise here
    const jobId = job.job_id ?? job.id
    if (!jobId) return

    // Poll job status every 2.5 seconds
    pollRef.current = setInterval(async () => {
      try {
        const updated = await getSearchJob(jobId)
        // Preserve job_id field so subsequent polls still work
        setJob({ ...updated, job_id: jobId })
        if (updated.status === 'completed') {
          clearInterval(pollRef.current)
          clearInterval(timerRef.current)
          clearInterval(msgRef.current)
          qc.invalidateQueries(['stats'])
          qc.invalidateQueries(['leads'])
        } else if (updated.status === 'failed') {
          clearInterval(pollRef.current)
          clearInterval(timerRef.current)
          clearInterval(msgRef.current)
        }
      } catch {}
    }, 2500)

    // Elapsed time counter — ticks every second
    startTime.current = Date.now()
    timerRef.current = setInterval(() => {
      setElapsed(Math.floor((Date.now() - startTime.current) / 1000))
    }, 1000)

    // Rotate status messages every 4 seconds
    msgRef.current = setInterval(() => {
      setMsgIndex(i => (i + 1) % SEARCHING_MESSAGES.length)
    }, 4000)

    return () => {
      clearInterval(pollRef.current)
      clearInterval(timerRef.current)
      clearInterval(msgRef.current)
    }
  }, [job?.job_id ?? job?.id, job?.status])

  const searchMutation = useMutation({
    mutationFn: startSearch,
    onSuccess: (data) => {
      setJob(data)
      setElapsed(0)
      setMsgIndex(0)
    },
    onError: (err) => toast.error(err.message),
  })

  const handleSubmit = (e) => {
    e.preventDefault()
    if (!query.trim() || !location.trim()) {
      toast.error('Enter both a business type and location')
      return
    }
    setJob(null)
    setElapsed(0)
    searchMutation.mutate({
      query: query.trim(),
      location: location.trim(),
      max_results: maxResults,
    })
  }

  const isRunning = job?.status === 'running' || searchMutation.isPending

  return (
    <div className="p-6 max-w-3xl mx-auto space-y-6">

      {/* Header */}
      <div>
        <h1 className="text-2xl font-bold text-white flex items-center gap-2">
          <Sparkles size={22} className="text-brand-400" /> Find Leads
        </h1>
        <p className="text-gray-400 text-sm mt-1">
          Discover businesses that need your digital marketing services.
        </p>
      </div>

      {/* Preset buttons */}
      <div>
        <p className="text-xs text-gray-500 uppercase tracking-wide mb-2">Quick presets</p>
        <div className="flex flex-wrap gap-2">
          {PRESET_QUERIES.map(({ label, query: q, icon }) => (
            <button
              key={q}
              onClick={() => setQuery(q)}
              disabled={isRunning}
              className={`text-sm px-3 py-1.5 rounded-lg border transition-colors ${
                query === q
                  ? 'bg-brand-500/20 border-brand-500/50 text-brand-300'
                  : 'bg-gray-800 border-gray-700 text-gray-400 hover:text-gray-200 hover:border-gray-600'
              }`}
            >
              {icon} {label}
            </button>
          ))}
        </div>
      </div>

      {/* Search form */}
      <form onSubmit={handleSubmit} className="card space-y-4">
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="text-xs text-gray-400 mb-1.5 flex items-center gap-1">
              <Briefcase size={12} /> Business Type
            </label>
            <input
              className="input"
              placeholder="e.g. dental clinic, gym, restaurant"
              value={query}
              onChange={(e) => setQuery(e.target.value)}
              disabled={isRunning}
            />
          </div>
          <div>
            <label className="text-xs text-gray-400 mb-1.5 flex items-center gap-1">
              <MapPin size={12} /> Location
            </label>
            <input
              className="input"
              placeholder="e.g. Mumbai, Delhi, Bangalore"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              disabled={isRunning}
            />
          </div>
        </div>

        <div className="flex items-center justify-between">
          <div className="flex items-center gap-3">
            <label className="text-xs text-gray-400">Max results:</label>
            <select
              className="input w-24 text-sm"
              value={maxResults}
              onChange={(e) => setMaxResults(Number(e.target.value))}
              disabled={isRunning}
            >
              <option value={10}>10</option>
              <option value={20}>20</option>
              <option value={40}>40</option>
              <option value={60}>60</option>
            </select>
          </div>
          <button type="submit" className="btn-primary" disabled={isRunning}>
            {isRunning
              ? <><Loader2 size={15} className="animate-spin" /> Searching…</>
              : <><Search size={15} /> Search Leads</>
            }
          </button>
        </div>
      </form>

      {/* ── Live status card ── */}
      {job && (
        <div className={`card border transition-all ${
          job.status === 'completed' ? 'border-green-500/40 bg-green-500/5' :
          job.status === 'failed'    ? 'border-red-500/40 bg-red-500/5'    :
                                       'border-brand-500/40 bg-brand-500/5'
        }`}>

          {/* RUNNING */}
          {job.status === 'running' && (
            <div className="space-y-3">
              <div className="flex items-center gap-3">
                <Loader2 size={20} className="animate-spin text-brand-400 shrink-0" />
                <div className="flex-1">
                  <p className="text-sm font-medium text-brand-300">
                    Searching for <strong>{job.query}</strong> in <strong>{job.location}</strong>
                  </p>
                  <p className="text-xs text-gray-500 mt-0.5 transition-all">
                    {SEARCHING_MESSAGES[msgIndex]}
                  </p>
                </div>
                <div className="flex items-center gap-1 text-xs text-gray-500 shrink-0">
                  <Clock size={11} />
                  {elapsed}s
                </div>
              </div>

              {/* Animated progress bar */}
              <div className="w-full bg-gray-800 rounded-full h-1.5 overflow-hidden">
                <div
                  className="h-full bg-brand-500 rounded-full animate-pulse"
                  style={{ width: `${Math.min(90, elapsed * 4)}%`, transition: 'width 1s ease' }}
                />
              </div>

              <p className="text-xs text-gray-600">
                This usually takes 10–30 seconds. Leads are saved to CRM as they're found.
              </p>
            </div>
          )}

          {/* COMPLETED */}
          {job.status === 'completed' && (
            <div className="space-y-3">
              <div className="flex items-start gap-3">
                <CheckCircle size={20} className="text-green-400 shrink-0 mt-0.5" />
                <div className="flex-1">
                  <p className="text-sm font-semibold text-green-300">
                    Search complete
                  </p>
                  <p className="text-xs text-gray-400 mt-0.5">
                    Searched for <span className="text-white">{job.query}</span> in{' '}
                    <span className="text-white">{job.location}</span>
                    {elapsed > 0 && <span className="text-gray-600"> · took {elapsed}s</span>}
                  </p>
                </div>
              </div>

              {/* Result count */}
              <div className="flex items-center gap-4">
                <div className="flex items-center gap-2 bg-green-500/10 border border-green-500/20 rounded-lg px-4 py-3 flex-1">
                  <Users size={18} className="text-green-400" />
                  <div>
                    <p className="text-2xl font-bold text-green-400 leading-none">
                      {job.leads_found}
                    </p>
                    <p className="text-xs text-gray-400 mt-0.5">
                      {job.leads_found === 1 ? 'new lead added' : 'new leads added'} to CRM
                    </p>
                  </div>
                </div>

                {job.leads_found > 0 && (
                  <Link
                    to="/leads"
                    className="btn-primary whitespace-nowrap"
                  >
                    View in CRM <ArrowRight size={14} />
                  </Link>
                )}
              </div>

              {job.leads_found === 0 && (
                <p className="text-xs text-gray-500">
                  No new leads — these businesses may already be in your CRM, or no results
                  were returned for this search. Try a different business type or location.
                </p>
              )}
            </div>
          )}

          {/* FAILED */}
          {job.status === 'failed' && (
            <div className="flex items-start gap-3">
              <AlertCircle size={20} className="text-red-400 shrink-0 mt-0.5" />
              <div>
                <p className="text-sm font-semibold text-red-300">Search failed</p>
                <p className="text-xs text-gray-400 mt-1">
                  {job.error || 'An unexpected error occurred. Please try again.'}
                </p>
              </div>
            </div>
          )}
        </div>
      )}

      {/* How it works */}
      <div className="card border-dashed border-gray-700">
        <h3 className="text-sm font-semibold text-gray-300 mb-3">How it works</h3>
        <ol className="space-y-2 text-sm text-gray-400">
          <li className="flex gap-2">
            <span className="text-brand-400 font-bold shrink-0">1.</span>
            Enter a business type and city — searches Google Places for real matching businesses
          </li>
          <li className="flex gap-2">
            <span className="text-brand-400 font-bold shrink-0">2.</span>
            Each business website is scanned to extract contact email and check social presence
          </li>
          <li className="flex gap-2">
            <span className="text-brand-400 font-bold shrink-0">3.</span>
            Every lead is scored and analyzed for which services they need most
          </li>
          <li className="flex gap-2">
            <span className="text-brand-400 font-bold shrink-0">4.</span>
            Go to CRM → open a lead → select services + keywords → draft a personalized email
          </li>
        </ol>
        <p className="text-xs text-gray-600 mt-3">
          ℹ️ No Google Places API key set? Demo data is returned so you can explore the full workflow.
        </p>
      </div>

    </div>
  )
}
