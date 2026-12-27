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
// Reader-facing times: Sydney and Auckland local time, never UTC (Round 13). The NZ date is
// shown only when it differs from the Sydney date. Stored values stay UTC ISO 8601.
const SYD = new Intl.DateTimeFormat("en-AU", {timeZone: "Australia/Sydney", day: "numeric", month: "short",
  year: "numeric", hour: "numeric", minute: "2-digit", timeZoneName: "short"})
const AKL_TIME = new Intl.DateTimeFormat("en-NZ", {timeZone: "Pacific/Auckland", hour: "numeric", minute: "2-digit", timeZoneName: "short"})
const DAY = (tz) => new Intl.DateTimeFormat("en-AU", {timeZone: tz, day: "numeric", month: "short", year: "numeric"})
export const fmtTs = s => {
  if (!s) return "—"
  const d = new Date(/[zZ]|[+-]\d\d:\d\d$/.test(s) ? s : s + "Z")
  if (isNaN(d)) return s
  const sydDay = DAY("Australia/Sydney").format(d), aklDay = DAY("Pacific/Auckland").format(d)
  return `${SYD.format(d)} / ${aklDay !== sydDay ? aklDay + ", " : ""}${AKL_TIME.format(d)}`
}
// A date the source states without a time ("16 December 2026"); never shifted by a time zone.
export const fmtDate = s => s ? new Date(s.slice(0, 10) + "T00:00:00Z").toLocaleDateString("en-AU",
  {timeZone: "UTC", day: "numeric", month: "long", year: "numeric"}) : "—"
export const fmtNum = (v, dp = 2) => v == null ? "—"
  : v.toLocaleString("en-AU", {minimumFractionDigits: dp, maximumFractionDigits: dp});

// ---- Round 13: plain words for reader-facing text (codes stay in the downloads) ----------
export const METHOD_PLAIN = ({
  public_quote: "Quote from the provider's website",
  rendered_quote: "Quote read from the provider's website calculator",
  client_api: "Calculated from the provider's published rate and fees (not a live quote)",
  published_tariff: "Calculated from the provider's published rate and fees (not a live quote)",
  manual_audit: "Recorded by hand in the 2023 audit",
})
export const BANK_NAME = ({nrbt: "National Reserve Bank of Tonga", rbf: "Reserve Bank of Fiji", cbs: "Central Bank of Samoa"})
export const BANK_SHORT = ({nrbt: "Tonga's central bank", rbf: "Fiji's central bank", cbs: "Samoa's central bank"})
export const DESTINATION_ORDER = ["TOP", "FJD", "WST"]   // fixed, never by any data value
export const ORIGIN_ORDER = ["AUD", "NZD"]
export const MONEY = ({AUD: "A$", NZD: "NZ$"})
// A collapsible "more detail" block, the same everywhere.
export const moreDetail = (html, title, body) => html`<details class="more-detail"><summary>${title}</summary><div>${body}</div></details>`
// Source notes for researchers, only ever inside "more detail".
export const sourceNote = (html, ids) => html`<p class="status-note">Source notes: <a href="https://github.com/ryanbarclayedwards/pacific-remittance-observatory/blob/main/CLAIMS.md">CLAIMS.md</a> ${ids}.</p>`

// ---- Round 8: corridors and providers come from the data, never from page text ----------

export const isBenchmark = d => (d.connector_id || "").startsWith("benchmarks.")
export const isProviderRow = d => !isBenchmark(d) && d.collection_method !== "manual_audit"

// Names for display only. A currency missing here is shown by its code, never dropped.
export const PLACE = ({TOP: "Tonga", FJD: "Fiji", WST: "Samoa", VUV: "Vanuatu", SBD: "Solomon Islands",
                      PGK: "Papua New Guinea", AUD: "Australia", NZD: "New Zealand"})
export const CURRENCY_NAME = ({TOP: "Tongan pa'anga", FJD: "Fijian dollars", WST: "Samoan tala"})
export const place = c => PLACE[c] ?? c
export const corridorLabel = d => `${place(d.origin_currency)} → ${place(d.destination_currency)}`

// Connectors in the collector's registry at build time (site/prep.sh reads collect/run.py).
// A connector with stored rows but not in the registry is no longer collected automatically:
// its rows stay in the data and on Over time, but are never shown as a current price.
export const isActiveIn = manifest => d =>
  !manifest.active_connectors || manifest.active_connectors.includes(d.connector_id)

