const state = {
  dashboard: null,
  filteredUseCases: [],
};

const kpiGrid = document.getElementById("kpiGrid");
const highlightsList = document.getElementById("highlightsList");
const lowlightsList = document.getElementById("lowlightsList");
const useCaseTableBody = document.getElementById("useCaseTableBody");
const contractsTableBody = document.getElementById("contractsTableBody");
const riskCategoryList = document.getElementById("riskCategoryList");
const enablersList = document.getElementById("enablersList");
const timelineList = document.getElementById("timelineList");
const changesList = document.getElementById("changesList");
const businessFunctionList = document.getElementById("businessFunctionList");
const logicalGroupList = document.getElementById("logicalGroupList");
const deliveryModelList = document.getElementById("deliveryModelList");
const keyPartnerList = document.getElementById("keyPartnerList");
const overallEnablerScore = document.getElementById("overallEnablerScore");
const overallEnablerBand = document.getElementById("overallEnablerBand");
const changesCountTag = document.getElementById("changesCountTag");
const useCaseSearch = document.getElementById("useCaseSearch");
const weeklyUpload = document.getElementById("weeklyUpload");
const contractUpload = document.getElementById("contractUpload");
const weeklyUploadLabel = document.getElementById("weeklyUploadLabel");
const contractUploadLabel = document.getElementById("contractUploadLabel");
const uploadForm = document.getElementById("uploadForm");
const generateButton = document.getElementById("generateButton");
const summaryText = document.getElementById("summaryText");
const weekLabel = document.getElementById("weekLabel");
const weeklyFileName = document.getElementById("weeklyFileName");
const contractFileName = document.getElementById("contractFileName");
const generatedAt = document.getElementById("generatedAt");
const aiProvider = document.getElementById("aiProvider");
const demoBadge = document.getElementById("demoBadge");
const aiBadge = document.getElementById("aiBadge");
const messageBanner = document.getElementById("messageBanner");
const navItems = Array.from(document.querySelectorAll(".nav-item[data-section]"));
const sectionPanels = Array.from(document.querySelectorAll("[data-section-panel]"));

function pillClass(value) {
  const normalized = String(value || "").toLowerCase();
  if (normalized.includes("high")) return "high";
  if (normalized.includes("medium")) return "medium";
  if (normalized.includes("low")) return "low";
  if (normalized.includes("signed")) return "signed";
  if (normalized.includes("review")) return "review";
  if (normalized.includes("released")) return "po";
  if (normalized.includes("pending")) return "pending";
  if (normalized.includes("new")) return "new";
  if (normalized.includes("timeline")) return "timeline";
  if (normalized.includes("progress")) return "progress";
  if (normalized.includes("status")) return "status";
  return "done";
}

function quarterTone(quarter) {
  if (String(quarter).includes("Q1")) return "#5b8def";
  if (String(quarter).includes("Q2")) return "#18a871";
  if (String(quarter).includes("Q3")) return "#f2a93b";
  if (String(quarter).includes("Q4")) return "#ef4b5e";
  return "#94a3b8";
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;")
    .replaceAll("'", "&#39;");
}

function showBanner(message, kind = "success") {
  messageBanner.textContent = message;
  messageBanner.className = `message-banner ${kind}`;
}

function hideBanner() {
  messageBanner.className = "message-banner hidden";
  messageBanner.textContent = "";
}

function setActiveNav(sectionId) {
  navItems.forEach((item) => {
    const isActive = item.dataset.section === sectionId;
    item.classList.toggle("active", isActive);
    item.setAttribute("aria-current", isActive ? "page" : "false");
  });
}

function scrollToDashboardSection(sectionId, updateHash = true) {
  const section = document.getElementById(sectionId);
  if (!section) return;

  setActiveNav(sectionId);
  section.scrollIntoView({ behavior: "smooth", block: "start" });

  if (updateHash) {
    history.replaceState(null, "", `#${sectionId}`);
  }
}

