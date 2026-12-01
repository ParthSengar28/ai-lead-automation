const SERVICE_LABELS = {
  web_design: { label: "Web Design", color: "bg-blue-500/20 text-blue-400" },
  ai_chatbot: { label: "AI Chatbot", color: "bg-cyan-500/20 text-cyan-400" },
  ai_automation: {
    label: "AI Automation",
    color: "bg-violet-500/20 text-violet-400",
  },
  seo_content: {
    label: "SEO & Marketing",
    color: "bg-green-500/20 text-green-400",
  },
  lead_generation: {
    label: "Lead Generation",
    color: "bg-orange-500/20 text-orange-400",
  },
  social_media: {
    label: "Social Media",
    color: "bg-pink-500/20 text-pink-400",
  },
  brand_strategy: {
    label: "Branding",
    color: "bg-purple-500/20 text-purple-400",
  },
  video_editing: { label: "Video", color: "bg-red-500/20 text-red-400" },
  graphic_design: {
    label: "Graphics",
    color: "bg-yellow-500/20 text-yellow-400",
  },
};

export default function ServiceTag({ service }) {
  const cfg = SERVICE_LABELS[service] || {
    label: service,
    color: "bg-gray-700 text-gray-400",
  };
  return (
    <span className={`badge text-xs px-2 py-0.5 rounded ${cfg.color}`}>
      {cfg.label}
    </span>
  );
}

export { SERVICE_LABELS };
