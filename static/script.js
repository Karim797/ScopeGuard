const $ = (id) => document.getElementById(id);
const esc = (v) =>
  String(v ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;");
const card = (s) => '<div class="card">' + s + "</div>";
const text = (s) =>
  '<div class="text">' +
  esc(s).replace(/\*\*([^*]+)\*\*/g, "<strong>$1</strong>") +
  "</div>";
const pages = [
  ["chat", "AI assistant", "M3 4h18v13H9l-6 4Z M7 9h10M7 13h6"],
  [
    "scope",
    "Scope analyzer",
    "M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5M8 12l3 3 5-6",
  ],
  ["conflicts", "Conflict detector", "M12 3 2 21h20Z M12 9v6M12 17v2"],
  ["files", "Knowledge base", "M3 5h7l3 3h8v12H3Z"],
  ["eval", "Evaluation", "M4 3v18h18M9 17v-6M14 17V5M19 17V8"],
];
let historyLog = [],
  report,
  busy = false;
function show(id) {
  pages.forEach(([key, title]) => {
    $(key).hidden = id !== key;
    $("nav" + key).classList.toggle("active", id === key);
    if (id === key) $("crumb").textContent = title;
  });
  $("notice").hidden = true;
  window.scrollTo(0, 0);
}
for (const [id, title, path] of pages) {
  const b = document.createElement("button");
  b.id = "nav" + id;
  b.innerHTML =
    '<svg viewBox="0 0 24 24"><path d="' + path + '"/></svg>' + title;
  b.onclick = () => show(id);
  document.querySelector("nav").append(b);
}
function note(s) {
  $("notice").textContent = s;
  $("notice").hidden = !s;
}
function reset() {
  $("comparison").innerHTML = "";
  historyLog = [];
  $("messages").innerHTML = "";
  $("chat").classList.remove("compact");
}
function refresh(d) {
  $("model").textContent = d.model;
  $("count").textContent =
    Object.keys(d.docs).length + " PDFs  ·  " + d.chunks + " chunks";
  $("documents").innerHTML =
    Object.entries(d.docs)
      .map(([id, f]) =>
        card(
          '<div class="row"><strong>' +
            esc(f.name) +
            '</strong><button data-delete="' +
            id +
            '">Remove</button></div>' +
            f.pages +
            " pages · " +
            f.chunks +
            " passages" +
            (f.skipped ? " · Unreadable pages " + esc(f.skipped) : ""),
        ),
      )
      .join("") ||
    "<p>No PDFs yet. Load the demo or select your own files.</p>";
  document
    .querySelectorAll("[data-delete]")
    .forEach((b) => (b.onclick = () => remove(b.dataset.delete)));
}
async function call(action, data = {}, done = () => {}) {
  if (busy) return;
  busy = true;
  document.querySelectorAll("button").forEach((b) => (b.disabled = true));
  note(
    action === "probe"
      ? "Checking the configured model with a short JSON request…"
      : action === "demo" || action === "upload"
        ? "Indexing PDFs… The first model download can take several minutes."
        : "Working…",
  );
  try {
    const form = data instanceof FormData;
    const r = await fetch("/api/" + action, {
      method: "POST",
      headers: {
        "X-ScopeGuard": "local",
        ...(form ? {} : { "Content-Type": "application/json" }),
      },
      body: form ? data : JSON.stringify(data),
    });
    const d = await r.json();
    if (!r.ok) throw Error(d.error);
    refresh(d);
    note("");
    if (["delete", "demo", "upload"].includes(action)) {
      reset();
      $("reply").hidden = true;
      $("draft").value = "";
      for (const id of ["analysis", "pairs", "results"]) $(id).innerHTML = "";
      $("export").hidden = true;
      note(d.result?.join("\n") || "Index updated.");
    }
    done(d.result, d);
  } catch (e) {
    note(e.message);
  } finally {
    busy = false;
    document.querySelectorAll("button").forEach((b) => (b.disabled = false));
  }
}
function remove(doc) {
  if (confirm("Remove selected content from this index?"))
    call("delete", { doc });
}
$("clear").onclick = () => remove("all");
$("demo").onclick = () => call("demo");
$("upload").onclick = () => {
  const data = new FormData();
  for (const f of $("pdf").files) data.append("files", f);
  call("upload", data);
};
function quote(r) {
  return (
    '<div class="quote"><strong>' +
    esc(r.name) +
    " · p. " +
    r.page +
    "</strong>" +
    text(r.text) +
    "</div>"
  );
}
function evidence(a, d, method) {
  const rows = a.rows.map(
    (r, i) =>
      "<details><summary>S" +
      (i + 1) +
      " · " +
      esc(r.name) +
      " · p. " +
      r.page +
      "</summary>" +
      quote(r) +
      "Semantic rank " +
      (r.semantic || "–") +
      " · BM25 rank " +
      (r.keyword || "–") +
      " · RRF " +
      (r.rrf ?? "–") +
      "</details>",
  );
  return (
    a.sources.map((s) => rows[Number(s.slice(1)) - 1]).join("") +
    "<details><summary>Under the hood · " +
    a.rows.length +
    " passages</summary>" +
    esc(d.embedding) +
    " · " +
    esc(d.model) +
    " · " +
    method +
    "<br>Retrieval " +
    a.retrieval_ms +
    " ms · Generation " +
    a.llm_ms +
    " ms · Full request " +
    d.ms +
    " ms" +
    rows.join("") +
    "</details>"
  );
}
$("ask").onsubmit = (e) => {
  e.preventDefault();
  const q = $("query").value.trim(),
    mode = $("mode").value;
  $("comparison").innerHTML = "";
  call("chat", { q, mode, history: historyLog }, (a, d) => {
    $("chat").classList.add("compact");
    historyLog.push(q, a.answer);
    historyLog = historyLog.slice(-4);
    $("messages").insertAdjacentHTML(
      "beforeend",
      card(
        "<b>You</b>" +
          text(q) +
          "<b>✦ ScopeGuard</b>" +
          text(a.answer) +
          evidence(a, d, mode) +
          "<button>Copy answer</button>",
      ),
    );
    const box = $("messages").lastElementChild;
    box.querySelector("button").onclick = () => copy(a.answer);
    if (!a.sources.length) box.querySelector("details").open = true;
    $("query").value = "";
    box.scrollIntoView({ behavior: "smooth" });
  });
};
async function copy(s) {
  try {
    await navigator.clipboard.writeText(s);
    note("Copied.");
  } catch {
    note("Select the text and copy manually.");
  }
}
$("query").onkeydown = (e) => {
  if (e.key === "Enter" && !e.shiftKey) {
    e.preventDefault();
    $("ask").requestSubmit();
  }
};
$("reset").onclick = reset;
document.querySelectorAll(".examples button").forEach(
  (b) =>
    (b.onclick = () => {
      $("query").value = b.textContent;
      $("query").focus();
    }),
);
$("example").onclick = () =>
  ($("client").value =
    "Can we add a WhatsApp chatbot, a basic admin dashboard, a second payment gateway and loyalty points?");
$("analyze").onclick = () => {
  $("reply").hidden = true;
  $("draft").value = "";
  $("analysis").innerHTML = "";
  call("analyze", { q: $("client").value }, (items, d) => {
    const counts = [
      "IN_SCOPE",
      "OUT_OF_SCOPE",
      "PARTIALLY_COVERED",
      "UNCLEAR",
    ].map(
      (c) =>
        '<small class="' +
        c +
        '">' +
        c.replaceAll("_", " ") +
        " " +
        items.filter((i) => i.classification === c).length +
        "</small>",
    );
    $("analysis").innerHTML =
      "<h3>" +
      items.length +
      ' changes</h3><div class="row">' +
      counts.join("") +
      "</div>" +
      items
        .map((a) =>
          card(
            '<small class="' +
              a.classification +
              '">' +
              a.classification.replaceAll("_", " ") +
              "</small> · " +
              a.risk +
              " risk<h3>" +
              esc(a.feature) +
              "</h3>" +
              text(a.reason) +
              text(a.action) +
              evidence(a, d, "hybrid"),
          ),
        )
        .join("");
    $("reply").hidden = false;
  });
};
$("email").onclick = () =>
  call("email", { tone: $("tone").value }, (s) => ($("draft").value = s));
$("copy").onclick = () => copy($("draft").value);
$("scan").onclick = () =>
  call(
    "scan",
    {},
    (pairs) =>
      ($("pairs").innerHTML =
        pairs
          .map((p) =>
            card(
              "<small>" +
                esc(p.severity) +
                "</small><h3>" +
                esc(p.topic) +
                '</h3><div class="grid">' +
                p.rows.map(quote).join("") +
                "</div>" +
                text(p.explanation) +
                text(p.action),
            ),
          )
          .join("") ||
        "<p>No verified pairs found. Check the originals before relying on this result.</p>"),
  );
const pct = (n) => (100 * n).toFixed(1) + "%";
function evaluate(live) {
  call("evaluate", { live }, (r) => {
    report = r;
    $("export").hidden = false;
    $("results").innerHTML = live
      ? card(
          "Classification accuracy " +
            pct(r.accuracy) +
            " · Citation coverage " +
            pct(r.citation_coverage) +
            r.tests
              .map((t) =>
                text(
                  t.question + " — " + t.actual + " / expected " + t.expected,
                ),
              )
              .join(""),
        )
      : r
          .map((t) =>
            card(
              "<strong>" +
                t.mode.toUpperCase() +
                "</strong> · " +
                t.tests.length +
                ' questions<div class="bar" style="width:' +
                pct(t.mrr) +
                '"></div>MRR@5 ' +
                t.mrr.toFixed(3) +
                " · Hit@5 " +
                pct(t.hit) +
                " · " +
                t.ms.toFixed(2) +
                " ms mean<details><summary>Evidence ranking</summary>" +
                t.tests
                  .map((x) =>
                    text((x.rank ? "#" + x.rank : "Miss") + " — " + x.question),
                  )
                  .join("") +
                "</details>",
            ),
          )
          .join("");
  });
}
$("run").onclick = () => evaluate(false);
$("live").onclick = () => evaluate(true);
$("export").onclick = () => {
  const a = document.createElement("a");
  a.href = URL.createObjectURL(
    new Blob([JSON.stringify(report, null, 2)], { type: "application/json" }),
  );
  a.download = "scopeguard-results.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
show("chat");
call("status");

$("probe").onclick = () =>
  call("probe", {}, (message, d) => note(message + " · " + d.ms + " ms"));
$("compare").onclick = () => {
  const q = $("query").value.trim();
  if (!q) return note("Type a question or select an example first.");
  call("compare", { q }, (data) => {
    const names = { keyword: "BM25", semantic: "Semantic", hybrid: "Hybrid" };
    const best = data.hybrid[0];
    const panels = Object.keys(names).map((key) => {
      const rows = data[key].map((row, i) => {
        const winner = row.id === best?.id;
        return (
          '<details class="match ' +
          (winner ? "winner" : "") +
          '"><summary><span>#' +
          (i + 1) +
          " · Page " +
          row.page +
          "</span><br>" +
          esc(row.name.replace(/_/g, " ")) +
          "</summary>" +
          text(row.text) +
          "</details>"
        );
      });
      return (
        '<div class="card"><label>' +
        names[key] +
        "</label>" +
        (rows.join("") || "<p>No matching terms</p>") +
        "</div>"
      );
    });
    const rank = (n) => (n ? "#" + n : "outside top 10");
    $("comparison").innerHTML =
      "<label>RETRIEVAL COMPARISON</label><h3>" +
      esc(q) +
      '</h3><p>Green marks the same passage across the lists. Expand any result to read the original text.</p><div class="ranks">' +
      panels.join("") +
      "</div>" +
      (best
        ? '<div class="quote">Hybrid #1 · BM25 ' +
          rank(best.keyword) +
          " · Semantic " +
          rank(best.semantic) +
          " · RRF " +
          best.rrf +
          "<br><small>Each available rank contributes 1 / (60 + rank). This score measures ranking, not factual accuracy.</small></div>"
        : "");
    $("comparison").scrollIntoView({ behavior: "smooth", block: "start" });
  });
};
