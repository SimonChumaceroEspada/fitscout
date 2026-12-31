"use strict";

const $ = (id) => document.getElementById(id);

const views = [
  "input-view",
  "progress-view",
  "report-view",
  "error-view",
  "feed-view",
];

const LANG_KEY = "fitscoutLang";

const I18N = {
  en: {
    navCheck: "Check a job",
    navJobs: "Jobs for you",
    newAnalysis: "New analysis",
    heroBadge: "Free · No account needed",
    heroTitle: "See if you really fit a job — with proof.",
    heroSub:
      "Upload your CV and paste a job post. FitScout checks line by line what you can prove, highlights exact evidence, flags gaps, and drafts your message.",
    heroCta: "Check a job now →",
    trySample: "Try a sample",
    trust1: "✓ Exact CV citations",
    trust2: "✓ Zero invented experience",
    trust3: "✓ ~15s per report",
    scanBadge: "Live proof scan",
    scanResult: "Strong fit · 3 covered · 1 review",
    how1Title: "Add your CV",
    how1Sub: "Drop a PDF or paste plain text.",
    how2Title: "Paste the job post",
    how2Sub: "Perks and fluff are stripped out.",
    how3Title: "Get cited proof",
    how3Sub: "Score, exact lines, gaps, and draft.",
    formTitle: "Start your check",
    formSub:
      "Exact word-boundary checks in a 5-line window. Partial matches show as needs review.",
    cvLegend: "Your CV",
    uploadPdf: "Upload PDF",
    pasteText: "Paste text",
    dropTitle: "Drop a PDF here",
    dropSub: "or choose a file. Max 5 MB.",
    removeFile: "Remove file",
    jdLegend: "The job",
    companyLabel: "Company",
    roleLabel: "Role",
    urlLabel: "Company URL",
    optional: "optional",
    analyzeBtn: "Analyze fit",
    privacy:
      "Your CV is sent to the parser to build the report. Checkpoints stay isolated by run.",
    inProgress: "In progress",
    readingProof: "Reading the proof.",
    liveSteps: "Live LangGraph steps from the parser and matcher. No fake timers.",
    progressNote:
      "This usually takes 5 to 20 seconds. The first run may load the embedding model.",
    copyDraft: "Copy draft",
    dagTitle: "LangGraph StateGraph",
    evidenceTitle: "Requirements",
    researchTitle: "Company research",
    outreachTitle: "Outreach draft",
    copy: "Copy",
    bulletsTitle: "Tailored bullets",
    snapshotTitle: "CV snapshot",
    providerTitle: "Provider",
    methodFooter:
      "Method: exact word-boundary checks in a 5-line window. Embeddings only retrieve candidates. Partial matches do not count.",
    feedTitle: "Find work that fits your CV.",
    feedSub:
      "Step 1: upload your CV here. Step 2: find jobs from free APIs. Step 3: check the fit. The finder reads your headline and skills.",
    finderDropSub:
      "or choose a file. Max 5 MB. Pasted CV text from Check a job also works.",
    findJobs: "Find jobs from my CV",
    useSampleCv: "Use sample CV",
    finderNote: "Free APIs only. No new scraper in FitScout.",
    results: "Results",
    keep7: "Keep fit 7+ only",
    refreshHunter: "Refresh hunter",
    errorTitle: "We could not finish that report.",
    tryAgain: "Try again",
    footerText: "FitScout. No invented years, employers or stacks.",
    covered: "Covered",
    partial: "Needs review",
    gap: "Gap",
    missingLabel: "Missing",
    noEvidence: "No matching line found in the CV.",
    bandFit: "Strong fit",
    bandStretch: "Worth a stretch",
    bandNoFit: "Not a fit",
    ofReqs: "requirements covered",
    coverageLabel: "Coverage",
    skillsFound: "skills found",
    moreLabel: "more",
    salarySignals: "Salary signals",
    researchError: "Could not reach that URL. Scoring continued without it.",
    researchBlocked: "Private or internal URL blocked for security.",
    researchEmpty: "No salary or stack signals found on that page.",
    stepDone: "Done",
    stepActive: "In progress",
    stepError: "Stopped",
    stepWaiting: "Waiting",
    dagParallel: "parallel",
    dagJudge: "judge active",
    noReqsTitle: "No requirements found in this job description.",
    noReqsSub: "Try a post with a clear requirements section.",
    noDraft: "No draft for this report.",
  },
  es: {
    navCheck: "Evaluar vacante",
    navJobs: "Empleos para ti",
    newAnalysis: "Nuevo análisis",
    heroBadge: "Gratis · Sin crear cuenta",
    heroTitle: "Comprueba si encajas en una vacante — con pruebas.",
    heroSub:
      "Sube tu CV y pega la vacante. FitScout revisa línea por línea qué puedes probar, resalta la evidencia exacta, marca lo que falta y redacta tu mensaje.",
    heroCta: "Evaluar una vacante →",
    trySample: "Probar ejemplo",
    trust1: "✓ Citas exactas de tu CV",
    trust2: "✓ Sin inventar experiencia",
    trust3: "✓ ~15s por reporte",
    scanBadge: "Escaneo en vivo",
    scanResult: "Buen ajuste · 3 cubiertos · 1 revisar",
    how1Title: "Sube tu CV",
    how1Sub: "Carga un PDF o pega el texto.",
    how2Title: "Pega la vacante",
    how2Sub: "Descartamos beneficios y relleno.",
    how3Title: "Recibe prueba citada",
    how3Sub: "Puntaje, citas exactas, brechas y borrador.",
    formTitle: "Empieza tu revisión",
    formSub:
      "Verificación exacta por límites de palabra en ventana de 5 líneas. Los parciales quedan por revisar.",
    cvLegend: "Tu CV",
    uploadPdf: "Subir PDF",
    pasteText: "Pegar texto",
    dropTitle: "Arrastra tu PDF aquí",
    dropSub: "o elige un archivo. Máx 5 MB.",
    removeFile: "Quitar archivo",
    jdLegend: "La vacante",
    companyLabel: "Empresa",
    roleLabel: "Rol",
    urlLabel: "URL de la empresa",
    optional: "opcional",
    analyzeBtn: "Analizar ajuste",
    privacy:
      "Tu CV se envía al parser para construir el reporte. Los checkpoints quedan aislados por ejecución.",
    inProgress: "En progreso",
    readingProof: "Leyendo la evidencia.",
    liveSteps: "Pasos reales de LangGraph. Sin temporizadores falsos.",
    progressNote:
      "Esto suele tardar entre 5 y 20 segundos. La primera ejecución puede cargar el modelo de embeddings.",
    copyDraft: "Copiar borrador",
    dagTitle: "LangGraph StateGraph",
    evidenceTitle: "Requisitos",
    researchTitle: "Investigación de empresa",
    outreachTitle: "Borrador de contacto",
    copy: "Copiar",
    bulletsTitle: "Bullets recomendados",
    snapshotTitle: "Resumen del CV",
    providerTitle: "Proveedor",
    methodFooter:
      "Método: verificación exacta por límites de palabra en ventana de 5 líneas. Los embeddings solo recuperan candidatos. Los parciales no suman.",
    feedTitle: "Encuentra empleos para tu CV.",
    feedSub:
      "Paso 1: sube tu CV. Paso 2: busca en APIs gratuitas. Paso 3: evalúa el ajuste con tu CV.",
    finderDropSub:
      "o elige un archivo. Máx 5 MB. También funciona el texto pegado en Evaluar vacante.",
    findJobs: "Buscar empleos para mi CV",
    useSampleCv: "Usar CV de ejemplo",
    finderNote: "Solo APIs gratuitas. Sin scrapers nuevos en FitScout.",
    results: "Resultados",
    keep7: "Solo ajuste 7+",
    refreshHunter: "Actualizar hunter",
    errorTitle: "No pudimos terminar ese reporte.",
    tryAgain: "Intentar de nuevo",
    footerText: "FitScout. Sin inventar años, empleadores ni stacks.",
    covered: "Cubierto",
    partial: "Por revisar",
    gap: "Brecha",
    missingLabel: "Falta",
    noEvidence: "No se encontró línea coincidente en el CV.",
    bandFit: "Buen ajuste",
    bandStretch: "Ajuste parcial",
    bandNoFit: "No encaja",
    ofReqs: "requisitos cubiertos",
    coverageLabel: "Cobertura",
    skillsFound: "skills detectadas",
    moreLabel: "más",
    salarySignals: "Señales salariales",
    researchError: "No se pudo acceder a esa URL. El puntaje continuó sin ella.",
    researchBlocked: "URL interna o privada bloqueada por seguridad.",
    researchEmpty: "No se encontraron señales salariales ni de stack en esa página.",
    stepDone: "Listo",
    stepActive: "En curso",
    stepError: "Detenido",
    stepWaiting: "En espera",
    dagParallel: "paralelo",
    dagJudge: "juez activo",
    noReqsTitle: "No se encontraron requisitos en esta vacante.",
    noReqsSub: "Prueba con una publicación que tenga sección de requisitos clara.",
    noDraft: "Sin borrador para este reporte.",
  },
};

