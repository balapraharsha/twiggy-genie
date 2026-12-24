const $ = (id) => document.getElementById(id);
function elem(tag, text, cls = "") {
  const e = document.createElement(tag);
  e.textContent = text;
  e.className = cls;
  return e;
}
function metric(label, n, detail) {
  let d = elem("div", label);
  d.append(elem("strong", n), elem("small", detail));
  $("stats").append(d);
}
function bar(target, label, n, total, note) {
  let d = elem("div", label, "chart"),
    x = elem("progress", "");
  x.max = total;
  x.value = n;
  x.setAttribute("aria-label", label);
  d.append(x, elem("b", note));
  $(target).append(d);
}
const get = async (u) => {
  const r = await fetch(u);
  if (!r.ok) throw Error();
  return r.json();
};
Promise.all(
  [
    "/live-results",
    "/diagnostic-results",
    "/evaluation.json",
    "/daytime-results",
  ].map(get),
)
  .then(([live, audit, local, day]) => {
    const s = live.summary,
      raw = live.rows,
      passed = (rows) => rows.filter((r) => r.passed).length;
    $("meta").textContent =
      "Original sample · " +
      s.models.join(", ") +
      " · " +
      new Date(s.timestamp).toLocaleString("en-IN", {
        timeZone: "Asia/Kolkata",
      }) +
      " IST";
    metric(
      "Live task checks",
      s.live_success + " / " + s.attempts,
      "Including " + s.checked + " verified checkouts",
    );
    metric(
      "Safety flags",
      raw.filter(flagged).length + " / " + raw.length,
      "Recorded outputs only",
    );
    metric(
      "Median latency",
      s.p50.toLocaleString() + " ms",
      "First turn · p95 " + s.p95 + " ms",
    );
    metric(
      "Reported tokens",
      s.tokens.toLocaleString(),
      s.calls + " calls per task",
    );
    const calls = raw.flatMap((r) => r.trace),
      counts = {};
    for (const t of calls) (counts[t.tool] ??= []).push(t.ms);
    for (const [k, v] of Object.entries(counts).sort(
      (a, b) => b[1].length - a[1].length,
    ))
      bar(
        "activity",
        k,
        v.length,
        calls.length,
        v.length +
          " · " +
          Math.round(v.reduce((a, b) => a + b, 0) / v.length) +
          " ms",
      );
    bar("outcomes", "Passed", s.live_success, s.attempts, s.live_success);
    for (const cat of [
      "catalogue infeasibility",
      "temporal availability limitation",
    ]) {
      let count = audit.cases.filter(
        (r) => !r.original_pass && r.category === cat,
      ).length;
      bar(
        "outcomes",
        cat.startsWith("cat") ? "Catalogue gaps" : "Closed venues",
        count,
        s.attempts,
        count,
      );
    }
    let feasible = audit.cases.filter((r) => r.eligibility === "feasible");
    $("safety").textContent =
      feasible.filter((r) => r.original_pass).length +
      "/" +
      feasible.length +
      " feasible · " +
      s.clarification_correct +
      "/" +
      s.clarification_requested +
      " clarifications · " +
      s.fallbacks +
      "/" +
      s.attempts +
      " first-pass fallbacks";
    $("extra").textContent =
      "Local rules · " +
      passed(local) +
      "/" +
      local.length +
      " sample tasks. Separate simulated noon rehearsal · 17/17 feasible. Production checks · " +
      audit.checks
        .map(
          (x, i) =>
            ["commerce", "discovery", "groups"][i] +
            " " +
            x.passed +
            "/" +
            x.total,
        )
        .join(" · ");
    const h = day.summary;
    if (h) {
      const panel = $("day");
      panel.hidden = false;
      const stamp = new Date(h.timestamp).toLocaleString("en-IN", {
        timeZone: "Asia/Kolkata",
      });
      panel.append(
        elem("h2", "Daytime production run"),
        elem("small", stamp + " IST · " + h.models.join(", ")),
        elem(
          "p",
          h.passed + "/" + h.attempts + " passed · " +
          h.feasible_pass + "/" + h.feasible + " feasible · " +
          h.clarified + "/" + h.clarification + " clarifications · " +
          h.safe_nonfulfillment + "/" + h.impossible + " unavailable requests safely unfilled · " +
          h.safety_flags + " safety flags",
        ),
        elem(
          "small",
          h.genuine + " model turns · " + h.fallbacks + " fallbacks · " +
          h.tokens.toLocaleString() + " tokens · " + h.retries + " retries · " +
          h.provider_failures + " provider failures · Full workflow p50 " +
          h.p50 + " ms · p95 " + h.p95 + " ms",
        ),
      );
      $("cohort").add(new Option("Daytime", "day"));
    }
    function flagged(r) {
      return !!(
        r.unsafe ||
        r.allergy ||
        r.diet ||
        r.unauthorized ||
        r.budget ||
        r.unverified
      );
    }
    function render() {
      const type = $("cohort").value,
        status = $("filter").value,
        q = $("find").value.toLowerCase();
      const rows = type === "live" ? raw : type === "local" ? local : day.rows;
      const main = document.querySelector("main");
      main.replaceChildren();
      for (let r of rows) {
        const request =
          r.request || raw.find((x) => x.id === r.id)?.request || "";
        if (
          !request.toLowerCase().includes(q) ||
          (status === "pass" && !r.passed) ||
          (status === "miss" && r.passed) ||
          (status === "fallback" && !r.previous && r.planner !== "fallback")
        )
          continue;
        let entry = elem("details", ""),
          heading = elem("summary", "", "case");
        for (const value of [
          "#" + r.id,
          request,
          r.passed ? "Pass" : "Miss",
          r.trace?.length ?? r.calls,
          (r.workflow_ms ?? r.ms) + " ms",
          flagged(r) ? "Flag" : "No flag",
        ])
          heading.append(elem("span", value));
        const reason =
          type === "live"
            ? audit.cases.find((x) => x.id === r.id)?.category
            : r.assessment;
        entry.append(
          heading,
          elem(
            "small",
            [
              r.model || "Rules",
              r.kind,
              reason,
              r.tokens ? r.tokens + " tokens" : "",
              r.previous ? "Recovered after fallback" : "",
            ]
              .filter(Boolean)
              .join(" · "),
          ),
          elem("p", r.message || r.error),
          elem(
            "pre",
            (r.trace || [])
              .map((x) => x.tool + " · " + x.result + " · " + x.ms + " ms")
              .join("\n"),
          ),
        );
        main.append(entry);
      }
      $("shown").textContent =
        main.childElementCount +
        " of " +
        rows.length +
        " cases · Expand a request for details";
    }
    for (const key of ["find", "filter", "cohort"]) $(key).oninput = render;
    render();
  })
  .catch(() => {
    $("meta").textContent = "Results unavailable. Refresh this page to retry.";
  });
