import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { useQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import {
  Globe,
  Mail,
  Phone,
  MapPin,
  ArrowLeft,
  Sparkles,
  Send,
  RefreshCw,
  Edit3,
  Check,
  X,
  Clock,
  Building2,
  Search,
  Users,
} from "lucide-react";
import toast from "react-hot-toast";
import {
  getLead,
  updateLead,
  draftEmail,
  updateEmailDraft,
  sendEmail,
  addActivity,
  scrapeLeadWebsite,
} from "../services/api";
import {
  StatusBadge,
  EmailStatusBadge,
  ALL_STATUSES,
} from "../components/StatusBadge";
import ServiceTag, { SERVICE_LABELS } from "../components/ServiceTag";
import ScoreBar from "../components/ScoreBar";
import { formatDistanceToNow, format } from "date-fns";

export default function LeadDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const qc = useQueryClient();

  const { data: lead, isLoading } = useQuery({
    queryKey: ["lead", id],
    queryFn: () => getLead(id),
  });

  const updateMutation = useMutation({
    mutationFn: (data) => updateLead(id, data),
    onSuccess: () => {
      qc.invalidateQueries(["lead", id]);
      toast.success("Updated");
    },
    onError: (e) => toast.error(e.message),
  });

  const scrapeMutation = useMutation({
    mutationFn: () => scrapeLeadWebsite(id),
    onSuccess: (result) => {
      // Always refetch lead data so the email field updates immediately
      qc.invalidateQueries(["lead", id]);
      qc.refetchQueries(["lead", id]);
      if (result.emails_found?.length) {
        toast.success(`Found email: ${result.emails_found[0]}`);
      } else if (result.error) {
        // Silent — no email found, don't bother the user with a toast
      }
    },
    onError: () => {}, // silent failure on auto-scrape
  });

  // Auto-scrape: when lead loads and has a website but no email, run scrape automatically
  useEffect(() => {
    if (
      lead &&
      lead.website &&
      !lead.email &&
      !scrapeMutation.isPending &&
      !scrapeMutation.isSuccess &&
      !scrapeMutation.isError
    ) {
      scrapeMutation.mutate();
    }
  }, [lead?.id, lead?.website, lead?.email]);

  if (isLoading) return <div className="p-6 text-gray-400">Loading…</div>;
  if (!lead) return <div className="p-6 text-gray-400">Lead not found</div>;

  return (
    <div className="page-padding space-y-5 max-w-5xl">
      {/* Back + Header */}
      <div>
        <button
          onClick={() => navigate("/leads")}
          className="btn-ghost mb-3 -ml-2"
        >
          <ArrowLeft size={15} /> Back to CRM
        </button>
        <div className="flex flex-col sm:flex-row sm:items-start sm:justify-between gap-3">
          <div>
            <h1 className="text-xl sm:text-2xl font-bold text-white">
              {lead.business_name}
            </h1>
            <div className="flex items-center gap-3 mt-1 flex-wrap">
              {lead.industry && (
                <span className="text-gray-400 text-sm flex items-center gap-1">
                  <Building2 size={13} /> {lead.industry}
                </span>
              )}
              {lead.city && (
                <span className="text-gray-400 text-sm flex items-center gap-1">
                  <MapPin size={13} /> {lead.city}
                </span>
              )}
              <span className="text-gray-600 text-xs">
                Added{" "}
                {lead.created_at
                  ? formatDistanceToNow(new Date(lead.created_at), {
                      addSuffix: true,
                    })
                  : "—"}
              </span>
            </div>
          </div>
          <div className="flex items-center gap-2 flex-wrap">
            <select
              className="input sm:w-44 text-sm"
              value={lead.status}
              onChange={(e) =>
                updateMutation.mutate({ status: e.target.value })
              }
            >
              {ALL_STATUSES.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
            <StatusBadge status={lead.status} />
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
        {/* Left column */}
        <div className="space-y-4">
          {/* Contact Info */}
          <div className="card space-y-3">
            <div className="flex items-center justify-between">
              <h3 className="text-sm font-semibold text-gray-300">
                Contact Info
              </h3>
              {lead.website && !lead.email && (
                scrapeMutation.isPending ? (
                  <span className="text-xs text-cyan-400 flex items-center gap-1">
                    <RefreshCw size={10} className="animate-spin" /> Scanning…
                  </span>
                ) : (
                  <button
                    className="btn-ghost text-xs text-gray-500 hover:text-cyan-400"
                    onClick={() => scrapeMutation.mutate()}
                    title="Retry scanning website for email"
                  >
                    <Search size={11} /> Retry
                  </button>
                )
              )}
            </div>
            <ContactField
              icon={Mail}
              label="Email"
              value={lead.email}
              editable
              onSave={(v) => updateMutation.mutate({ email: v })}
            />
            <ContactField
              icon={Phone}
              label="Phone"
              value={lead.phone}
              editable
              onSave={(v) => updateMutation.mutate({ phone: v })}
            />
            <ContactField
              icon={Users}
              label="Contact Name"
              value={lead.contact_name}
              editable
              onSave={(v) => updateMutation.mutate({ contact_name: v })}
              placeholder="Verified contact person…"
            />
            {lead.website && (
              <div className="flex items-center gap-2 text-sm">
                <Globe size={14} className="text-gray-500 shrink-0" />
                <a
                  href={lead.website}
                  target="_blank"
                  rel="noreferrer"
                  className="text-brand-400 hover:underline truncate"
                >
                  {lead.website}
                </a>
              </div>
            )}
            {lead.address && (
              <div className="flex items-start gap-2 text-sm text-gray-400">
                <MapPin size={14} className="text-gray-500 shrink-0 mt-0.5" />
                {lead.address}
              </div>
            )}
          </div>

          {/* Score */}
          <div className="card">
            <h3 className="text-sm font-semibold text-gray-300 mb-3">
              Lead Score
            </h3>
            <div className="text-3xl font-bold text-white mb-2">
              {Math.round(lead.score || 0)}
              <span className="text-gray-500 text-lg">/100</span>
            </div>
            <ScoreBar score={lead.score} showLabel={false} />
          </div>

          {/* Services */}
          <div className="card">
            <h3 className="text-sm font-semibold text-gray-300 mb-3">
              Suggested Services
            </h3>
            <div className="flex flex-wrap gap-2">
              {(lead.suggested_services || []).map((s) => (
                <ServiceTag key={s} service={s} />
              ))}
            </div>
          </div>

          {/* Needs */}
          {lead.needs_identified?.length > 0 && (
            <div className="card">
              <h3 className="text-sm font-semibold text-gray-300 mb-3">
                Identified Needs
              </h3>
              <ul className="space-y-2">
                {lead.needs_identified.map((need, i) => (
                  <li key={i} className="text-xs text-gray-400 flex gap-2">
                    <span className="text-brand-400 mt-0.5">•</span> {need}
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Notes */}
          <NotesField
            value={lead.notes}
            onSave={(v) => updateMutation.mutate({ notes: v })}
          />
        </div>

        {/* Right column — Emails + Activity */}
        <div className="lg:col-span-2 space-y-4">
          <EmailSection lead={lead} />
          <ActivitySection activities={lead.activities || []} leadId={id} />
        </div>
      </div>
    </div>
  );
}

// ----- Email Section -----
function EmailSection({ lead }) {
  const qc = useQueryClient();
  const [selectedServices, setSelectedServices] = useState(
    lead.suggested_services?.slice(0, 1) || [],
  );
  const [keywords, setKeywords] = useState([]);
  const [keywordInput, setKeywordInput] = useState("");
  const [editingId, setEditingId] = useState(null);
  const [editContent, setEditContent] = useState({});

  const toggleService = (svc) => {
    setSelectedServices((prev) =>
      prev.includes(svc) ? prev.filter((s) => s !== svc) : [...prev, svc],
    );
  };

  const addKeyword = () => {
    const kw = keywordInput.trim();
    if (kw && !keywords.includes(kw)) {
      setKeywords((prev) => [...prev, kw]);
    }
    setKeywordInput("");
  };

  const removeKeyword = (kw) =>
    setKeywords((prev) => prev.filter((k) => k !== kw));

  const draftMutation = useMutation({
    mutationFn: (data) => draftEmail(data),
    onSuccess: () => {
      qc.invalidateQueries(["lead", String(lead.id)]);
      toast.success("Email drafted!");
    },
    onError: (e) => toast.error(e.message),
  });

  const saveMutation = useMutation({
    mutationFn: ({ emailId, data }) => updateEmailDraft(emailId, data),
    onSuccess: () => {
      qc.invalidateQueries(["lead", String(lead.id)]);
      setEditingId(null);
      toast.success("Saved");
    },
  });

  const sendMutation = useMutation({
    mutationFn: (emailId) => sendEmail(emailId),
    onSuccess: () => {
      qc.invalidateQueries(["lead", String(lead.id)]);
      toast.success("Email sent!");
    },
    onError: (e) => toast.error(e.message),
  });

  const handleDraft = () => {
    draftMutation.mutate({
      lead_id: lead.id,
      services: selectedServices.length ? selectedServices : null,
      service_focus: selectedServices[0] || null,
      keywords: keywords.length ? keywords : null,
      regenerate: true,
    });
  };

  const emails = lead.emails || [];

  return (
    <div className="card space-y-4">
      <h3 className="text-sm font-semibold text-gray-300">Email Outreach</h3>

      {/* Service selector */}
      <div className="bg-gray-800/60 rounded-lg p-4 space-y-4">
        {/* Services checkboxes */}
        <div>
          <p className="text-xs text-gray-400 mb-2 flex items-center gap-1">
            <Sparkles size={11} className="text-brand-400" />
            Select services to pitch
            <span className="text-gray-600 ml-1">
              (first selected = primary focus)
            </span>
          </p>
          <div className="flex flex-wrap gap-2">
            {Object.entries(SERVICE_LABELS).map(([key, { label, color }]) => {
              const active = selectedServices.includes(key);
              const isPrimary = selectedServices[0] === key;
              return (
                <button
                  key={key}
                  onClick={() => toggleService(key)}
                  className={`text-xs px-2.5 py-1 rounded-full border transition-all ${
                    active
                      ? `${color} border-current font-medium`
                      : "bg-gray-700 text-gray-500 border-gray-700 hover:border-gray-500 hover:text-gray-300"
                  }`}
                >
                  {isPrimary && active && <span className="mr-1">★</span>}
                  {label}
                </button>
              );
            })}
          </div>
          {selectedServices.length > 0 && (
            <p className="text-xs text-gray-600 mt-1.5">
              Primary:{" "}
              <span className="text-brand-400">
                {SERVICE_LABELS[selectedServices[0]]?.label}
              </span>
              {selectedServices.length > 1 && (
                <span>
                  {" "}
                  · Supporting:{" "}
                  {selectedServices
                    .slice(1)
                    .map((s) => SERVICE_LABELS[s]?.label)
                    .join(", ")}
                </span>
              )}
            </p>
          )}
        </div>

        {/* Keywords input */}
        <div>
          <p className="text-xs text-gray-400 mb-2">
            Custom keywords
            <span className="text-gray-600 ml-1">
              — specific gaps you've noticed (e.g. "chatbot", "booking system",
              "WhatsApp")
            </span>
          </p>
          <div className="flex gap-2">
            <input
              className="input text-xs flex-1 py-1.5"
              placeholder='e.g. "no booking system", "chatbot", "WhatsApp button"'
              value={keywordInput}
              onChange={(e) => setKeywordInput(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter") {
                  e.preventDefault();
                  addKeyword();
                }
              }}
            />
            <button
              className="btn-secondary text-xs py-1.5 px-3"
              onClick={addKeyword}
              disabled={!keywordInput.trim()}
            >
              Add
            </button>
          </div>
          {keywords.length > 0 && (
            <div className="flex flex-wrap gap-1.5 mt-2">
              {keywords.map((kw) => (
                <span
                  key={kw}
                  className="inline-flex items-center gap-1 bg-amber-500/15 text-amber-400 border border-amber-500/30 text-xs px-2 py-0.5 rounded-full"
                >
                  {kw}
                  <button
                    onClick={() => removeKeyword(kw)}
                    className="hover:text-red-400 ml-0.5"
                  >
                    <X size={10} />
                  </button>
                </span>
              ))}
            </div>
          )}
        </div>

        {/* Draft button */}
        <div className="flex justify-end">
          <button
            className="btn-primary"
            onClick={handleDraft}
            disabled={draftMutation.isPending || selectedServices.length === 0}
          >
            {draftMutation.isPending ? (
              <>
                <RefreshCw size={14} className="animate-spin" /> Drafting…
              </>
            ) : (
              <>
                <Sparkles size={14} /> Draft Email
              </>
            )}
          </button>
        </div>

        {selectedServices.length === 0 && (
          <p className="text-xs text-amber-500 text-center -mt-1">
            Select at least one service above to draft
          </p>
        )}
      </div>

      {/* Drafted emails */}
      {emails.length === 0 && (
        <p className="text-sm text-gray-600 text-center py-4">
          No emails yet — select services above and click Draft Email.
        </p>
      )}

      <div className="space-y-3">
        {emails.map((email) => (
          <div key={email.id} className="bg-gray-800 rounded-lg p-4 space-y-2">
            <div className="flex items-start justify-between gap-2">
              <div className="flex-1">
                {editingId === email.id ? (
                  <input
                    className="input text-sm mb-2"
                    value={editContent.subject ?? email.subject}
                    onChange={(e) =>
                      setEditContent({
                        ...editContent,
                        subject: e.target.value,
                      })
                    }
                  />
                ) : (
                  <p className="text-sm font-medium text-white">
                    {email.subject}
                  </p>
                )}
              </div>
              <div className="flex items-center gap-1 shrink-0">
                <EmailStatusBadge status={email.status} />
                {editingId === email.id ? (
                  <>
                    <button
                      className="btn-ghost text-green-400 py-1 px-2"
                      onClick={() =>
                        saveMutation.mutate({
                          emailId: email.id,
                          data: editContent,
                        })
                      }
                    >
                      <Check size={13} />
                    </button>
                    <button
                      className="btn-ghost text-gray-400 py-1 px-2"
                      onClick={() => setEditingId(null)}
                    >
                      <X size={13} />
                    </button>
                  </>
                ) : (
                  <>
                    <button
                      className="btn-ghost py-1 px-2"
                      onClick={() => {
                        setEditingId(email.id);
                        setEditContent({});
                      }}
                    >
                      <Edit3 size={13} />
                    </button>
                    {email.status === "draft" && lead.email && (
                      <button
                        className="btn-primary text-xs py-1 px-2"
                        onClick={() => sendMutation.mutate(email.id)}
                        disabled={sendMutation.isPending}
                      >
                        {sendMutation.isPending ? (
                          <RefreshCw size={12} className="animate-spin" />
                        ) : (
                          <Send size={12} />
                        )}
                        Send
                      </button>
                    )}
                    {email.status === "draft" && !lead.email && (
                      <span className="text-xs text-gray-600">
                        Add email to send
                      </span>
                    )}
                  </>
                )}
              </div>
            </div>

            {editingId === email.id ? (
              <textarea
                className="input text-xs h-56 font-mono resize-none"
                value={editContent.body ?? email.body}
                onChange={(e) =>
                  setEditContent({ ...editContent, body: e.target.value })
                }
              />
            ) : (
              <pre className="text-xs text-gray-400 whitespace-pre-wrap font-sans leading-relaxed max-h-56 overflow-y-auto">
                {email.body}
              </pre>
            )}

            {/* Email meta */}
            <div className="flex items-center gap-3 text-xs text-gray-600 flex-wrap">
              {email.service_focus && (
                <span className="text-gray-500">
                  {email.service_focus.includes("keywords:")
                    ? email.service_focus
                    : `Services: ${email.service_focus}`}
                </span>
              )}
              {email.sent_at && (
                <span className="flex items-center gap-1">
                  <Clock size={10} /> Sent{" "}
                  {format(new Date(email.sent_at), "MMM d, h:mm a")}
                </span>
              )}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ----- Activity -----
function ActivitySection({ activities, leadId }) {
  const qc = useQueryClient();
  const [note, setNote] = useState("");

  const mutation = useMutation({
    mutationFn: (data) => addActivity(leadId, data),
    onSuccess: () => {
      qc.invalidateQueries(["lead", String(leadId)]);
      setNote("");
    },
  });

  return (
    <div className="card space-y-3">
      <h3 className="text-sm font-semibold text-gray-300">Activity Log</h3>

      <div className="flex gap-2">
        <input
          className="input text-sm flex-1"
          placeholder="Add a note…"
          value={note}
          onChange={(e) => setNote(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter" && note.trim()) {
              mutation.mutate({ action: "Note", details: note.trim() });
            }
          }}
        />
        <button
          className="btn-secondary text-sm"
          disabled={!note.trim() || mutation.isPending}
          onClick={() =>
            mutation.mutate({ action: "Note", details: note.trim() })
          }
        >
          Add
        </button>
      </div>

      <div className="space-y-2 max-h-64 overflow-y-auto">
        {activities.length === 0 && (
          <p className="text-xs text-gray-600 text-center py-4">
            No activity yet
          </p>
        )}
        {[...activities].reverse().map((a) => (
          <div key={a.id} className="flex gap-3 text-xs">
            <div className="w-1 bg-brand-500/40 rounded-full shrink-0 mt-1" />
            <div>
              <span className="text-gray-300 font-medium">{a.action}</span>
              {a.details && (
                <span className="text-gray-500"> — {a.details}</span>
              )}
              <div className="text-gray-700 mt-0.5">
                {a.created_at
                  ? format(new Date(a.created_at), "MMM d, h:mm a")
                  : ""}
              </div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}

// ----- Helpers -----
function ContactField({
  icon: Icon,
  label,
  value,
  editable,
  onSave,
  placeholder,
}) {
  const [editing, setEditing] = useState(false);
  const [val, setVal] = useState(value || "");

  if (!editable) {
    return value ? (
      <div className="flex items-center gap-2 text-sm text-gray-300">
        <Icon size={14} className="text-gray-500" /> {value}
      </div>
    ) : null;
  }

  return (
    <div className="flex items-center gap-2">
      <Icon size={14} className="text-gray-500 shrink-0" />
      {editing ? (
        <>
          <input
            className="input text-sm py-1 flex-1"
            value={val}
            onChange={(e) => setVal(e.target.value)}
            autoFocus
          />
          <button
            className="text-green-400"
            onClick={() => {
              onSave(val);
              setEditing(false);
            }}
          >
            <Check size={13} />
          </button>
          <button
            className="text-gray-500"
            onClick={() => {
              setVal(value || "");
              setEditing(false);
            }}
          >
            <X size={13} />
          </button>
        </>
      ) : (
        <button
          className="text-sm text-gray-300 hover:text-brand-400 text-left flex-1"
          onClick={() => setEditing(true)}
        >
          {val || (
            <span className="text-gray-600">
              {placeholder || `Add ${label}…`}
            </span>
          )}
        </button>
      )}
    </div>
  );
}

function NotesField({ value, onSave }) {
  const [editing, setEditing] = useState(false);
  const [val, setVal] = useState(value || "");

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-2">
        <h3 className="text-sm font-semibold text-gray-300">Notes</h3>
        {!editing && (
          <button
            className="btn-ghost text-xs"
            onClick={() => setEditing(true)}
          >
            <Edit3 size={12} /> Edit
          </button>
        )}
      </div>
      {editing ? (
        <>
          <textarea
            className="input text-sm h-24 resize-none"
            value={val}
            onChange={(e) => setVal(e.target.value)}
            autoFocus
          />
          <div className="flex justify-end gap-2 mt-2">
            <button
              className="btn-ghost text-xs"
              onClick={() => setEditing(false)}
            >
              Cancel
            </button>
            <button
              className="btn-primary text-xs py-1"
              onClick={() => {
                onSave(val);
                setEditing(false);
              }}
            >
              Save
            </button>
          </div>
        </>
      ) : (
        <p className="text-sm text-gray-400 whitespace-pre-wrap">
          {val || <span className="text-gray-600">No notes yet</span>}
        </p>
      )}
    </div>
  );
}
