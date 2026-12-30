// The offline Crux planner supplies every outcome and every minimum plan.
const {scenarios, costs} = JSON.parse(document.getElementById("crux-data").textContent);
const study = document.getElementById("study");
const labels = {open: "Open", yes: "Yes", no: "No", conflict: "Model conflict"};
const explanations = {
  yes: "Only the tissue rule fits. Both groups show a majority in blood alone.",
  no: "The blood-only pattern fails in at least one group.",
  conflict: "Neither one-factor rule fits. Allow interactions to see what remains possible.",
};

function describe({answer, plans}) {
  if (answer !== "open") return explanations[answer];
  if (plans.length === 2) return "Either missing observation will distinguish tissue from group.";
  if (plans[0].length === 2) {
    return "Both missing observations are needed to guarantee a verdict, though one contrary result can rule the pattern out.";
  }
  return plans[0][0] === 1
    ? "The answer depends on whether blood in group A shows a majority."
    : "The answer depends on whether muscle in group B shows a majority.";
}

function updateExample() {
  const {model, blood, muscle} = study.elements;
  const result = scenarios[[model.value, blood.value, muscle.value].join("-")];
  document.getElementById("answer").textContent = labels[result.answer];
  document.getElementById("survivors").textContent =
    result.survivors === 1 ? "1 rule fits" : result.survivors + " rules fit";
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