const state = {
  lang: localStorage.getItem(LANG_KEY) === "es" ? "es" : "en",
  openEvidence: 0,
  cvMode: "file",
  cvFile: null,
  sample: false,
  jobId: null,
  job: null,
  result: null,
  timer: null,
  feed: null,
  feedShown: [],
  feedItem: null,
  feedIsFinder: false,
};

const SAMPLE = {
  company: "Lumen Labs",
  role: "Full-Stack AI Engineer",
  cv: `Sample Candidate
Full-Stack AI Engineer
Core skills: Python, TypeScript, React, Node.js, PostgreSQL, Docker, RAG, Evals.
2024 - 2026
Shipped a custom web app to production. Built a bilingual RAG service with evals.`,
  jd: `Lumen Labs is hiring a Full-Stack AI Engineer.
Requirements:
3+ years shipping production web apps
Strong backend skills with Python and PostgreSQL
Hands-on LLM or computer vision features
Evaluation and testing practices
Benefits: free lunch and gym`,
};

function escapeHtml(value) {
  return String(value ?? "").replace(
    /[&<>"']/g,
    (character) =>
      ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#39;",
      })[character],
  );
}

function checkSvg() {
  return '<svg width="11" height="11" viewBox="0 0 12 12" fill="none" aria-hidden="true"><path d="M2 6.5L4.5 9L10 3.5" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/></svg>';
}

