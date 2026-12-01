import axios from 'axios'

// In production (Vercel), VITE_API_URL is set to the Render backend URL
// In development, Vite proxies /api to localhost:8000
const BASE_URL = import.meta.env.VITE_API_URL || '/api'

const api = axios.create({
  baseURL: BASE_URL,
  timeout: 30000,
})

api.interceptors.response.use(
  (res) => res.data,
  (err) => {
    const msg = err.response?.data?.detail || err.message || 'Request failed'
    return Promise.reject(new Error(msg))
  }
)

// --- Leads ---
export const getLeads = (params) => api.get('/leads/', { params })
export const getLead = (id) => api.get(`/leads/${id}`)
export const createLead = (data) => api.post('/leads/', data)
export const updateLead = (id, data) => api.patch(`/leads/${id}`, data)
export const deleteLead = (id) => api.delete(`/leads/${id}`)

// --- Stats ---
export const getStats = () => api.get('/leads/stats')

// --- Search ---
export const startSearch = (data) => api.post('/leads/search/start', data)
export const getSearchJob = (jobId) => api.get(`/leads/search/job/${jobId}`)

// --- Email ---
export const draftEmail = (data) => api.post('/leads/email/draft', data)
// data shape: { lead_id, services?: string[], service_focus?: string, keywords?: string[], regenerate?: bool }
export const updateEmailDraft = (id, data) => api.patch(`/leads/email/${id}`, data)
export const sendEmail = (emailId) => api.post(`/leads/email/${emailId}/send`)

// --- Website Scraping ---
export const scrapeLeadWebsite = (leadId) => api.post(`/leads/${leadId}/scrape`)

// --- Activity ---
export const addActivity = (leadId, data) => api.post(`/leads/${leadId}/activity`, data)
