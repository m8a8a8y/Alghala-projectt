const state = {
  dashboard: null,
  filteredUseCases: [],
};

const kpiGrid = document.getElementById("kpiGrid");
const highlightsList = document.getElementById("highlightsList");
const lowlightsList = document.getElementById("lowlightsList");
const useCaseTableBody = document.getElementById("useCaseTableBody");
const contractsTableBody = document.getElementById("contractsTableBody");
const keyPartnersContainer = document.getElementById("keyPartnersContainer");
const useCaseRisksContainer = document.getElementById("useCaseRisksContainer");
const supportRequiredContainer = document.getElementById("supportRequiredContainer");
const enablersList = document.getElementById("enablersList");
const roadmapBoard = document.getElementById("roadmapBoard");
const overallEnablerScore = document.getElementById("overallEnablerScore");
const overallEnablerBand = document.getElementById("overallEnablerBand");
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

// Modal elements
const useCaseModal = document.getElementById("useCaseModal");
const modalTitle = document.getElementById("modalTitle");
const modalQuarterTag = document.getElementById("modalQuarterTag");
const modalConfidenceBadge = document.getElementById("modalConfidenceBadge");
const modalRagBadge = document.getElementById("modalRagBadge");
const modalJustification = document.getElementById("modalJustification");
const modalDetailedReasoning = document.getElementById("modalDetailedReasoning");
const modalMilestones = document.getElementById("modalMilestones");
const modalIssues = document.getElementById("modalIssues");
const modalSupport = document.getElementById("modalSupport");
const modalClose = document.getElementById("modalClose");

function pillClass(value) {
  const normalized = String(value || "").toLowerCase();
  if (normalized.includes("high") || normalized.includes("red") || normalized.includes("critical")) return "high";
  if (normalized.includes("medium") || normalized.includes("amber")) return "medium";
  if (normalized.includes("low") || normalized.includes("green")) return "low";
  if (normalized.includes("signed") || normalized.includes("done")) return "signed";
  if (normalized.includes("review") || normalized.includes("pending")) return "review";
  return "done";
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
  if (!items || !items.length) {
    listElement.innerHTML = `<li>No entries captured.</li>`;
    return;
  }
  listElement.innerHTML = items.map((item) => `<li>${escapeHtml(item)}</li>`).join("");
}

function renderRoadmapBoard(roadmap) {
  const columns = ["Q1", "Q2", "Q3", "Q4", "TBD"];
  const roadmapMap = {};

  (roadmap || []).forEach((col) => {
    roadmapMap[col.quarter] = col;
  });

  roadmapBoard.innerHTML = columns
    .map((colKey) => {
      const colData = roadmapMap[colKey] || { quarter: colKey, count: 0, items: [] };
      const hasItems = colData.items && colData.items.length > 0;

      const cardsHtml = hasItems
        ? colData.items
            .map(
              (item, idx) => `
                <div class="roadmap-card" data-col="${escapeHtml(colKey)}" data-idx="${idx}">
                  <div class="roadmap-card-name">${escapeHtml(item.name)}</div>
                  <div class="roadmap-card-badges">
                    <span class="pill ${pillClass(item.ragStatus)}">RAG: ${escapeHtml(item.ragStatus || "Amber")}</span>
                    <span class="pill ${pillClass(item.confidence)}">${escapeHtml(item.confidence || "Medium")} Conf.</span>
                  </div>
                </div>
              `
            )
            .join("")
        : `<div class="empty-state compact">No Use Cases</div>`;

      return `
        <div class="roadmap-column ${hasItems ? "" : "empty"}">
          <div class="roadmap-column-header">
            <h4>${colKey}</h4>
            <span class="column-count-tag">${colData.count}</span>
          </div>
          <div class="roadmap-card-list">
            ${cardsHtml}
          </div>
        </div>
      `;
    })
    .join("");

  roadmapBoard.querySelectorAll(".roadmap-card").forEach((cardEl) => {
    cardEl.addEventListener("click", () => {
      const colKey = cardEl.dataset.col;
      const idx = parseInt(cardEl.dataset.idx, 10);
      const itemData = roadmapMap[colKey]?.items?.[idx];
      if (itemData) {
        openUseCaseModal(itemData);
      }
    });
  });
}

function openUseCaseModal(item) {
  modalTitle.textContent = item.name || "Use Case Detail";
  modalQuarterTag.textContent = item.estimatedQuarter || "TBD";
  modalConfidenceBadge.textContent = `${item.confidence || "Medium"} Confidence`;
  modalConfidenceBadge.className = `pill ${pillClass(item.confidence)}`;
  modalRagBadge.textContent = `RAG: ${item.ragStatus || "Amber"}`;
  modalRagBadge.className = `pill ${pillClass(item.ragStatus)}`;

  modalJustification.textContent = item.justification || "No explicit justification provided.";

  renderBulletList(modalDetailedReasoning, item.detailedReasoning || ["Readiness analysis evaluated based on slide details."]);
  renderBulletList(modalMilestones, item.criticalMilestones || ["No explicit critical milestones captured."]);

  const issuesList = item.issues && item.issues.length ? item.issues.join("; ") : "No active risks reported.";
  modalIssues.textContent = issuesList;
  modalSupport.textContent = item.supportRequired || "No specific support requested.";

  useCaseModal.classList.remove("hidden");
}

