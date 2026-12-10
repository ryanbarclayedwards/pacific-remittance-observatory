// Shared loaders for every page (replaces an included OJS block, which made Quarto warn
// "OJS block count mismatch"). Everything here reads, filters, sorts or joins -- no arithmetic
// on prices. d3 is passed in from the page's own OJS standard library.
export const AUTOMATED_START = "2026-09"; // first month of automated collection

export async function load(d3) {
  const [manifest, outages, costRows] = await Promise.all([
    d3.json("_data/manifest.json"),
    d3.csv("_data/collection-outages.csv"),
    d3.csv("_data/cost.csv"),
  ]);
  return {
    manifest,
    outages,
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