// Why a connector left the registry: one line each, shown on Latest prices. A retired connector
// missing here still moves out of the live tables; it is shown with the fallback line.
// paused: true means we stopped it ourselves (a decision, not a failure or an outage).
const WISE_PAUSED = {paused: true, since: "27 December 2026", why: "Paused by us: Wise's customer agreements (Australia and New Zealand, clause 8.2(c)) prohibit using \"any robot, spider, other automatic device, or manual process to monitor or copy our websites without our prior written permission\". This was not a collection failure or an outage."}
export const RETIRED = ({
  "wise.aud_fjd": WISE_PAUSED, "wise.aud_wst": WISE_PAUSED, "wise.nzd_top": WISE_PAUSED, "wise.nzd_wst": WISE_PAUSED,
  bnz: {since: "13 December 2026", why: "Reclassified as not observable: its page timed out on every attempt from the collector's cloud host (GitHub Actions), though it loaded from a residential connection on 10 December 2026. It is not collected from anywhere else, because that could be a way round a block."},
})
export const RETIRED_FALLBACK = {since: null, why: "No longer in the collector's registry."}

// One line per provider we paused ourselves, for any page showing its rows: when, why, and the
// date of its last price, so a paused provider is never read as an outage or a current price.
export function pausedNotes(html, rows, fmtTs) {
  const by = new Map()
  for (const d of rows) {
    const r = RETIRED[d.connector_id]
    if (!r || !r.paused || d.availability_status !== "observed") continue
    const k = d.provider_name_raw, cur = by.get(k)
    if (!cur || d.collected_at > cur.last) by.set(k, {name: k, r, last: d.collected_at})
  }
  return Array.from(by.values()).map(p => html`<p class="status-note"><strong>${p.name}: collection paused by us on ${p.r.since}.</strong>
    Its last price was read ${fmtTs(p.last)}; nothing after that date is an outage or a missing price. ${p.r.why}</p>`)
}

// What is being collected now: provider x corridor with an observed row in the newest month of
// data, from a connector still in the registry (pass isActiveIn(manifest) as `active`).
export function collectingNow(rows, active = () => true) {
  const obs = rows.filter(d => d.availability_status === "observed")
  const last = obs.reduce((m, d) => d.collected_at > m ? d.collected_at : m, "")
  const cutoff = new Date(new Date(last) - 31 * 864e5).toISOString()
  const recent = obs.filter(d => d.collected_at >= cutoff)
  const key = d => `${d.provider_name_raw}|${d.origin_currency}|${d.destination_currency}`
  const uniq = (arr) => Array.from(new Map(arr.map(d => [key(d), d])).values())
  return {
    providers: uniq(recent.filter(d => isProviderRow(d) && active(d))),
    benchmarks: Array.from(new Map(recent.filter(isBenchmark).map(d => [d.provider_id, d])).values()),
  }
}

// Costs are comparable within a destination, not across destinations (CLAIMS I14).
export const ACROSS_DESTINATIONS = "Each destination is measured against a different central bank's published rate (Tonga: the National Reserve Bank of Tonga; Fiji: the Reserve Bank of Fiji; Samoa: the Central Bank of Samoa), and those rates are not the same kind of figure. Costs are comparable within one destination, not across destinations."

// NRBT's NZD rate sits about 1.2-1.35% above the NZD/USD that RBF, CBS and ANZ imply (CLAIMS I14).
export const NZD_TOP_OFFSET = "The National Reserve Bank of Tonga's New Zealand dollar rate sits about 1.2–1.35% above what other banks' rates imply, so New Zealand → Tonga costs may be overstated by about 1.2–1.3 percentage points."
export const nzdTopFlag = (html, d) => d.origin_currency === "NZD" && d.destination_currency === "TOP"
  ? html`<br><span class="status-note">May be overstated by about 1.2–1.3 points: see <a href="latest.html#reference-rates-from-the-central-banks">the central bank rates</a></span>` : ""

// Benchmark quality flag (METHODOLOGY v0.14 section 2.3): the matched benchmark rate moved 3%+
// alone that day, a possible error in the bank's published figure. Shown, never hidden or fixed.
export const isFlagged = v => /^true$/i.test(String(v ?? ""))
export const FLAG_NOTE = "Benchmark flagged: the bank's rate for this currency moved 3% or more while its other currencies moved under 1%, which may be an error in its published figure. The cost is shown as computed; the rate is not corrected (Methodology §2.3)."
export const flagNote = (html, v) => isFlagged(v)
  ? html`<br><span class="status-note"><strong>Benchmark flagged</strong> (possible error in the bank's published rate; see Methodology §2.3)</span>` : ""

