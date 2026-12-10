// Shared loaders for every page (replaces an included OJS block, which made Quarto warn
// "OJS block count mismatch"). Everything here reads, filters, sorts or joins -- no arithmetic
// on prices. d3 is passed in from the page's own OJS standard library.
export const AUTOMATED_START = "2026-09"; // first month of automated collection

export async function load(d3) {
  const [manifest, outages, costRows, scenarios] = await Promise.all([
    d3.json("_data/manifest.json"),
    d3.csv("_data/collection-outages.csv"),
    d3.csv("_data/cost.csv"),
    d3.csv("_data/scenarios.csv"),
  ]);
  return {
    manifest,
    outages,
    scenarios,
    costById: new Map(costRows.map(r => [r.observation_id, r])),
    openOutage: outages.find(o => !o.last_missed_slot_utc),
    loadStore: pred => Promise.all(
      manifest.store_files.filter(pred).map(f => d3.csv(`_data/store/${f}`))
    ).then(parts => parts.flat()),
  };
}

export const num = v => (v === "" || v == null) ? null : +v;
export const fmtTs = s => s ? s.replace("T", " ").slice(0, 16) + " UTC" : "—";
export const fmtNum = (v, dp = 2) => v == null ? "—"
  : v.toLocaleString("en-AU", {minimumFractionDigits: dp, maximumFractionDigits: dp});

// ---- Round 8: corridors and providers come from the data, never from page text ----------

export const isBenchmark = d => (d.connector_id || "").startsWith("benchmarks.")
export const isProviderRow = d => !isBenchmark(d) && d.collection_method !== "manual_audit"

// Names for display only. A currency missing here is shown by its code, never dropped.
export const PLACE = ({TOP: "Tonga", FJD: "Fiji", WST: "Samoa", VUV: "Vanuatu", SBD: "Solomon Islands",
                      PGK: "Papua New Guinea", AUD: "Australia", NZD: "New Zealand"})
export const CURRENCY_NAME = ({TOP: "Tongan pa'anga", FJD: "Fijian dollars", WST: "Samoan tala"})
export const place = c => PLACE[c] ?? c
export const corridorLabel = d => `${place(d.origin_currency)} → ${place(d.destination_currency)}`

// What is being collected now: provider x corridor with an observed row in the newest month of data.
export function collectingNow(rows) {
  const obs = rows.filter(d => d.availability_status === "observed")
  const last = obs.reduce((m, d) => d.collected_at > m ? d.collected_at : m, "")
  const cutoff = new Date(new Date(last) - 31 * 864e5).toISOString()
  const recent = obs.filter(d => d.collected_at >= cutoff)
  const key = d => `${d.provider_name_raw}|${d.origin_currency}|${d.destination_currency}`
  const uniq = (arr) => Array.from(new Map(arr.map(d => [key(d), d])).values())
  return {
    providers: uniq(recent.filter(isProviderRow)),
    benchmarks: Array.from(new Map(recent.filter(isBenchmark).map(d => [d.provider_id, d])).values()),
  }
}

// Notes that must travel with any chart or table showing a given benchmark series.
// html is Observable's html tagged template, passed in by the page.
export function benchmarkNotes(html, benchRows, destination) {
  const notes = []
  if (destination === "TOP" && benchRows.some(d => d.provider_id === "nrbt" && d.origin_currency === "NZD")) {
    notes.push({title: "NZD benchmark: unexplained movements under review", body: html`The National Reserve Bank of
      Tonga's NZD series shows movements of 5–10% (up to 15%) on a few dates that are not explained: 26 Jan 2017,
      27 Nov 2023, 2 Feb 2024, 14 Mar 2025, <strong>19 May – 4 June 2025</strong> (about +10% for 13 published
      days, above the AUD rate), and 7 Sep 2026. They are drawn exactly as stored, neither smoothed nor removed,
      while the cause is checked (possibly the bank's own figures, possibly how they were read). See
      <code>CLAIMS.md</code> H3.`})
  }
  const rbf = benchRows.filter(d => d.provider_id === "rbf")
  if (destination === "FJD" && rbf.length) {
    const first = rbf.map(d => (d.provider_quote_timestamp || d.collected_at).slice(0, 10)).sort()[0]
    notes.push({title: "Fiji benchmark: no history before collection began", body: html`The Reserve Bank of Fiji
      publishes only its current rates, with no public history, so this benchmark series starts on
      <strong>${first}</strong>, the day collection began. Nothing before that date is shown, and nothing is
      filled in. See <code>CLAIMS.md</code> I2.`})
  }
  return notes
}

// The same markup Quarto renders for a ::: {.callout-warning} block, so notes look identical.
export const callout = (html, n) => html`<div class="callout callout-style-default callout-warning callout-titled">
<div class="callout-header d-flex align-content-center"><div class="callout-icon-container"><i class="callout-icon"></i></div>
<div class="callout-title-container flex-fill"><span class="screen-reader-only">Warning</span>${n.title}</div></div>
<div class="callout-body-container callout-body"><p>${n.body}</p></div></div>`