function formatBytes(bytes) {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function bandClass(band) {
  if (band === "Strong fit") return "fit";
  if (band === "Worth a stretch") return "stretch";
  return "nofit";
}

function show(viewId) {
  for (const id of views) {
    $(id).hidden = id !== viewId;
  }
  $("new-analysis-top").hidden = viewId !== "progress-view";
  $("nav-check").classList.toggle("is-active", viewId !== "feed-view");
  $("nav-jobs").classList.toggle("is-active", viewId === "feed-view");
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  window.scrollTo({ top: 0, behavior: reduce ? "auto" : "smooth" });
  $("main").focus({ preventScroll: true });
}

function showError(id, message) {
  $(id).textContent = message;
}

function clearError(id) {
  $(id).textContent = "";
}

function clearErrors() {
  ["cv-error", "jd-error", "form-error"].forEach(clearError);
}

function setBusy(busy) {
  const button = $("analyze-button");
  button.disabled = busy;
  button.textContent = busy ? "Starting..." : "Analyze fit";
}

function setMode(mode) {
  state.cvMode = mode;
  $("mode-file").classList.toggle("is-active", mode === "file");
  $("mode-file").setAttribute("aria-selected", String(mode === "file"));
  $("mode-text").classList.toggle("is-active", mode === "text");
  $("mode-text").setAttribute("aria-selected", String(mode === "text"));
  $("cv-file-panel").hidden = mode !== "file";
  $("cv-text-panel").hidden = mode !== "text";
}

function setFile(file) {
  state.cvFile = file || null;
  state.sample = false;
  const hasFile = Boolean(file);
  const drop = $("cv-drop");
  drop.classList.toggle("has-file", hasFile);
  $("cv-drop-title").textContent = hasFile
    ? "PDF attached"
    : "Drop a PDF here";
  $("cv-drop-sub").textContent = hasFile
    ? "Click to replace, or remove below."
    : "or choose a file. Max 5 MB.";
  $("cv-drop-file").textContent = hasFile
    ? `${file.name} · ${formatBytes(file.size)}`
    : "";
  $("cv-drop-file").hidden = !hasFile;
  $("cv-drop-check").hidden = !hasFile;
  const name = $("cv-file-name");
  const clear = $("cv-file-clear");
  if (hasFile) {
    name.textContent = "CV ready to analyze.";
    name.hidden = false;
    clear.hidden = false;
  } else {
    name.hidden = true;
    clear.hidden = true;
    $("cv-file").value = "";
    $("finder-file").value = "";
  }
  clearError("cv-error");
  syncFinderCv();
}

function syncFinderCv() {
  const badge = $("finder-cv-badge");
  const status = $("finder-cv-status");
  const drop = $("finder-drop");
  const title = $("finder-drop-title");
  const fileLine = $("finder-drop-file");
  if (!badge || !status) return;
  if (state.cvMode === "file" && state.cvFile) {
    badge.textContent = "CV ready";
    badge.classList.add("ready");
    drop.classList.add("has-file");
    title.textContent = "PDF attached";
    fileLine.textContent = `${state.cvFile.name} · ${formatBytes(state.cvFile.size)}`;
    fileLine.hidden = false;
    status.textContent = "CV ready to find jobs.";
    status.hidden = false;
    return;
  }
  drop.classList.remove("has-file");
  title.textContent = "Drop a PDF here";
  fileLine.hidden = true;
  fileLine.textContent = "";
  if (state.cvMode === "text" && $("cv-text").value.trim()) {
    badge.textContent = "CV text ready";
    badge.classList.add("ready");
    status.textContent = "CV text from Check a job is ready. Tap Find jobs from my CV.";
    status.hidden = false;
    return;
  }
  badge.textContent = "No CV yet";
  badge.classList.remove("ready");
  status.textContent = "Upload a PDF here, or paste CV text in Check a job.";
  status.hidden = false;
}

function onFile(file) {
  if (!file) return;
  if (file.size > 5 * 1024 * 1024) {
    showError("cv-error", "That PDF is larger than 5 MB.");
    return;
  }
  const isPdf =
    file.type === "application/pdf" ||
    file.name.toLowerCase().endsWith(".pdf");
  if (!isPdf) {
    showError("cv-error", "Use a PDF or paste the CV text.");
    return;
  }
  setFile(file);
}

function getCvPayload() {
  if (state.cvMode === "file") {
    if (!state.cvFile) {
      return {
        error: "Add your CV as a PDF or switch to paste text.",
      };
    }
    return { file: state.cvFile };
  }
  const text = $("cv-text").value.trim();
  if (!text) {
    return { error: "Paste your CV text or switch to a PDF." };
  }
  return { text };
}

function stopPolling() {
  if (state.timer) {
    clearTimeout(state.timer);
    state.timer = null;
  }
}

function showErrorView(message) {
  stopPolling();
  $("error-message").textContent = message;
  show("error-view");
}

function initialClientSteps() {
  return [
    {
      key: "upload",
      label: "Upload CV",
      status: "done",
      detail: "CV received",
    },
    {
      key: "parse",
      label: "Parse",
      status: "active",
      detail: "Parsing the job description",
    },
    {
      key: "match",
      label: "Match",
      status: "pending",
      detail: "Waiting",
    },
    {
      key: "report",
      label: "Report",
      status: "pending",
      detail: "Waiting",
    },
    {
      key: "done",
      label: "Done",
      status: "pending",
      detail: "Waiting",
    },
  ];
}

async function startJob(cv, jd, company, role, companyUrl) {
  stopPolling();
  state.jobId = null;
  state.job = null;
  state.result = null;
  lastProgressKey = "";
  clearErrors();
  const form = new FormData();
  form.append("jd_text", jd);
  form.append("company", company);
  form.append("role", role);
  form.append("company_url", companyUrl || "");
  if (cv.file) {
    form.append("cv_file", cv.file, cv.file.name);
  } else {
    form.append("cv_text", cv.text);
  }
  setBusy(true);
  try {
    const response = await fetch("/analyze/jobs", {
      method: "POST",
      body: form,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(
        data.detail || "Could not start the analysis. Try again.",
      );
    }
    state.jobId = data.job_id;
    show("progress-view");
    renderProgress(initialClientSteps());
    pollJob();
  } catch (error) {
    setBusy(false);
    $("form-error").textContent =
      error.message || "Could not start the analysis. Try again.";
  }
}

async function pollJob() {
  if (!state.jobId) return;
  try {
    const response = await fetch(`/analyze/jobs/${state.jobId}`, {
      cache: "no-store",
    });
    if (response.status === 404) {
      throw new Error("That analysis expired. Start a new one.");
    }
    if (!response.ok) {
      throw new Error("Could not read the job status.");
    }
    const job = await response.json();
    state.job = job;
    renderProgress(job.steps);
    if (job.status === "done") {
      state.result = job.result;
      renderReport(job);
      show("report-view");
      return;
    }
    if (job.status === "error") {
      showErrorView(job.error || "The analysis stopped. Try again.");
      return;
    }
    state.timer = setTimeout(pollJob, 400);
  } catch (error) {
    showErrorView(
      error.message || "We lost the connection to the server. Try again.",
    );
  }
}

function renderProgress(steps) {
  const key = JSON.stringify(steps);
  if (key === lastProgressKey) return;
  lastProgressKey = key;
  $("progress-steps").innerHTML = steps
    .map((step, index) => {
      const icon =
        step.status === "done"
          ? checkSvg()
          : step.status === "active"
            ? '<span class="spinner" aria-hidden="true"></span>'
            : String(index + 1).padStart(2, "0");
      const label =
        step.status === "done"
          ? t("stepDone")
          : step.status === "active"
            ? t("stepActive")
            : step.status === "error"
              ? t("stepError")
              : t("stepWaiting");
      const current =
        step.status === "active" ? ' aria-current="step"' : "";
      return `<li class="step step--${escapeHtml(step.status)}"${current}><span class="step-icon">${icon}</span><div class="step-body"><p class="step-label">${escapeHtml(step.label)}</p><p class="step-detail">${escapeHtml(step.detail || "")}</p></div><span class="step-status">${label}</span></li>`;
    })
    .join("");
  const activeIndex = steps.findIndex(
    (step) => step.status === "active",
  );
  const current =
    activeIndex >= 0
      ? activeIndex
      : steps.findIndex((step) => step.status !== "done");
  const step =
    steps[current] || steps[steps.length - 1] || steps[0];
  $("progress-status").textContent = `Step ${Math.min(
    current + 1,
    steps.length,
  )} of ${steps.length}: ${step.label}. ${step.detail || ""}`;
}

function renderReportSteps(steps) {
  $("report-steps").innerHTML = steps
    .map(
      (step) =>
        `<li class="step step--${escapeHtml(step.status)}"><span class="step-icon">${
          step.status === "error" ? "!" : checkSvg()
        }</span><span class="step-label">${escapeHtml(step.label)}</span></li>`,
    )
    .join("");
}

function t(key) {
  return (I18N[state.lang] && I18N[state.lang][key]) || I18N.en[key] || key;
}

function applyLang(lang) {
  state.lang = lang === "es" ? "es" : "en";
  localStorage.setItem(LANG_KEY, state.lang);
  document.documentElement.lang = state.lang;
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t(el.dataset.i18n);
  });
  document.querySelectorAll(".v15-lang-btn").forEach((btn) => {
    btn.classList.toggle("is-active", btn.dataset.lang === state.lang);
  });
  if (state.job && state.job.result) {
    renderReport(state.job);
  }
}