function initNavigation() {
  navItems.forEach((item) => {
    item.addEventListener("click", () => scrollToDashboardSection(item.dataset.section));
  });

  const initialSection = window.location.hash.replace("#", "");
  if (initialSection && document.getElementById(initialSection)) {
    setTimeout(() => scrollToDashboardSection(initialSection, false), 100);
  }

  const observer = new IntersectionObserver(
    (entries) => {
      const visibleEntry = entries
        .filter((entry) => entry.isIntersecting)
        .sort((a, b) => b.intersectionRatio - a.intersectionRatio)[0];

      if (visibleEntry?.target?.id) {
        setActiveNav(visibleEntry.target.id);
      }
    },
    {
      root: null,
      rootMargin: "-20% 0px -65% 0px",
      threshold: [0.1, 0.25, 0.5],
    }
  );

  sectionPanels.forEach((section) => observer.observe(section));
}

function renderKpis(kpis) {
  kpiGrid.innerHTML = kpis
    .map(
      (kpi) => `
        <article class="kpi-card">
          <p class="kpi-label">${escapeHtml(kpi.label)}</p>
          <div class="kpi-value">
            <strong>${kpi.value}</strong>
            <span class="kpi-chip" style="background:${kpi.color}">${escapeHtml(kpi.shortLabel || kpi.label.split(" ")[0])}</span>
          </div>
          <p class="delta ${kpi.trend}">${escapeHtml(kpi.delta)}</p>
        </article>
      `
    )
    .join("");
}

function renderBulletList(listElement, items) {
  listElement.innerHTML = items.map((item) => `<li>${escapeHtml(item)}</li>`).join("");
}

function renderBreakdown(listElement, items) {
  if (!items.length) {
    listElement.innerHTML = `<div class="empty-state">No data available.</div>`;
    return;
  }

  const maxCount = Math.max(...items.map((item) => Number(item.count || 0)), 1);
  listElement.innerHTML = items
    .map(
      (item) => `
        <div class="bar-row">
          <strong>${escapeHtml(item.label)}</strong>
          <div class="bar-track">
            <div class="bar-fill" style="width:${(Number(item.count || 0) / maxCount) * 100}%;background:${item.color || "#315efb"}"></div>
          </div>
          <span>${item.count}</span>
        </div>
      `
    )
    .join("");
}

function renderUseCases(useCases) {
  useCaseTableBody.innerHTML = useCases
    .map(
      (useCase) => `
        <tr>
          <td>${useCase.id}</td>
          <td><strong>${escapeHtml(useCase.name)}</strong></td>
          <td>${escapeHtml(useCase.businessFunction || "-")}</td>
          <td>${escapeHtml(useCase.logicalGroup || "-")}</td>
          <td>${escapeHtml(useCase.deliveryModel || "-")}</td>
          <td>${escapeHtml(useCase.partner || "-")}</td>
          <td class="status-summary">${escapeHtml(useCase.status)}</td>
          <td><span class="pill ${pillClass(useCase.risk)}">${escapeHtml(useCase.risk)}</span></td>
          <td>${escapeHtml(useCase.goLive)}</td>
          <td>${escapeHtml(useCase.lastUpdate)}</td>
        </tr>
      `
    )
    .join("");
}

function renderContracts(contracts) {
  contractsTableBody.innerHTML = contracts
    .map(
      (contract) => `
        <tr>
          <td><strong>${escapeHtml(contract.partner)}</strong></td>
          <td>${escapeHtml(contract.useCase)}</td>
          <td><span class="pill ${pillClass(contract.status)}">${escapeHtml(contract.status)}</span></td>
          <td>${escapeHtml(contract.approvals)}</td>
          <td>${escapeHtml(contract.nextStep)}</td>
        </tr>
      `
    )
    .join("");
}

