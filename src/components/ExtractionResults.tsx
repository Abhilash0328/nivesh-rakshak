import {
  AlertTriangle,
  Building2,
  CreditCard,
  Download,
  Globe,
  MessageSquareText,
  QrCode,
  ShieldAlert,
  TrendingUp,
  UserCheck,
} from 'lucide-react';
import type { ExtractionResult } from '../utils/extractor';

interface ExtractionResultsProps {
  result: ExtractionResult;
}

function getMessageFlags(result: ExtractionResult, msgIndex: number): string[] {
  const tags: string[] = [];
  if (result.admin_country_codes.some((c) => c.message_index === msgIndex && c.is_foreign)) {
    tags.push('Foreign dialing code');
  }
  if (result.claimed_advisers.some((a) => a.message_index === msgIndex)) {
    tags.push('Adviser / Reg No claim');
  }
  if (result.stock_symbols.some((s) => s.message_index === msgIndex)) {
    tags.push('Stock ticker');
  }
  if (result.upi_ids.some((u) => u.message_index === msgIndex)) {
    tags.push('UPI VPA');
  }
  if (result.links_and_domains.some((l) => l.message_index === msgIndex)) {
    tags.push('External link');
  }
  if (result.profit_claims.some((p) => p.message_index === msgIndex)) {
    tags.push('Profit claim');
  }
  if (result.guaranteed_return_phrases.some((g) => g.message_index === msgIndex)) {
    tags.push('Guaranteed return phrase');
  }
  if (result.urgency_phrases.some((u) => u.message_index === msgIndex)) {
    tags.push('Urgency pressure');
  }
  if (result.app_download_requests.some((a) => a.message_index === msgIndex)) {
    tags.push('App / APK request');
  }
  if (result.group_migration_invites.some((g) => g.message_index === msgIndex)) {
    tags.push('Group migration');
  }
  if (result.impersonation_signals.some((i) => i.message_index === msgIndex)) {
    tags.push('Impersonation signal');
  }
  return tags;
}

