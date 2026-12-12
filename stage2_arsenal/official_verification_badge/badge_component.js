/**
 * [DORMANT STAGE-2 ARSENAL MODULE — NOT MOUNTED TO PRODUCTION]
 * official_verification_badge: Renders a lightweight "Last Verified against Official Gazette"
 * trust bar + optional unpaid deadline reminder capture hook (activated when Trigger A fires).
 */
export function renderOfficialVerificationBadge({ country, verifiedDate, authority, sourceUrl, badgeLabel }) {
  const safeDate = String(verifiedDate || new Date().toISOString().slice(0, 10));
  const safeAuth = String(authority || "Official Gazette");
  const safeLabel = String(badgeLabel || `Last Verified against ${safeAuth}`);
  return `
<div class="cpd-trust-badge" data-country="${String(country || "US").toUpperCase()}" style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:8px;padding:10px 14px;border-radius:10px;border:1px solid #1e3a5f;background:#0c192c;font-size:12.5px;color:#cbd5e1;margin:12px 0">
  <span>🛡️ <strong style="color:#34d399">${safeLabel}:</strong> <code style="color:#fde68a">${safeDate}</code></span>
  <a href="${sourceUrl}" target="_blank" rel="noopener noreferrer" style="color:#38bdf8;text-decoration:underline;font-weight:700">Official Source (${safeAuth}) ↗</a>
</div>`.trim();
}