function renderRiskBars(riskCategories) {
  if (!riskCategories.length) {
    riskCategoryList.innerHTML = `<div class="empty-state">No risk data available.</div>`;
    return;
  }
  const maxRisk = Math.max(...riskCategories.map((item) => item.count), 1);
  riskCategoryList.innerHTML = riskCategories
    .map(
      (item) => `
        <div class="bar-row">
          <strong>${escapeHtml(item.label)}</strong>
          <div class="bar-track">
            <div class="bar-fill" style="width:${(item.count / maxRisk) * 100}%;background:${item.color}"></div>
          </div>
          <span>${item.count}</span>
        </div>
      `
    )
    .join("");
}

function renderEnablers(enablers) {
  if (!enablers.length) {
    enablersList.innerHTML = `<div class="empty-state">No enabler data available.</div>`;
    overallEnablerScore.textContent = "0%";
    overallEnablerBand.textContent = "-";
    return;
  }
  const average = Math.round(
    enablers.reduce((sum, item) => sum + Number(item.progress || 0), 0) / Math.max(enablers.length, 1)
  );

  overallEnablerScore.textContent = `${average}%`;
  overallEnablerBand.textContent = average >= 70 ? "On Track" : average >= 45 ? "Watch" : "At Risk";

  enablersList.innerHTML = enablers
    .map(
      (item) => `
        <div class="bar-row">
          <strong>${escapeHtml(item.label)}</strong>
          <div class="bar-track">
            <div class="bar-fill" style="width:${item.progress}%;background:linear-gradient(90deg, #7da4ff, #315efb)"></div>
          </div>
          <span>${item.progress}%</span>
        </div>
      `
    )
    .join("");
}

function renderTimeline(roadmap) {
  if (!roadmap.length) {
    timelineList.innerHTML = `<div class="empty-state">No roadmap data available.</div>`;
    return;
  }

  timelineList.innerHTML = roadmap
    .map(
      (quarter) => `
        <section class="roadmap-quarter">
          <div class="timeline-head roadmap-head">
            <strong>${escapeHtml(quarter.quarter)}</strong>
            <span class="timeline-quarter" style="background:${quarterTone(quarter.quarter)}">${quarter.count} use cases</span>
          </div>
          <div class="roadmap-items">
            ${quarter.items
              .map(
                (item) => `
                  <div class="roadmap-item">
                    <div class="roadmap-item-head">
                      <strong>${escapeHtml(item.name)}</strong>
                      <span class="pill ${pillClass(item.risk)}">${escapeHtml(item.risk)}</span>
                    </div>
                    <p>${escapeHtml(item.businessFunction)} | ${escapeHtml(item.logicalGroup)} | ${escapeHtml(item.deliveryModel)}</p>
                    <p class="roadmap-meta">Start: ${escapeHtml(item.started)} | Partner: ${escapeHtml(item.partner)}</p>
                  </div>
                `
              )
              .join("")}
          </div>
        </section>
      `
    )
    .join("");
}

function renderChanges(changes) {
  changesCountTag.textContent = `${changes.length} changes`;
  changesList.innerHTML = changes
    .map(
      (change) => `
        <div class="change-item">
          <div class="change-head">
            <strong>${escapeHtml(change.useCase)}</strong>
            <span class="pill ${pillClass(change.type)}">${escapeHtml(change.type)}</span>
          </div>
          <p>${escapeHtml(change.detail)}</p>
        </div>
      `
    )
    .join("");
}

function renderMeta(meta) {
  summaryText.textContent = meta.summary || "";
  weekLabel.textContent = meta.weekLabel || "-";
  weeklyFileName.textContent = meta.sourceFiles?.weeklyTracker || "Not uploaded";
  contractFileName.textContent = meta.sourceFiles?.contractTracker || "Not uploaded";
  generatedAt.textContent = meta.generatedAt || "-";
  const providerLabel = meta.aiModel ? `${meta.aiProvider} / ${meta.aiModel}` : meta.aiProvider || "Local rules";
  aiProvider.textContent = providerLabel;
  demoBadge.textContent = state.dashboard?.useCases?.length ? "Live data" : "Awaiting upload";
  aiBadge.textContent = `AI: ${providerLabel}`;
}

