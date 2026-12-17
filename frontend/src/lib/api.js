const API_BASE = import.meta.env.VITE_API_URL || "http://localhost:8000";

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    ...options,
    cache: "no-store",
  });
  if (!res.ok) {
    let msg = `Request failed (${res.status})`;
    try {
      const data = await res.json();
      msg = data.detail || JSON.stringify(data);
    } catch {
      // ignore json parse failure
    }
    throw new Error(msg);
  }
  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    return res.json();
  }
  return res;
}

export const api = {
  baseUrl: API_BASE,

  // Projects
  listProjects: () => request("/api/projects"),
  createProject: (payload) =>
    request("/api/projects", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  getProject: (id) => request(`/api/projects/${id}`),
  seedDemoDrawing: (projectId) =>
    request(`/api/projects/${projectId}/seed-demo-drawing`, { method: "POST" }),

  // Drawings & Jobs
  uploadDrawing: (formData) =>
    request("/api/drawings/upload", {
      method: "POST",
      body: formData,
    }),
  getDrawing: (id) => request(`/api/drawings/${id}`),
  reprocessDrawing: (id) => request(`/api/drawings/${id}/reprocess`, { method: "POST" }),
  drawingPageUrl: (drawingId, page) => `${API_BASE}/api/drawings/${drawingId}/page/${page}`,
  listJobs: (projectId) => request(`/api/jobs?project_id=${projectId}`),

  // Elements
  updateElement: (elementDbId, payload) =>
    request(`/api/elements/${elementDbId}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  approveAllElements: (drawingId) =>
    request(`/api/elements/drawing/${drawingId}/approve-all`, { method: "POST" }),

  // Rate Master
  listRates: () => request("/api/rates"),
  saveRate: (payload) =>
    request("/api/rates", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  importRatesExcel: (formData) =>
    request("/api/rates/import-excel", {
      method: "POST",
      body: formData,
    }),

  // BOQ Reports & Exports
  generateBoq: (projectId, title = "Automated Draft BOQ") =>
    request(`/api/boq/generate/${projectId}?title=${encodeURIComponent(title)}`, {
      method: "POST",
    }),
  getBoqReport: (reportId) => request(`/api/boq/reports/${reportId}`),
  approveBoqReport: (reportId, payload) =>
    request(`/api/boq/reports/${reportId}/approve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  boqExcelUrl: (reportId) => `${API_BASE}/api/boq/reports/${reportId}/export/excel`,
  boqPdfUrl: (reportId) => `${API_BASE}/api/boq/reports/${reportId}/export/pdf`,

  // Validation, Rules & Audit Logs
  runValidation: (projectId) => request(`/api/validation/run/${projectId}`, { method: "POST" }),
  listExceptions: (projectId) => request(`/api/validation/exceptions/${projectId}`),
  resolveException: (exceptionId, payload) =>
    request(`/api/validation/exceptions/${exceptionId}/resolve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  listRules: () => request("/api/validation/rules"),
  listAuditLogs: (projectId) => request(`/api/validation/audit-logs/${projectId}`),

  // Evaluation & Pilot Gate
  getEvaluation: (projectId) => request(`/api/evaluation/${projectId}`),
  addGroundTruth: (payload) =>
    request("/api/evaluation/ground-truth", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
};

export function formatINR(value) {
  const num = Number(value || 0);
  return new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    maximumFractionDigits: 2,
  }).format(num);
}
