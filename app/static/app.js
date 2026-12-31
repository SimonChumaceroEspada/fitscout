"use strict";

const $ = (id) => document.getElementById(id);

const views = [
  "input-view",
  "progress-view",
  "report-view",
  "error-view",
  "feed-view",
];

const state = {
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
          ? "Done"
          : step.status === "active"
            ? "In progress"
            : step.status === "error"
              ? "Stopped"
              : "Waiting";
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

function evidenceRow(item, index) {
  const statusLabel =
    item.status === "covered"
      ? "Covered"
      : item.status === "partial"
        ? "Needs review"
        : "Gap";
  const missing = (item.missing || [])
    .map((group) => group.join(" / "))
    .join(", ");
  const quote = item.evidence
    ? `<p class="evidence-quote">${escapeHtml(item.evidence)}</p>`
    : "";
  const missingText = missing
    ? `<p class="evidence-missing"><strong>Missing:</strong> ${escapeHtml(missing)}</p>`
    : "";
  return `<article class="evidence-row ${escapeHtml(item.status)}"><span class="evidence-num">${String(
    index + 1,
  ).padStart(2, "0")}</span><div class="evidence-main"><div class="evidence-title-row"><h4 class="evidence-title">${escapeHtml(
    item.text,
  )}</h4><span class="status ${escapeHtml(item.status)}">${statusLabel}</span></div>${quote}${missingText}</div></article>`;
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
    ? `Salary signals: ${salaries.join(" · ")}`
    : "";
  $("research-salary").hidden = !salaries.length;
  $("research-stack").innerHTML = stack
    .slice(0, 10)
    .map((skill) => `<span class="chip">${escapeHtml(skill)}</span>`)
    .join("");
  const note = $("research-note");
  if (research.status === "error") {
    note.textContent = "Could not reach that URL. Scoring continued without it.";
    note.hidden = false;
  } else if (!salaries.length && !stack.length) {
    note.textContent = "No salary or stack signals found on that page.";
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
  $("report-band").textContent = result.band;
  $("report-band").className = `band ${band}`;
  $("report-coverage").textContent = `Coverage ${coverage}%`;
  const fill = $("score-bar-fill");
  fill.style.width = `${coverage}%`;
  fill.className = `fill ${band}`;
  const parts = [`${covered} of ${total} requirements covered`];
  if (partial) {
    parts.push(
      `${partial} ${partial === 1 ? "needs" : "need"} review`,
    );
  }
  if (gaps) {
    parts.push(`${gaps} ${gaps === 1 ? "gap" : "gaps"}`);
  }
  $("report-summary").textContent = `${parts.join(". ")}.`;
  $("evidence-count").textContent = `${covered} covered / ${partial} review / ${gaps} gap${
    gaps === 1 ? "" : "s"
  }`;
  $("evidence-list").innerHTML = requirements.length
    ? requirements.map(evidenceRow).join("")
    : '<div class="empty"><p>No requirements found in this job description.</p><p>Try a post with a clear requirements section.</p></div>';
  const skills = result.cv_skills || [];
  $("skills-count").textContent = `${skills.length} skills found`;
  $("skills-list").innerHTML =
    skills
      .slice(0, 10)
      .map(
        (skill) => `<span class="chip">${escapeHtml(skill)}</span>`,
      )
      .join("") +
    (skills.length > 10
      ? `<span class="chip chip-more">+${skills.length - 10} more</span>`
      : "");
  $("years-list").textContent = (result.cv_years || []).join(" · ");
  renderBadges(result);
  renderResearch(result);
  $("outreach-text").textContent =
    result.outreach || "No draft for this report.";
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