function renderDashboard(dashboard) {
  state.dashboard = dashboard;
  state.filteredUseCases = dashboard.useCases || [];

  renderMeta(dashboard.meta || {});
  renderKpis(dashboard.kpis || []);
  renderBulletList(highlightsList, dashboard.highlights || []);
  renderBulletList(lowlightsList, dashboard.lowlights || []);
  renderUseCases(state.filteredUseCases);
  renderContracts(dashboard.contracts || []);
  renderRiskBars(dashboard.riskCategories || []);
  renderEnablers(dashboard.enablers || []);
  renderBreakdown(businessFunctionList, dashboard.businessFunctions || []);
  renderBreakdown(logicalGroupList, dashboard.logicalGroups || []);
  renderBreakdown(deliveryModelList, dashboard.deliveryModels || []);

  keyPartnerList.innerHTML = (dashboard.keyPartners || [])
    .map(
      (item) => `
        <div class="bar-row">
          <strong>${escapeHtml(item.label)}</strong>
          <div class="bar-track">
            <div class="bar-fill" style="width:${Math.max(item.count, 1) * 12}%;background:${item.color || "#315efb"}"></div>
          </div>
          <span>${item.count}</span>
        </div>
      `
    )
    .join("");

  renderTimeline(dashboard.roadmap || []);
  renderChanges(dashboard.changes || []);
}

function filterUseCases(query) {
  if (!state.dashboard) return;
  const normalized = query.trim().toLowerCase();
  const filtered = (state.dashboard.useCases || []).filter((useCase) => {
    return [
      useCase.name,
      useCase.status,
      useCase.lastUpdate,
      useCase.goLive,
      useCase.businessFunction,
      useCase.logicalGroup,
      useCase.deliveryModel,
      useCase.partner,
    ]
      .join(" ")
      .toLowerCase()
      .includes(normalized);
  });
  state.filteredUseCases = filtered;
  renderUseCases(filtered);
}

function updateUploadLabel(input, labelElement, fallbackLabel) {
  const file = input.files?.[0];
  labelElement.textContent = file ? `${file.name} selected` : fallbackLabel;
}

async function fetchDashboard() {
  const response = await fetch("/api/dashboard");
  const data = await response.json();
  renderDashboard(data);
}

async function fetchAiStatus() {
  const response = await fetch("/api/ai-status");
  const data = await response.json();
  const label = data.model ? `${data.provider} / ${data.model}` : data.provider;
  aiBadge.textContent = `AI: ${label}`;
}

async function submitFiles(event) {
  event.preventDefault();
  hideBanner();

  if (!weeklyUpload.files?.[0] || !contractUpload.files?.[0]) {
    showBanner("Please choose both files before generating the executive summary.", "error");
    return;
  }

  const formData = new FormData();
  formData.append("weeklyTracker", weeklyUpload.files[0]);
  formData.append("contractTracker", contractUpload.files[0]);

  generateButton.disabled = true;
  generateButton.textContent = "Generating...";

  try {
    const response = await fetch("/api/analyze", { method: "POST", body: formData });
    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.error || "Failed to analyze files.");
    }

    renderDashboard(data);
    showBanner("Executive summary refreshed from the uploaded weekly files.", "success");
  } catch (error) {
    showBanner(error.message || "Something went wrong while generating the dashboard.", "error");
  } finally {
    generateButton.disabled = false;
    generateButton.textContent = "Generate Executive Summary";
  }
}

function init() {
  fetchDashboard().catch(() => {
    showBanner("Unable to load the dashboard API. Make sure the local server is running.", "error");
  });
  fetchAiStatus().catch(() => {});

  useCaseSearch.addEventListener("input", (event) => filterUseCases(event.target.value));
  weeklyUpload.addEventListener("change", () =>
    updateUploadLabel(weeklyUpload, weeklyUploadLabel, "Select PowerPoint file")
  );
  contractUpload.addEventListener("change", () =>
    updateUploadLabel(contractUpload, contractUploadLabel, "Select Excel file")
  );
  uploadForm.addEventListener("submit", submitFiles);
  initNavigation();
}

init();