function closeUseCaseModal() {
  useCaseModal.classList.add("hidden");
}

function renderContracts(contracts) {
  contractsTableBody.innerHTML = (contracts || [])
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

function renderKeyPartners(keyPartners) {
  if (!keyPartners || !keyPartners.length) {
    keyPartnersContainer.innerHTML = `<div class="empty-state">No partner contracts found in Excel tracker.</div>`;
    return;
  }

  keyPartnersContainer.innerHTML = keyPartners
    .map(
      (kp) => `
        <div class="partner-card">
          <div class="partner-card-head">
            <div>
              <h4 class="partner-title">${escapeHtml(kp.partner)}</h4>
              <span class="active-count-badge">${escapeHtml(kp.activeUseCasesLabel || `${kp.count || 1} Active Use Cases`)}</span>
            </div>
            <span class="pill ${pillClass(kp.overallStatus || kp.status)}">${escapeHtml(kp.overallStatus || kp.status || "In Progress")}</span>
          </div>
          <div class="partner-card-body">
            <p class="partner-use-cases">${escapeHtml(kp.useCasesText || kp.useCase || "Unmapped Use Case")}</p>
            <div class="partner-meta-row">
              <span class="meta-label">Overall Status:</span>
              <span class="meta-val">${escapeHtml(kp.overallStatus || kp.status || "In Progress")}</span>
            </div>
            <div class="partner-meta-row">
              <span class="meta-label">Next Action:</span>
              <span class="meta-val highlight-action">${escapeHtml(kp.nextStep)}</span>
            </div>
          </div>
        </div>
      `
    )
    .join("");
}

function renderUseCaseRisks(useCaseRisks) {
  if (!useCaseRisks || !useCaseRisks.length) {
    useCaseRisksContainer.innerHTML = `<div class="empty-state">No use case risk data available.</div>`;
    return;
  }

  useCaseRisksContainer.innerHTML = useCaseRisks
    .map(
      (ucr) => `
        <div class="exec-card">
          <div class="exec-card-head">
            <strong>${escapeHtml(ucr.useCase)}</strong>
            <span class="pill ${pillClass(ucr.ragBadge)}">Risk: ${escapeHtml(ucr.riskLevel)}</span>
          </div>
          <p><strong>Issue / Risk:</strong> ${escapeHtml(ucr.risk)}</p>
          <p><strong>Status & Impact:</strong> ${escapeHtml(ucr.statusImpact)}</p>
        </div>
      `
    )
    .join("");
}

function renderSupportRequired(supportData) {
  const groups = supportData?.groups || [];
  if (!groups.length) {
    supportRequiredContainer.innerHTML = `<div class="empty-state">No support requests captured in PowerPoint files.</div>`;
    return;
  }

  supportRequiredContainer.innerHTML = groups
    .map(
      (grp) => `
        <div class="support-group">
          <div class="support-group-title">
            <span>${escapeHtml(grp.category)}</span>
            <span class="pill timeline">${grp.count} Use Cases</span>
          </div>
          <ul class="bullet-list">
            ${(grp.items || [])
              .map(
                (item) => `
                  <li><strong>${escapeHtml(item.useCase)}:</strong> ${escapeHtml(item.support)}</li>
                `
              )
              .join("")}
          </ul>
        </div>
      `
    )
    .join("");
}

function renderEnablers(enablers) {
  if (!enablers || !enablers.length) {
    enablersList.innerHTML = `<div class="empty-state">No IT Enabler updates captured from weekly tracker.</div>`;
    return;
  }

  enablersList.innerHTML = enablers
    .map(
      (item) => `
        <div class="enabler-card">
          <div class="enabler-card-header">
            <strong class="enabler-title">${escapeHtml(item.label)}</strong>
            <span class="pill ${pillClass(item.status)}">${escapeHtml(item.status || "TBD")}</span>
          </div>
          <div class="enabler-card-body">
            <span class="meta-label">Current State:</span>
            <p class="enabler-state-text">${escapeHtml(item.currentState || item.status || "Update extracted from uploaded file")}</p>
            ${
              item.progress != null
                ? `<div class="explicit-progress-chip">Explicit Progress: <strong>${item.progress}%</strong></div>`
                : ""
            }
          </div>
        </div>
      `
    )
    .join("");
}

function renderUseCasesTable(useCases) {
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
  renderRoadmapBoard(dashboard.roadmap || []);
  renderBulletList(highlightsList, dashboard.highlights || []);
  renderBulletList(lowlightsList, dashboard.lowlights || []);
  renderContracts(dashboard.contracts || []);
  renderKeyPartners(dashboard.keyPartners || []);
  renderUseCaseRisks(dashboard.useCaseRisks || []);
  renderSupportRequired(dashboard.supportRequired || {});
  renderEnablers(dashboard.enablers || []);
  renderUseCasesTable(state.filteredUseCases);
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
  renderUseCasesTable(filtered);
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
  modalClose.addEventListener("click", closeUseCaseModal);
  useCaseModal.addEventListener("click", (event) => {
    if (event.target === useCaseModal) {
      closeUseCaseModal();
    }
  });

  initNavigation();
}

init();