function highlightEvidence(text, reqText, skills, status) {
  const safe = escapeHtml(text || "");
  if (!safe || status === "gap") return safe;
  const cls = status === "covered" ? "hl-covered" : "hl-partial";
  const rawTerms = [
    ...(skills || []),
    ...(String(reqText || "")
      .split(/[^A-Za-z0-9.+#-]+/)
      .filter((w) => w.length >= 3)),
  ];
  const stop = new Set([
    "the", "and", "for", "with", "from", "that", "this", "have", "has",
    "your", "our", "you", "strong", "solid", "hands", "years", "year",
    "experience", "skills", "skill", "using", "production", "features",
  ]);
  const terms = [...new Set(rawTerms)]
    .filter((w) => !stop.has(w.toLowerCase()))
    .sort((a, b) => b.length - a.length)
    .slice(0, 14);
  if (!terms.length) return safe;
  const escaped = terms.map((w) =>
    escapeHtml(w).replace(/[.*+?^${}()|[\]\\]/g, "\\$&"),
  );
  const re = new RegExp(`(?<![A-Za-z0-9])(${escaped.join("|")})(?![A-Za-z0-9])`, "gi");
  return safe.replace(re, `<mark class="${cls}">$1</mark>`);
}

function renderDonut(score, band) {
  const color =
    band === "fit" ? "#10b981" : band === "stretch" ? "#f59e0b" : "#94a3b8";
  const r = 40;
  const c = 2 * Math.PI * r;
  const pct = Math.max(0, Math.min(10, Number(score) || 0)) * 10;
  const dash = (pct / 100) * c;
  $("score-donut").innerHTML = `<svg width="96" height="96" viewBox="0 0 100 100">
    <circle cx="50" cy="50" r="${r}" fill="none" stroke="#e2e8f0" stroke-width="10"/>
    <circle cx="50" cy="50" r="${r}" fill="none" stroke="${color}" stroke-width="10"
      stroke-linecap="round" stroke-dasharray="${dash.toFixed(1)} ${c.toFixed(1)}" transform="rotate(-90 50 50)"/>
    <text x="50" y="49" text-anchor="middle" dominant-baseline="middle" font-size="25" font-weight="800" fill="#0f172a">${escapeHtml(score)}</text>
    <text x="50" y="69" text-anchor="middle" font-size="11" font-weight="600" fill="#64748b">/10</text>
  </svg>`;
}

function renderStackedBar(covered, partial, gaps) {
  const total = Math.max(1, covered + partial + gaps);
  const cPct = (covered / total) * 100;
  const pPct = (partial / total) * 100;
  const gPct = (gaps / total) * 100;
  $("score-stacked").innerHTML = [
    covered ? `<div class="v15-seg-covered" style="width:${cPct}%"></div>` : "",
    partial ? `<div class="v15-seg-partial" style="width:${pPct}%"></div>` : "",
    gaps ? `<div class="v15-seg-gap" style="width:${gPct}%"></div>` : "",
  ].join("");
}

function localizeBand(band) {
  if (band === "Strong fit") return t("bandFit");
  if (band === "Worth a stretch") return t("bandStretch");
  return t("bandNoFit");
}

function renderDag(result) {
  const judgeActive = result.judge && result.judge !== "off";
  const resStatus = (result.research && result.research.status) || "skipped";
  const resFill =
    resStatus === "ok"
      ? "#ecfdf5"
      : resStatus === "error" || resStatus === "blocked"
        ? "#fef2f2"
        : "#f1f5f9";
  const resStroke =
    resStatus === "ok"
      ? "#10b981"
      : resStatus === "error" || resStatus === "blocked"
        ? "#ef4444"
        : "#cbd5e1";
  const resText =
    resStatus === "ok"
      ? "#065f46"
      : resStatus === "error" || resStatus === "blocked"
        ? "#991b1b"
        : "#64748b";
  const judgeFill = judgeActive ? "#fffbeb" : "#f8fafc";
  const judgeStroke = judgeActive ? "#f59e0b" : "#cbd5e1";
  const judgeText = judgeActive ? "#b45309" : "#94a3b8";
  $("dag-status").textContent = judgeActive ? t("dagJudge") : t("dagParallel");
  $("langgraph-dag").innerHTML = `<svg viewBox="0 0 560 112">
    <path d="M58 56 C95 56, 95 22, 132 22" fill="none" stroke="#cbd5e1" stroke-width="2"/>
    <path d="M58 56 L132 56" fill="none" stroke="#cbd5e1" stroke-width="2"/>
    <path d="M58 56 C95 56, 95 90, 132 90" fill="none" stroke="${resStroke}" stroke-width="2"/>
    <path d="M236 22 C270 22, 270 56, 298 56" fill="none" stroke="#cbd5e1" stroke-width="2"/>
    <path d="M236 56 L298 56" fill="none" stroke="#cbd5e1" stroke-width="2"/>
    <path d="M236 90 C270 90, 270 56, 298 56" fill="none" stroke="${resStroke}" stroke-width="2"/>
    <path d="M368 56 L400 56" fill="none" stroke="${judgeStroke}" stroke-width="2" stroke-dasharray="4 3"/>
    <path d="M472 56 L496 56" fill="none" stroke="#cbd5e1" stroke-width="2"/>
    <circle cx="38" cy="56" r="17" fill="#0f172a"/>
    <text x="38" y="60" text-anchor="middle" font-size="11" font-weight="700" fill="#fff">IN</text>
    <rect x="132" y="8" width="104" height="28" rx="8" fill="#ecfdf5" stroke="#10b981" stroke-width="1.5"/>
    <text x="184" y="26" text-anchor="middle" font-size="12" font-weight="600" fill="#065f46">parse_cv</text>
    <rect x="132" y="42" width="104" height="28" rx="8" fill="#ecfdf5" stroke="#10b981" stroke-width="1.5"/>
    <text x="184" y="60" text-anchor="middle" font-size="12" font-weight="600" fill="#065f46">parse_jd</text>
    <rect x="132" y="76" width="104" height="28" rx="8" fill="${resFill}" stroke="${resStroke}" stroke-width="1.5"/>
    <text x="184" y="94" text-anchor="middle" font-size="12" font-weight="600" fill="${resText}">research</text>
    <rect x="298" y="40" width="70" height="32" rx="8" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5"/>
    <text x="333" y="60" text-anchor="middle" font-size="12" font-weight="700" fill="#1d4ed8">match</text>
    <rect x="400" y="40" width="72" height="32" rx="8" fill="${judgeFill}" stroke="${judgeStroke}" stroke-width="1.5"/>
    <text x="436" y="60" text-anchor="middle" font-size="12" font-weight="700" fill="${judgeText}">judge</text>
    <circle cx="516" cy="56" r="17" fill="#10b981"/>
    <text x="516" y="60" text-anchor="middle" font-size="11" font-weight="700" fill="#fff">OK</text>
  </svg>`;
}

function evidenceRow(item, index, skills) {
  const statusLabel =
    item.status === "covered"
      ? t("covered")
      : item.status === "partial"
        ? t("partial")
        : t("gap");
  const open = state.openEvidence === index;
  const missing = (item.missing || [])
    .map((group) => group.join(" / "))
    .join(", ");
  const quote = item.evidence
    ? `<p class="evidence-quote">${highlightEvidence(item.evidence, item.text, skills, item.status)}</p>`
    : `<p class="evidence-quote">${escapeHtml(t("noEvidence"))}</p>`;
  const missingText = missing
    ? `<p class="v15-acc-missing"><strong>${escapeHtml(t("missingLabel"))}:</strong> ${escapeHtml(missing)}</p>`
    : "";
  return `<article class="v15-acc-row">
    <button type="button" class="v15-acc-trigger" data-acc="${index}" aria-expanded="${String(open)}">
      <span class="v15-acc-left">
        <span class="v15-dot ${escapeHtml(item.status)}"></span>
        <span class="v15-acc-title">${escapeHtml(item.text)}</span>
      </span>
      <span class="v15-acc-right">
        <span class="v15-status-pill ${escapeHtml(item.status)}">${escapeHtml(statusLabel)}</span>
        <span class="v15-chevron" aria-hidden="true">${open ? "▴" : "▾"}</span>
      </span>
    </button>
    <div class="v15-acc-body"${open ? "" : " hidden"}>${quote}${missingText}</div>
  </article>`;
}

function renderBadges(result) {
  const items = [
    ["Parser", result.provider],
    ["Retrieval", result.retrieval],
    ["Judge", result.judge],
    ["Scorer", result.scorer],
  ];
  $("badge-list").innerHTML = items
    .map(
      ([label, value]) =>
        `<span class="badge"><span class="badge-label">${escapeHtml(label)}</span>${escapeHtml(value)}</span>`,
    )
    .join("");
}

function renderResearch(result) {
  const research = result.research || {};
  const block = $("research-block");
  if (!research.status || research.status === "skipped") {
    block.hidden = true;
    return;
  }
  const salaries = research.salary_signals || [];
  const stack = research.stack_signals || [];
  $("research-salary").textContent = salaries.length
    ? `${t("salarySignals")}: ${salaries.join(" · ")}`
    : "";
  $("research-salary").hidden = !salaries.length;
  $("research-stack").innerHTML = stack
    .slice(0, 10)
    .map((skill) => `<span class="chip">${escapeHtml(skill)}</span>`)
    .join("");
  const note = $("research-note");
  if (research.status === "blocked") {
    note.textContent = t("researchBlocked");
    note.hidden = false;
  } else if (research.status === "error") {
    note.textContent = t("researchError");
    note.hidden = false;
  } else if (!salaries.length && !stack.length) {
    note.textContent = t("researchEmpty");
    note.hidden = false;
  } else {
    note.textContent = "";
    note.hidden = true;
  }
  block.hidden = false;
}

function renderReport(job) {
  const result = job.result;
  const requirements = result.requirements || [];
  const covered = requirements.filter(
    (item) => item.status === "covered",
  ).length;
  const partial = requirements.filter(
    (item) => item.status === "partial",
  ).length;
  const gaps = requirements.filter(
    (item) => item.status === "gap",
  ).length;
  const total = requirements.length;
  const company = result.company || "Target company";
  const role = result.role || "Role not named";
  const band = bandClass(result.band);
  const coverage = Math.round((result.coverage || 0) * 100);
  const suffix = state.sample ? " · Sample data" : "";
  $("report-sub").textContent = `${company} / ${role}${suffix}`;
  $("report-company").textContent = company;
  $("report-role").textContent = role;
  $("report-score").innerHTML = `${result.score}<span class="score-den">/10</span>`;
  $("report-score").className = `score ${band}`;
  $("report-band").textContent = localizeBand(result.band);
  $("report-band").className = `v15-band-pill ${band}`;
  $("report-coverage").textContent = `${t("coverageLabel")} ${coverage}%`;
  const fill = $("score-bar-fill");
  fill.style.width = `${coverage}%`;
  fill.className = `fill ${band}`;
  renderDonut(result.score, band);
  renderStackedBar(covered, partial, gaps);
  renderDag(result);
  const parts = [`${covered}/${total} ${t("ofReqs")}`];
  if (partial) {
    parts.push(`${partial} ${t("partial").toLowerCase()}`);
  }
  if (gaps) {
    parts.push(`${gaps} ${t("gap").toLowerCase()}`);
  }
  $("report-summary").textContent = `${parts.join(" · ")}`;
  $("evidence-count").textContent = `${covered} ${t("covered").toLowerCase()} / ${partial} ${t("partial").toLowerCase()} / ${gaps} ${t("gap").toLowerCase()}`;
  const skills = result.cv_skills || [];
  $("evidence-list").innerHTML = requirements.length
    ? requirements.map((item, idx) => evidenceRow(item, idx, skills)).join("")
    : `<div class="empty"><p>${escapeHtml(t("noReqsTitle"))}</p><p>${escapeHtml(t("noReqsSub"))}</p></div>`;
  $("evidence-list").querySelectorAll("[data-acc]").forEach((btn) => {
    btn.addEventListener("click", () => {
      const idx = Number(btn.dataset.acc);
      state.openEvidence = state.openEvidence === idx ? -1 : idx;
      renderReport(state.job);
    });
  });
  $("skills-count").textContent = `${skills.length} ${t("skillsFound")}`;
  $("skills-list").innerHTML =
    skills
      .slice(0, 10)
      .map(
        (skill) => `<span class="chip">${escapeHtml(skill)}</span>`,
      )
      .join("") +
    (skills.length > 10
      ? `<span class="chip chip-more">+${skills.length - 10} ${t("moreLabel")}</span>`
      : "");
  $("years-list").textContent = (result.cv_years || []).join(" · ");
  renderBadges(result);
  renderResearch(result);
  $("outreach-text").textContent =
    result.outreach || t("noDraft");
  $("outreach-block").hidden = !result.outreach;
  $("bullets-list").innerHTML = (result.bullets || [])
    .map((bullet) => `<li>${escapeHtml(bullet)}</li>`)
    .join("");
  $("bullets-block").hidden = !(result.bullets || []).length;
  const note =
    requirements.length === 0 ||
    /offline|rate limited/i.test(result.note || "");
  $("report-note").hidden = !note;
  $("report-note").textContent = note ? result.note : "";
  $("report-footer-meta").textContent = `Parser ${result.provider} / Judge ${result.judge} / Retrieval ${result.retrieval} / ${result.scorer}`;
  renderReportSteps(job.steps);
  rememberFeedFit(result);
}

const FEED_SCORES_KEY = "fitscoutFeedScores";

let lastProgressKey = "";

function feedScores() {
  try {
    return JSON.parse(
      localStorage.getItem(FEED_SCORES_KEY) || "{}",
    );
  } catch (error) {
    return {};
  }
}

function rememberFeedFit(result) {
  if (!state.feedItem) return;
  const scores = feedScores();
  scores[state.feedItem.url] = {
    score: result.score,
    band: result.band,
    title: state.feedItem.title,
  };
  localStorage.setItem(FEED_SCORES_KEY, JSON.stringify(scores));
  state.feedItem = null;
}

async function loadFeed() {
  $("feed-empty").hidden = true;
  $("feed-empty").textContent = "";
  $("feed-list").innerHTML = "";
  try {
    const response = await fetch("/feed", { cache: "no-store" });
    if (!response.ok) {
      throw new Error("Could not read the hunter file. Try again.");
    }
    state.feed = await response.json();
    state.feedIsFinder = false;
    renderFeed();
  } catch (error) {
    state.feed = null;
    $("feed-empty").hidden = false;
    $("feed-empty").textContent =
      error.message || "Could not read the hunter file. Try again.";
  }
}

function feedRow(item, index, scores) {
  const score = scores[item.url];
  const scoreText = score ? `${score.score}/10` : "";
  const snippet = item.snippet
    ? `<p class="feed-snippet">${escapeHtml(item.snippet)}</p>`
    : "";
  const tags = (item.tags || [])
    .slice(0, 5)
    .map((tag) => `<span class="chip feed-tag">${escapeHtml(tag)}</span>`)
    .join("");
  const meta = [item.company, item.location, item.salary, item.date]
    .filter(Boolean)
    .join(" · ");
  const date = meta ? `<span>${escapeHtml(meta)}</span>` : "";
  return `<article class="feed-row"><div class="feed-source">${escapeHtml(
    item.source || "Web",
  )}</div><div class="feed-main"><h2 class="feed-title">${escapeHtml(
    item.title,
  )}</h2>${snippet}${tags ? `<div class="feed-tags">${tags}</div>` : ""}<p class="feed-meta">${date}</p></div><div class="feed-score">${scoreText}</div><div class="feed-actions"><a class="text-button" href="${escapeHtml(
    item.url,
  )}" target="_blank" rel="noopener">Open job</a><button class="text-button" type="button" data-feed-index="${index}">Check fit</button></div></article>`;
}

function renderFeed() {
  const data = state.feed;
  if (!data) return;
  const count = data.items.length;
  $("feed-meta").textContent = state.feedIsFinder
    ? `API finder · best matches first · not scored yet · ${count} links`
    : data.date
      ? `Latest run: ${data.date} · ${count} links`
      : "No hunter run found.";
  if (!count) {
    $("feed-empty").hidden = false;
    $("feed-empty").textContent =
      data.message || "hunter had no results today";
    return;
  }
  const scores = feedScores();
  const only7 = $("feed-7").checked && !state.feedIsFinder;
  const items = data.items.filter((item) => {
    if (!only7) return true;
    return (scores[item.url]?.score ?? -1) >= 7;
  });
  state.feedShown = items;
  if (!items.length) {
    $("feed-empty").hidden = false;
    $("feed-empty").textContent =
      "No scored 7+ jobs yet. Check a job to score it.";
    $("feed-list").innerHTML = "";
    return;
  }
  $("feed-empty").hidden = true;
  $("feed-list").innerHTML = items
    .map((item, index) => feedRow(item, index, scores))
    .join("");
}

function checkFit(index) {
  const item = state.feedShown[index];
  if (!item) return;
  state.feedItem = item;
  const body = item.description || item.snippet;
  $("jd-text").value = body ? `${item.title}\n\n${body}` : item.title;
  $("company").value = item.company || "";
  $("role").value = item.title;
  if (state.cvFile) {
    setMode("file");
  } else {
    setMode("text");
  }
  syncFinderCv();
  clearErrors();
  show("input-view");
  $("jd-text").focus();
}

async function loadFinder() {
  const status = $("finder-status");
  const button = $("finder-button");
  const cv = getCvPayload();
  if (cv.error) {
    syncFinderCv();
    status.textContent =
      "Step 1 first: upload your CV above, or paste CV text in Check a job.";
    return;
  }
  const form = new FormData();
  if (cv.file) {
    form.append("cv_file", cv.file, cv.file.name);
  } else {
    form.append("cv_text", cv.text);
  }
  form.append("country", "BO");
  form.append("worldwide", "true");
  form.append("max_results", "30");
  const old = button.textContent;
  button.disabled = true;
  button.innerHTML =
    '<span class="spinner" aria-hidden="true"></span>Finding...';
  status.textContent = "Searching free APIs...";
  $("feed-empty").hidden = true;
  $("feed-list").innerHTML =
    '<div class="finder-loading"><div class="loading-bar" aria-hidden="true"></div>' +
    '<p class="finder-loading-text">Searching Himalayas, Remotive, RemoteOK and GetOnBoard...</p></div>' +
    '<article class="feed-row skeleton-row"><div class="skeleton sk-sm"></div><div><div class="skeleton"></div><div class="skeleton sk-mt"></div></div><div></div><div></div></article>' +
    '<article class="feed-row skeleton-row"><div class="skeleton sk-sm"></div><div><div class="skeleton"></div><div class="skeleton sk-mt"></div></div><div></div><div></div></article>';
  try {
    const response = await fetch("/finder/jobs", {
      method: "POST",
      body: form,
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) {
      throw new Error(data.detail || "Could not find jobs. Try again.");
    }
    state.feed = {
      date: "",
      items: data.items || [],
      message: (data.items || []).length
        ? ""
        : "No API jobs found for this CV yet. Upload a PDF with clear skills, or try again later.",
    };
    state.feedIsFinder = true;
    $("feed-7").checked = false;
    const failed = Object.keys(data.errors || {});
    status.textContent = `${(data.items || []).length} jobs found. Check a job to score it.${
      failed.length ? ` Some sources failed: ${failed.join(", ")}.` : ""
    }`;
    renderFeed();
  } catch (error) {
    $("feed-list").innerHTML = "";
    status.textContent =
      error.message || "Could not find jobs. Try again.";
  } finally {
    button.disabled = false;
    button.textContent = old;
  }
}

function newAnalysis() {
  stopPolling();
  state.jobId = null;
  state.job = null;
  state.result = null;
  state.sample = false;
  state.feedItem = null;
  lastProgressKey = "";
  setBusy(false);
  clearErrors();
  show("input-view");
  $("jd-text").focus();
}

async function copyDraft() {
  const text = state.result?.outreach;
  if (!text) return;
  try {
    await navigator.clipboard.writeText(text);
    flashCopy("Copied");
  } catch (error) {
    const area = document.createElement("textarea");
    area.value = text;
    area.style.position = "fixed";
    area.style.opacity = "0";
    document.body.appendChild(area);
    area.select();
    document.execCommand("copy");
    area.remove();
    flashCopy("Copied");
  }
}

function flashCopy(label) {
  for (const id of ["copy-outreach", "copy-outreach-top"]) {
    const button = $(id);
    const old = button.textContent;
    button.textContent = label;
    setTimeout(() => {
      button.textContent = old;
    }, 1500);
  }
}

function useSample() {
  state.sample = true;
  setMode("text");
  $("cv-text").value = SAMPLE.cv;
  $("jd-text").value = SAMPLE.jd;
  $("company").value = SAMPLE.company;
  $("role").value = SAMPLE.role;
  $("company-url").value = "";
  clearErrors();
  syncFinderCv();
  $("cv-text").focus();
}

function init() {
  $("analyze-form").addEventListener("submit", (event) => {
    event.preventDefault();
    clearErrors();
    const cv = getCvPayload();
    const jd = $("jd-text").value.trim();
    let valid = true;
    if (cv.error) {
      showError("cv-error", cv.error);
      valid = false;
    }
    if (!jd) {
      showError("jd-error", "Paste a job description.");
      valid = false;
    }
    if (!valid) return;
    startJob(
      cv,
      jd,
      $("company").value.trim(),
      $("role").value.trim(),
      $("company-url").value.trim(),
    );
  });

  $("mode-file").addEventListener("click", () => setMode("file"));
  $("mode-text").addEventListener("click", () => setMode("text"));
  $("cv-file").addEventListener("change", (event) =>
    onFile(event.target.files[0]),
  );
  $("cv-file-clear").addEventListener("click", () => setFile(null));
  $("sample-button").addEventListener("click", useSample);
  const sampleHero = $("sample-hero-button");
  if (sampleHero) {
    sampleHero.addEventListener("click", () => {
      useSample();
      const formEl = $("analyze-form");
      if (formEl) formEl.scrollIntoView({ behavior: "smooth", block: "start" });
    });
  }
  document.querySelectorAll(".v15-lang-btn").forEach((btn) => {
    btn.addEventListener("click", () => applyLang(btn.dataset.lang));
  });
  applyLang(state.lang);

  const drop = $("cv-drop");
  ["dragenter", "dragover"].forEach((name) =>
    drop.addEventListener(name, (event) => {
      event.preventDefault();
      drop.classList.add("is-drag");
    }),
  );
  ["dragleave", "drop"].forEach((name) =>
    drop.addEventListener(name, (event) => {
      event.preventDefault();
      drop.classList.remove("is-drag");
    }),
  );
  drop.addEventListener("drop", (event) => {
    const file = event.dataTransfer.files[0];
    if (file) {
      setMode("file");
      onFile(file);
    }
  });

  $("cv-text").addEventListener("input", () => {
    state.sample = false;
    clearError("cv-error");
    syncFinderCv();
  });
  $("jd-text").addEventListener("input", () => {
    state.sample = false;
    clearError("jd-error");
  });
  $("company").addEventListener("input", () => {
    state.sample = false;
  });
  $("role").addEventListener("input", () => {
    state.sample = false;
  });

  $("copy-outreach").addEventListener("click", copyDraft);
  $("copy-outreach-top").addEventListener("click", copyDraft);
  $("new-analysis").addEventListener("click", newAnalysis);
  $("new-analysis-top").addEventListener("click", newAnalysis);
  $("error-retry").addEventListener("click", newAnalysis);
  $("nav-check").addEventListener("click", () => show("input-view"));
  $("nav-jobs").addEventListener("click", () => {
    show("feed-view");
    syncFinderCv();
    if (state.feedIsFinder && state.feed && state.feed.items.length) {
      renderFeed();
    } else {
      loadFeed();
    }
  });
  $("feed-refresh").addEventListener("click", loadFeed);
  $("finder-button").addEventListener("click", loadFinder);
  $("finder-sample").addEventListener("click", () => {
    useSample();
    syncFinderCv();
    $("finder-status").textContent = "Sample CV loaded. Tap Find jobs from my CV.";
  });
  $("finder-file").addEventListener("change", (event) => {
    if (event.target.files[0]) {
      setMode("file");
      onFile(event.target.files[0]);
    }
  });
  const finderDrop = $("finder-drop");
  ["dragenter", "dragover"].forEach((name) =>
    finderDrop.addEventListener(name, (event) => {
      event.preventDefault();
      finderDrop.classList.add("is-drag");
    }),
  );
  ["dragleave", "drop"].forEach((name) =>
    finderDrop.addEventListener(name, (event) => {
      event.preventDefault();
      finderDrop.classList.remove("is-drag");
    }),
  );
  finderDrop.addEventListener("drop", (event) => {
    const file = event.dataTransfer.files[0];
    if (file) {
      setMode("file");
      onFile(file);
    }
  });
  $("feed-7").addEventListener("change", renderFeed);
  $("feed-list").addEventListener("click", (event) => {
    const button = event.target.closest("[data-feed-index]");
    if (button) checkFit(Number(button.dataset.feedIndex));
  });

  setMode("file");
  show("input-view");
}

init();