// Notes that must travel with any chart or table showing a given benchmark series.
// html is Observable's html tagged template, passed in by the page.
export function benchmarkNotes(html, benchRows, destination) {
  const notes = []
  if (destination === "TOP" && benchRows.some(d => d.provider_id === "nrbt" && d.origin_currency === "NZD")) {
    notes.push({title: "Tonga, New Zealand dollar rate: unexplained movements under review", body: html`The National Reserve Bank of
      Tonga's New Zealand dollar series shows movements of 5–10% (up to 15%) on a few dates that are not explained: 26 Jan 2017,
      27 Nov 2023, 2 Feb 2024, 14 Mar 2025, <strong>19 May – 4 June 2025</strong> (about +10% for 13 published
      days, above the AUD rate), and 7 Sep 2026. They are drawn exactly as stored, neither smoothed nor removed,
      while the cause is checked (possibly the bank's own figures, possibly how they were read).`})
    notes.push({title: "Tonga, New Zealand dollar rate: offset against other banks", body: html`<span id="nzd-tonga-benchmark"></span>${NZD_TOP_OFFSET}
      Checked on 10–16 December 2026, the days on which other banks' rates are also archived. The cause is not known. Costs are
      shown exactly as computed and are not adjusted.`})
  }
  const rbf = benchRows.filter(d => d.provider_id === "rbf")
  if (destination === "FJD" && rbf.length) {
    const first = rbf.map(d => (d.provider_quote_timestamp || d.collected_at).slice(0, 10)).sort()[0]
    notes.push({title: "Fiji benchmark: no history before collection began", body: html`The Reserve Bank of Fiji
      publishes only its current rates, with no public history, so this benchmark series starts on
      <strong>${first}</strong>, the day collection began. Nothing before that date is shown, and nothing is
      filled in.`})
  }
  const cbs = benchRows.filter(d => d.provider_id === "cbs")
  if (destination === "WST" && cbs.length) {
    const first = cbs.map(d => (d.provider_quote_timestamp || d.collected_at).slice(0, 10)).sort()[0]
    notes.push({title: "Samoa benchmark: history not yet imported", body: html`The Central Bank of Samoa
      publishes a daily history back to 2008, but it has not been imported yet, so this benchmark series
      starts on <strong>${first}</strong>, the day collection began. Nothing before that date is shown, and
      nothing is filled in. The bank calls its rates "indicative"; they are shown as published.`})
  }
  return notes
}

// The same markup Quarto renders for a ::: {.callout-warning} block, so notes look identical.
export const callout = (html, n) => html`<div class="callout callout-style-default callout-warning callout-titled">
<div class="callout-header d-flex align-content-center"><div class="callout-icon-container"><i class="callout-icon"></i></div>
<div class="callout-title-container flex-fill"><span class="screen-reader-only">Warning</span>${n.title}</div></div>
<div class="callout-body-container callout-body"><p>${n.body}</p></div></div>`


// Maintainer decision 2026-12-27, to be reassessed on 11 January 2027: wherever a cost from one of
// these connectors is shown, say that its published rate has not moved. The note is computed
// from the stored rows, so it disappears by itself on the first day the rate for that route
// differs from the first one recorded.
export const UNCHANGED_RATE_NOTES = ({imex: "IMEX's published rate has not changed since we began collecting it."})
export function unchangedRateNotes(html, shown, allRows) {
  const notes = []
  for (const [cid, text] of Object.entries(UNCHANGED_RATE_NOTES)) {
    const routes = new Set(shown.filter(d => d.connector_id === cid).map(d => `${d.origin_currency}|${d.destination_currency}`))
    if (!routes.size) continue
    const still = [...routes].every(k => {
      const rates = new Set(allRows.filter(d => d.connector_id === cid && d.availability_status === "observed"
        && `${d.origin_currency}|${d.destination_currency}` === k && d.provider_fx_rate !== "").map(d => Number(d.provider_fx_rate)))
      return rates.size === 1
    })
    if (still) notes.push(html`<p class="status-note table-foot">${text}</p>`)
  }
  return notes
}