export function ExtractionResults({ result }: ExtractionResultsProps) {
  const foreignCodes = result.admin_country_codes.filter((c) => c.is_foreign);

  return (
    <div className="space-y-8" data-testid="extraction-results">
      {/* Summary Header Strip */}
      <div className="bg-white border border-slate-200 rounded-2xl p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="space-y-1">
          <div className="flex flex-wrap items-center gap-2 text-xs font-medium text-slate-500">
            <span>Extraction Mode: {result.extraction_source}</span>
            <span aria-hidden="true">·</span>
            <span className="tabular-nums">{result.masked_count} phone numbers masked</span>
            {result.group_name && (
              <>
                <span aria-hidden="true">·</span>
                <span>Group: {result.group_name}</span>
              </>
            )}
          </div>
          <h3 className="font-display text-lg font-semibold text-slate-900">
            Structured Entities &amp; Message Timeline
          </h3>
        </div>

        {result.prompt_injection_detected && (
          <div className="flex items-center gap-2 text-xs font-medium text-amber-800 bg-amber-50 border border-amber-200 rounded-lg px-3 py-2">
            <ShieldAlert className="w-4 h-4 shrink-0 text-amber-700" aria-hidden="true" />
            <span>Untrusted instruction pattern isolated inside delimiters</span>
          </div>
        )}
      </div>

      {result.warning && (
        <div className="bg-amber-50 border border-amber-200 rounded-xl px-4 py-3 text-sm text-amber-900">
          {result.warning}
        </div>
      )}

      {/* Structured Entity Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
        {/* Card 1: Dialing Codes & Group */}
        <article className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h4 className="font-display text-sm font-semibold text-slate-900 flex items-center gap-2">
              <Globe className="w-4 h-4 text-teal-700" aria-hidden="true" />
              <span>Admin Dialing Codes</span>
            </h4>
            <span className="text-xs font-mono tabular-nums text-slate-500">
              {result.admin_country_codes.length} found
            </span>
          </div>
          {result.admin_country_codes.length === 0 ? (
            <p className="text-sm text-slate-500">No dialing codes detected.</p>
          ) : (
            <ul className="space-y-2 text-sm">
              {result.admin_country_codes.map((c, idx) => (
                <li
                  key={`${c.value}-${c.message_index}-${idx}`}
                  className="flex items-center justify-between gap-2 text-slate-700"
                >
                  <span className="font-mono font-medium">
                    {c.value}{' '}
                    <span className={c.is_foreign ? 'text-rose-700' : 'text-slate-500'}>
                      {c.is_foreign ? '(Foreign)' : '(India)'}
                    </span>
                  </span>
                  <span className="text-xs font-mono tabular-nums text-slate-500">
                    Msg #{c.message_index}
                  </span>
                </li>
              ))}
            </ul>
          )}
          {foreignCodes.length > 0 && (
            <p className="text-xs text-rose-700 font-medium pt-1">
              Foreign admin dialing code detected ({foreignCodes.map((c) => c.value).join(', ')}).
            </p>
          )}
        </article>

        {/* Card 2: Claimed Advisers & Impersonation */}
        <article className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h4 className="font-display text-sm font-semibold text-slate-900 flex items-center gap-2">
              <UserCheck className="w-4 h-4 text-teal-700" aria-hidden="true" />
              <span>Advisers &amp; Impersonation</span>
            </h4>
            <span className="text-xs font-mono tabular-nums text-slate-500">
              {result.claimed_advisers.length + result.impersonation_signals.length} found
            </span>
          </div>
          {result.claimed_advisers.length === 0 && result.impersonation_signals.length === 0 ? (
            <p className="text-sm text-slate-500">No adviser reg numbers or brand impersonation.</p>
          ) : (
            <ul className="space-y-2 text-sm">
              {result.claimed_advisers.map((adv, idx) => (
                <li
                  key={`${adv.name}-${idx}`}
                  className="flex items-center justify-between gap-2 text-slate-700"
                >
                  <span className="truncate">
                    {adv.name}
                    {adv.reg_no ? ` · ${adv.reg_no}` : ''}
                  </span>
                  <span className="text-xs font-mono tabular-nums text-slate-500 shrink-0">
                    Msg #{adv.message_index}
                  </span>
                </li>
              ))}
              {result.impersonation_signals.map((imp, idx) => (
                <li
                  key={`${imp.entity}-${idx}`}
                  className="flex items-center justify-between gap-2 text-rose-700"
                >
                  <span className="flex items-center gap-1.5 truncate">
                    <Building2 className="w-3.5 h-3.5 shrink-0" aria-hidden="true" />
                    <span>Impersonation: {imp.entity}</span>
                  </span>
                  <span className="text-xs font-mono tabular-nums text-slate-500 shrink-0">
                    Msg #{imp.message_index}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </article>

        {/* Card 3: Stock Tickers */}
        <article className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h4 className="font-display text-sm font-semibold text-slate-900 flex items-center gap-2">
              <TrendingUp className="w-4 h-4 text-teal-700" aria-hidden="true" />
              <span>Stock Symbols</span>
            </h4>
            <span className="text-xs font-mono tabular-nums text-slate-500">
              {result.stock_symbols.length} found
            </span>
          </div>
          {result.stock_symbols.length === 0 ? (
            <p className="text-sm text-slate-500">No NSE/BSE stock symbols detected.</p>
          ) : (
            <ul className="space-y-2 text-sm">
              {result.stock_symbols.map((st, idx) => (
                <li
                  key={`${st.symbol}-${st.message_index}-${idx}`}
                  className="flex items-center justify-between gap-2 text-slate-700"
                >
                  <span className="font-mono font-semibold text-slate-900">{st.symbol}</span>
                  <span className="text-xs font-mono tabular-nums text-slate-500">
                    Msg #{st.message_index}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </article>

        {/* Card 4: UPI VPAs & QR Parsed */}
        <article className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h4 className="font-display text-sm font-semibold text-slate-900 flex items-center gap-2">
              <CreditCard className="w-4 h-4 text-teal-700" aria-hidden="true" />
              <span>UPI VPAs &amp; QR URI</span>
            </h4>
            <span className="text-xs font-mono tabular-nums text-slate-500">
              {result.upi_ids.length} found
            </span>
          </div>
          {result.upi_ids.length === 0 && !result.qr_upi_parsed ? (
            <p className="text-sm text-slate-500">No UPI VPAs or QR payment URIs found.</p>
          ) : (
            <div className="space-y-2 text-sm">
              {result.upi_ids.map((u, idx) => (
                <div
                  key={`${u.vpa}-${u.message_index}-${idx}`}
                  className="flex items-center justify-between gap-2 text-slate-700"
                >
                  <span className="font-mono break-all">{u.vpa}</span>
                  <span className="text-xs font-mono tabular-nums text-slate-500 shrink-0">
                    Msg #{u.message_index}
                  </span>
                </div>
              ))}
              {result.qr_upi_parsed && (
                <div className="pt-2 border-t border-slate-100 text-xs text-slate-600 space-y-1">
                  <div className="flex items-center gap-1.5 font-medium text-slate-800">
                    <QrCode className="w-3.5 h-3.5 text-teal-700" aria-hidden="true" />
                    <span>Decoded QR Payload</span>
                  </div>
                  <p>Payee: {result.qr_upi_parsed.payee_name || 'Not specified'}</p>
                  {result.qr_upi_parsed.amount && (
                    <p className="tabular-nums">Amount: INR {result.qr_upi_parsed.amount}</p>
                  )}
                  {result.qr_upi_parsed.note && <p>Note: {result.qr_upi_parsed.note}</p>}
                </div>
              )}
            </div>
          )}
        </article>

        {/* Card 5: Links, Domains & APK/Migration */}
        <article className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h4 className="font-display text-sm font-semibold text-slate-900 flex items-center gap-2">
              <Download className="w-4 h-4 text-teal-700" aria-hidden="true" />
              <span>Links, APKs &amp; Migration</span>
            </h4>
            <span className="text-xs font-mono tabular-nums text-slate-500">
              {result.links_and_domains.length +
                result.app_download_requests.length +
                result.group_migration_invites.length}{' '}
              found
            </span>
          </div>
          {result.links_and_domains.length === 0 &&
          result.app_download_requests.length === 0 &&
          result.group_migration_invites.length === 0 ? (
            <p className="text-sm text-slate-500">No suspicious URLs, APKs, or group moves.</p>
          ) : (
            <ul className="space-y-2 text-sm">
              {result.links_and_domains.map((l, idx) => (
                <li key={`${l.domain}-${idx}`} className="flex items-center justify-between gap-2">
                  <span className="font-mono text-slate-800 truncate">{l.domain}</span>
                  <span className="text-xs font-mono tabular-nums text-slate-500 shrink-0">
                    Msg #{l.message_index}
                  </span>
                </li>
              ))}
              {result.app_download_requests.map((a, idx) => (
                <li
                  key={`apk-${idx}`}
                  className="flex items-center justify-between gap-2 text-rose-700"
                >
                  <span className="truncate">
                    {a.is_apk ? 'APK sideload: ' : 'App install: '}
                    {a.app_name || a.text}
                  </span>
                  <span className="text-xs font-mono tabular-nums text-slate-500 shrink-0">
                    Msg #{a.message_index}
                  </span>
                </li>
              ))}
              {result.group_migration_invites.map((g, idx) => (
                <li
                  key={`mig-${idx}`}
                  className="flex items-center justify-between gap-2 text-amber-800"
                >
                  <span className="truncate">Group migration: {g.text}</span>
                  <span className="text-xs font-mono tabular-nums text-slate-500 shrink-0">
                    Msg #{g.message_index}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </article>

        {/* Card 6: Guaranteed Returns, Profit Claims & Urgency */}
        <article className="bg-white border border-slate-200 rounded-xl p-5 space-y-3">
          <div className="flex items-center justify-between gap-2">
            <h4 className="font-display text-sm font-semibold text-slate-900 flex items-center gap-2">
              <AlertTriangle className="w-4 h-4 text-teal-700" aria-hidden="true" />
              <span>Promises &amp; Urgency</span>
            </h4>
            <span className="text-xs font-mono tabular-nums text-slate-500">
              {result.guaranteed_return_phrases.length +
                result.profit_claims.length +
                result.urgency_phrases.length}{' '}
              found
            </span>
          </div>
          {result.guaranteed_return_phrases.length === 0 &&
          result.profit_claims.length === 0 &&
          result.urgency_phrases.length === 0 ? (
            <p className="text-sm text-slate-500">No guaranteed-return or urgency phrases.</p>
          ) : (
            <ul className="space-y-2 text-sm">
              {result.guaranteed_return_phrases.map((g, idx) => (
                <li
                  key={`guar-${idx}`}
                  className="flex items-center justify-between gap-2 text-rose-700"
                >
                  <span className="truncate">Guarantee: &ldquo;{g.text}&rdquo;</span>
                  <span className="text-xs font-mono tabular-nums text-slate-500 shrink-0">
                    Msg #{g.message_index}
                  </span>
                </li>
              ))}
              {result.profit_claims.map((p, idx) => (
                <li
                  key={`prof-${idx}`}
                  className="flex items-center justify-between gap-2 text-amber-800"
                >
                  <span className="truncate">Profit claim: &ldquo;{p.text}&rdquo;</span>
                  <span className="text-xs font-mono tabular-nums text-slate-500 shrink-0">
                    Msg #{p.message_index}
                  </span>
                </li>
              ))}
              {result.urgency_phrases.map((u, idx) => (
                <li
                  key={`urg-${idx}`}
                  className="flex items-center justify-between gap-2 text-slate-700"
                >
                  <span className="truncate">Urgency: &ldquo;{u.text}&rdquo;</span>
                  <span className="text-xs font-mono tabular-nums text-slate-500 shrink-0">
                    Msg #{u.message_index}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </article>
      </div>

      {/* Masked Chat Timeline with Index Highlighting */}
      <div className="bg-white border border-slate-200 rounded-2xl overflow-hidden">
        <div className="px-5 py-4 border-b border-slate-200 flex items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <MessageSquareText className="w-4 h-4 text-teal-700" aria-hidden="true" />
            <h4 className="font-display text-base font-semibold text-slate-900">
              Masked Message Timeline
            </h4>
          </div>
          <span className="text-xs font-mono tabular-nums text-slate-500">
            {result.messages.length} lines analyzed
          </span>
        </div>

        <div className="divide-y divide-slate-100">
          {result.messages.map((msg) => {
            const flags = getMessageFlags(result, msg.index);
            const hasFlags = flags.length > 0;
            return (
              <div
                key={msg.index}
                className={`px-5 py-4 space-y-1.5 ${hasFlags ? 'bg-amber-50/40' : 'bg-white'}`}
              >
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-slate-500">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-mono font-semibold text-slate-700 tabular-nums">
                      #{msg.index}
                    </span>
                    {msg.timestamp && <span>{msg.timestamp}</span>}
                    {msg.sender && (
                      <>
                        <span aria-hidden="true">·</span>
                        <span className="font-mono text-slate-700">{msg.sender}</span>
                      </>
                    )}
                  </div>
                  {hasFlags && (
                    <span className="font-medium text-amber-800">{flags.join(' · ')}</span>
                  )}
                </div>
                <p className="text-sm text-slate-800 leading-relaxed break-words">{msg.text}</p>
              </div>
            );
          })}
        </div>
      </div>
    </div>
  );
}
