const state = {
  weekLabel: "Week of 26 Jun 2026",
  kpis: [
    { label: "Total Use Cases", value: 21, delta: "+2 vs last week", trend: "positive", color: "#315efb" },
    { label: "In Progress", value: 12, delta: "+1 vs last week", trend: "positive", color: "#f2a93b" },
    { label: "Deployed", value: 1, delta: "No change", trend: "neutral", color: "#18a871" },
    { label: "Go-Live by Q3", value: 9, delta: "+1 vs last week", trend: "positive", color: "#7f56f9" },
    { label: "High Risks", value: 3, delta: "No change", trend: "neutral", color: "#ef4b5e" },
    { label: "Delayed", value: 2, delta: "-1 vs last week", trend: "positive", color: "#ff7c2c" }
  ],
  highlights: [
    "Phase 2 discovery started for Enhanced Due Diligence after sign-off on the scope.",
    "CoCaptain completed second system assessment and finalized the proposal baseline.",
    "Curve Analytics delivered the live price feature and began full S&D overlay validation.",
    "Xebia contract moved to signed status for the GCP implementation stream.",
    "SAP Joule unit testing closed the priority defects for the ATC workstream."
  ],
  lowlights: [
    "GCP landing zone configuration is still pending for Physical Optionality.",
    "Cybersecurity approval is delaying kickoff for the CoCaptain onboarding path.",
    "EY legal comments on the NDA are slowing the contract closure cycle.",
    "Cross-team adoption remains weak for one of the analytics pilots."
  ],
  useCases: [
    {
      id: 1,
      name: "Enhanced Due Diligence",
      status: "Phase 1 MVP is under development. Phase 2 discovery has started with business alignment completed.",
      risk: "High",
      goLive: "Q3 2026",
      lastUpdate: "Discovery workshop completed"
    },
    {
      id: 2,
      name: "CoCaptain",
      status: "Second system assessment completed. Proposal finalized and project planning is in progress.",
      risk: "High",
      goLive: "Q3 2026",
      lastUpdate: "Security feedback added"
    },
    {
      id: 3,
      name: "Shipping Optimization V3",
      status: "UAT demo presented to ATC. Contract finalization is in progress with management review pending.",
      risk: "Medium",
      goLive: "Q2 2026",
      lastUpdate: "UAT demo presented"
    },
    {
      id: 4,
      name: "Curve Analytics",
      status: "Live price feature implemented. Full Oil S&D overlay implementation is progressing.",
      risk: "Medium",
      goLive: "Q3 2026",
      lastUpdate: "Feature delivered"
    },
    {
      id: 5,
      name: "Enterprise Intelligence",
      status: "Data automation pipeline established for biofuels. Daily market snapshots are now generated.",
      risk: "Medium",
      goLive: "TBD",
      lastUpdate: "Daily snapshot added"
    },
    {
      id: 6,
      name: "Physical Optionality",
      status: "DSA completed. Preparing the GCP environment and SAP connection setup.",
      risk: "Medium",
      goLive: "Q3 2026",
      lastUpdate: "Environment prep pending"
    },
    {
      id: 7,
      name: "Signal Generation",
      status: "UAT on hold because end users still find it difficult to validate statistical signals.",
      risk: "Low",
      goLive: "TBD",
      lastUpdate: "Adoption challenge raised"
    },
    {
      id: 8,
      name: "SAP Joule",
      status: "Planning the Joule Premium AI unit in ATC. SuccessFactors integration path is being confirmed.",
      risk: "Medium",
      goLive: "Q3 2026",
      lastUpdate: "Unit testing completed"
    }
  ],
  contracts: [
    { partner: "EY", status: "Under Legal Review", approvals: "Legal pending", nextStep: "Resolve NDA comments" },
    { partner: "Xebia", status: "Contract Signed", approvals: "Approved", nextStep: "Kickoff execution" },
    { partner: "SAP", status: "PO Released", approvals: "Finance approved", nextStep: "SOW sign" },
    { partner: "Palantir", status: "Pending Signature", approvals: "Final business sign-off", nextStep: "Awaiting signature" },
    { partner: "Aramco Internal", status: "N/A", approvals: "N/A", nextStep: "No action" }
  ],
  riskCategories: [
    { label: "GCP Dependency", count: 6, color: "#ef4444" },
    { label: "Cybersecurity", count: 3, color: "#ff8a00" },
    { label: "Vendor / Partner", count: 3, color: "#f2a93b" },
    { label: "SAP Dependency", count: 2, color: "#5b8def" },
    { label: "Adoption / Change", count: 2, color: "#11a6aa" }
  ],
  enablers: [
    { label: "GCP Landing Zone", progress: 75 },
    { label: "SAP CCA (GCP)", progress: 60 },
    { label: "SSO Integration", progress: 80 },
    { label: "Data Platform", progress: 50 }
  ],
  changes: [
    { useCase: "Curve Analytics", detail: "Live price feature implemented", type: "Status Updated" },
    { useCase: "Enterprise Intelligence", detail: "Added daily market snapshot", type: "Progress Update" },
    { useCase: "CoCaptain", detail: "Cybersecurity feedback delaying kickoff", type: "Risk Updated" },
    { useCase: "Enhanced Due Diligence", detail: "Phase 1 MVP build started", type: "Status Updated" },
    { useCase: "Shipping Optimization V3", detail: "Demo scheduled for management committee", type: "Progress Update" }
  ]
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
const overallEnablerScore = document.getElementById("overallEnablerScore");
const overallEnablerBand = document.getElementById("overallEnablerBand");
const changesCountTag = document.getElementById("changesCountTag");
const useCaseSearch = document.getElementById("useCaseSearch");
const weeklyUpload = document.getElementById("weeklyUpload");
const contractUpload = document.getElementById("contractUpload");
const weeklyUploadLabel = document.getElementById("weeklyUploadLabel");
const contractUploadLabel = document.getElementById("contractUploadLabel");
const generateButton = document.getElementById("generateButton");

function pillClass(value) {
  const normalized = value.toLowerCase();

  if (normalized.includes("high")) return "high";
  if (normalized.includes("medium")) return "medium";
  if (normalized.includes("low")) return "low";
  if (normalized.includes("signed")) return "signed";
  if (normalized.includes("review")) return "under-review";
  if (normalized.includes("released")) return "po-issued";
  if (normalized.includes("pending")) return "pending";
  if (normalized.includes("approved")) return "approval";
  if (normalized.includes("no action")) return "complete";

  return "in-progress";
}

function quarterTone(quarter) {
  if (quarter.includes("Q2")) return "#18a871";
  if (quarter.includes("Q3")) return "#f2a93b";
  return "#5b8def";
}

function renderKpis() {
  kpiGrid.innerHTML = state.kpis
    .map(
      (kpi) => `
        <article class="kpi-card">
          <p class="kpi-label">${kpi.label}</p>
          <div class="kpi-value">
            <strong>${kpi.value}</strong>
            <span class="kpi-chip" style="background:${kpi.color}">${kpi.label.split(" ")[0]}</span>
          </div>
          <p class="delta ${kpi.trend}">${kpi.delta}</p>
        </article>
      `
    )
    .join("");
}

function renderBulletList(listElement, items) {
  listElement.innerHTML = items.map((item) => `<li>${item}</li>`).join("");
}

function renderUseCases(filter = "") {
  const query = filter.trim().toLowerCase();
  const filtered = state.useCases.filter((useCase) => {
    return (
      useCase.name.toLowerCase().includes(query) ||
      useCase.status.toLowerCase().includes(query) ||
      useCase.lastUpdate.toLowerCase().includes(query)
    );
  });

  useCaseTableBody.innerHTML = filtered
    .map(
      (useCase) => `
        <tr>
          <td>${useCase.id}</td>
          <td><strong>${useCase.name}</strong></td>
          <td class="status-summary">${useCase.status}</td>
          <td><span class="pill ${pillClass(useCase.risk)}">${useCase.risk}</span></td>
          <td>${useCase.goLive}</td>
          <td>${useCase.lastUpdate}</td>
        </tr>
      `
    )
    .join("");
}

function renderContracts() {
  contractsTableBody.innerHTML = state.contracts
    .map(
      (contract) => `
        <tr>
          <td><strong>${contract.partner}</strong></td>
          <td><span class="pill ${pillClass(contract.status)}">${contract.status}</span></td>
          <td>${contract.approvals}</td>
          <td>${contract.nextStep}</td>
        </tr>
      `
    )
    .join("");
}

function renderBars() {
  const maxRisk = Math.max(...state.riskCategories.map((item) => item.count));
  riskCategoryList.innerHTML = state.riskCategories
    .map(
      (item) => `
        <div class="bar-row">
          <strong>${item.label}</strong>
          <div class="bar-track">
            <div class="bar-fill" style="width:${(item.count / maxRisk) * 100}%;background:${item.color}"></div>
          </div>
          <span>${item.count}</span>
        </div>
      `
    )
    .join("");

  const average = Math.round(
    state.enablers.reduce((sum, item) => sum + item.progress, 0) / state.enablers.length
  );
  overallEnablerScore.textContent = `${average}%`;
  overallEnablerBand.textContent = average >= 70 ? "On Track" : "Needs Focus";

  enablersList.innerHTML = state.enablers
    .map(
      (item) => `
        <div class="bar-row">
          <strong>${item.label}</strong>
          <div class="bar-track">
            <div class="bar-fill" style="width:${item.progress}%;background:linear-gradient(90deg, #7da4ff, #315efb)"></div>
          </div>
          <span>${item.progress}%</span>
        </div>
      `
    )
    .join("");
}

function renderTimeline() {
  const timelineItems = state.useCases
    .filter((useCase) => useCase.goLive !== "TBD")
    .slice(0, 5);

  timelineList.innerHTML = timelineItems
    .map(
      (item) => `
        <div class="timeline-item">
          <div class="timeline-head">
            <strong>${item.name}</strong>
            <span class="timeline-quarter" style="background:${quarterTone(item.goLive)}">${item.goLive}</span>
          </div>
          <p>${item.lastUpdate}</p>
        </div>
      `
    )
    .join("");
}

function renderChanges() {
  changesCountTag.textContent = `${state.changes.length} changes detected`;
  changesList.innerHTML = state.changes
    .map(
      (change) => `
        <div class="change-item">
          <div class="change-head">
            <strong>${change.useCase}</strong>
            <span class="pill ${pillClass(change.type)}">${change.type}</span>
          </div>
          <p>${change.detail}</p>
        </div>
      `
    )
    .join("");
}

function updateUploadLabel(input, labelElement, fallbackLabel) {
  const file = input.files?.[0];
  labelElement.textContent = file ? `${file.name} selected` : fallbackLabel;
}

function simulateGeneration() {
  generateButton.disabled = true;
  generateButton.textContent = "Generating...";

  setTimeout(() => {
    state.highlights = [
      "Executive summary regenerated from the latest tracker files.",
      "Three projects showed measurable weekly progress, with one contract moving to signed status.",
      "No new critical delays were detected beyond the current cybersecurity dependency.",
      "IT enablers remain above the target threshold with 66% average completion."
    ];

    state.lowlights = [
      "CoCaptain still requires cybersecurity clearance before full kickoff.",
      "GCP environment readiness remains the main blocker for Physical Optionality.",
      "One commercial stream is waiting on legal comments before contract closure."
    ];

    renderBulletList(highlightsList, state.highlights);
    renderBulletList(lowlightsList, state.lowlights);

    generateButton.disabled = false;
    generateButton.textContent = "Executive Summary Ready";
  }, 1400);
}

function init() {
  renderKpis();
  renderBulletList(highlightsList, state.highlights);
  renderBulletList(lowlightsList, state.lowlights);
  renderUseCases();
  renderContracts();
  renderBars();
  renderTimeline();
  renderChanges();

  useCaseSearch.addEventListener("input", (event) => renderUseCases(event.target.value));
  weeklyUpload.addEventListener("change", () =>
    updateUploadLabel(weeklyUpload, weeklyUploadLabel, "No file selected")
  );
  contractUpload.addEventListener("change", () =>
    updateUploadLabel(contractUpload, contractUploadLabel, "No file selected")
  );
  generateButton.addEventListener("click", simulateGeneration);
}

init();
