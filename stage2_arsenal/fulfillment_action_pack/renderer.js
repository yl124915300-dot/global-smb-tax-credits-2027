/**
 * [DORMANT STAGE-2 ARSENAL MODULE — NOT MOUNTED TO PRODUCTION]
 * fulfillment_action_pack: Renders printable anti-refund box-by-box checklist +
 * official FREE portal direct entry + Family Proxy handoff checklist.
 */
export function renderFulfillmentActionPack(pack) {
  if (!pack) return "";
  const items = (pack.box_by_box_checklist || [])
    .map((x) => `<li><strong>${x.box}</strong>: ${x.instruction}</li>`)
    .join("");
  const proxyDocs = ((pack.family_proxy_handoff && pack.family_proxy_handoff.required_docs) || [])
    .map((d) => `<li>☐ ${d}</li>`)
    .join("");
  return `
<section class="cpd-action-pack" style="border:1px solid #10b981;border-radius:14px;padding:18px;background:#0f172a;color:#f8fafc">
  <h2 style="margin:0 0 8px;font-size:18px">${pack.title}</h2>
  <p style="margin:0 0 12px"><a href="${pack.official_portal_url}" target="_blank" rel="noopener noreferrer" style="color:#34d399;font-weight:800">🏛️ ${pack.official_portal_label} ↗</a></p>
  <ol style="padding-left:20px;line-height:1.65">${items}</ol>
  <div style="margin-top:14px;padding:12px;border-radius:10px;background:#0c192c;border:1px solid #38bdf8">
    <strong style="color:#38bdf8">👨‍👩‍👧 Family Proxy Handoff (${pack.family_proxy_handoff?.role || "Family Check"})</strong>
    <ul style="margin:6px 0 0;padding-left:18px;list-style:none">${proxyDocs}</ul>
  </div>
</section>`.trim();
}
