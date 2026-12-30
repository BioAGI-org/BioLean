// The offline Crux planner supplies every outcome and every minimum plan.
const {scenarios, costs} = JSON.parse(document.getElementById("crux-data").textContent);
const study = document.getElementById("study");
const labels = {open: "Undecided", yes: "Yes", no: "No", conflict: "No rule fits"};
const explanations = {
  yes: "Only the tissue hypothesis fits: in both groups of fish, the rearrangement is a majority in blood and not in muscle.",
  no: "The blood-only hypothesis is ruled out—at least one group fails to match the pattern.",
  conflict: "Neither single-factor hypothesis fits these results. Switch to “Allow interactions” to see which patterns remain possible.",
};

function describe({answer, plans}) {
  if (answer !== "open") return explanations[answer];
  if (plans.length === 2) return "Measuring either missing sample will tell tissue apart from fish group.";
  if (plans[0].length === 2) {
    return "Both missing samples are needed to guarantee an answer, though a single unexpected result could rule out the blood-only pattern early.";
  }
  return plans[0][0] === 1
    ? "Still undecided: measure blood in Group A to settle it."
    : "Still undecided: measure muscle in Group B to settle it.";
}

function updateExample() {
  const {model, blood, muscle} = study.elements;
  const result = scenarios[[model.value, blood.value, muscle.value].join("-")];
  document.getElementById("answer").textContent = labels[result.answer];
  document.getElementById("survivors").textContent =
    result.survivors === 1 ? "1 hypothesis fits" : result.survivors + " hypotheses fit";
  document.getElementById("reason").textContent = describe(result);
}

study.addEventListener("change", updateExample);
// A reset event fires before the browser restores the initial values.
study.addEventListener("reset", () => requestAnimationFrame(updateExample));
const target = document.getElementById("target");
function updateCosts() {
  const [fixed, matching] = costs[target.valueAsNumber - 1];
  document.getElementById("count").textContent = target.value;
  document.getElementById("fixed").textContent = fixed.toLocaleString("en-GB");
  document.getElementById("matching").textContent = matching.toLocaleString("en-GB");
  document.querySelector(".conditional").style.setProperty("--cost", matching / fixed * 100 + "%");
}

target.addEventListener("input", updateCosts);
function syncInputs() {
  updateExample();
  updateCosts();
}
window.addEventListener("pageshow", syncInputs);
syncInputs();
target.hidden = study.hidden = false;

const sections = Array.from(document.querySelectorAll("#sections a"));
const targets = sections.map(link => document.querySelector(link.hash));
function highlightSection() {
  const current = targets.findLastIndex(section => section.getBoundingClientRect().top < 160);
  if (sections[current]?.hasAttribute("aria-current")) return;
  sections.forEach((link, i) => {
    if (i === current) link.setAttribute("aria-current", "location");
    else link.removeAttribute("aria-current");
  });
}
window.addEventListener("scroll", highlightSection, {passive: true});
window.addEventListener("resize", highlightSection);
highlightSection();
