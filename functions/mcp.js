/**
 * Stateless Streamable-HTTP MCP endpoint for https://regbench.dev/mcp
 * Cloudflare Pages Function — zero dependencies, zero cookies, read-only.
 *
 * Exposes all 5 RegBench tools over JSON-RPC 2.0:
 *   - list_jurisdictions
 *   - check_country
 *   - compare_countries
 *   - rank_providers
 *   - list_mor_ready_markets
 */

const SUPPORTED_VERSIONS = [
  "2026-07-28",
  "2025-11-25",
  "2025-06-18",
  "2025-03-26",
  "2024-11-05",
];

const EU_CODES = new Set([
  "AT","BE","BG","HR","CY","CZ","DK","EE","FI","FR","DE","GR","HU","IE",
  "IT","LV","LT","LU","MT","NL","PL","PT","RO","SK","SI","ES","SE",
]);

const TOOLS = [
  {
    name: "list_jurisdictions",
    description:
      "List or filter the 146 ranked jurisdictions (172 sovereign countries incl. EU-27) in the RegBench 2026 Foreign SaaS Launch Friction Index.",
    inputSchema: {
      type: "object",
      properties: {
        region: { type: "string", description: "Optional filter: MENA, Africa, APAC, Europe, Eurasia, Americas" },
        verdict: { type: "string", description: "Optional filter: green_mor, yellow_caution, red_local_counsel" },
        maturity: { type: "string", description: "Optional filter: enacted_active, partial_or_pending, no_comprehensive_law" },
        tier: { type: "string", description: "Optional filter: Severe, High, Moderate, Low" },
        limit: { type: "integer", description: "Max rows to return (default 25, max 146)" },
      },
    },
  },
  {
    name: "check_country",
    description:
      "Get the complete 4-pillar SaaS compliance dossier (MoR vs. Direct B2C / Stripe Tax scores, mandatory launch gates, digital VAT, local privacy rep, portals, cloud transfers, review dates, primary sources) plus country-specific verified provider pricing for a jurisdiction (ISO-2 code or name).",
    inputSchema: {
      type: "object",
      properties: {
        country: { type: "string", description: "ISO-2 code (e.g. EG, SA, TH, VN, DE, US) or country name" },
      },
      required: ["country"],
    },
  },
  {
    name: "compare_countries",
    description:
      "Compare 2 to 6 jurisdictions side by side across MoR vs. Direct B2C friction scores, mandatory gates, digital VAT/MoR handling, local privacy rep requirements, and cloud transfer rules.",
    inputSchema: {
      type: "object",
      properties: {
        countries: {
          type: "array",
          items: { type: "string" },
          minItems: 2,
          maxItems: 6,
          description: "List of ISO-2 codes or country names (e.g. ['EG', 'SA', 'TH', 'AE'])",
        },
      },
      required: ["countries"],
    },
  },
  {
    name: "rank_providers",
    description:
      "Rank and compare the 20 scored privacy representative providers (0-100 rules-based score) and optionally filter by country coverage or self-serve model. Also includes the 6 Merchant of Record / tax engines.",
    inputSchema: {
      type: "object",
      properties: {
        country: { type: "string", description: "Optional ISO-2 code (e.g. EU, GB, TR, TH, KR, EG) to filter coverage & show country-specific pricing" },
        model: { type: "string", description: "Optional filter: self_serve, sales_quote, prelaunch_waitlist" },
        include_mors: { type: "boolean", description: "Include the 6 Merchant of Record / tax engines (default false)" },
      },
    },
  },
  {
    name: "list_mor_ready_markets",
    description:
      "Return all green-light MoR-ready jurisdictions where a foreign SaaS company can launch via a Merchant of Record (Paddle, FastSpring, Dodo Payments, Stripe Managed Payments) without local privacy counsel bottlenecks, plus live regulator portal reachability stats.",
    inputSchema: {
      type: "object",
      properties: {
        region: { type: "string", description: "Optional region filter" },
      },
    },
  },
];

let cachedData = null;

async function loadData(env, requestUrl) {
  if (cachedData) return cachedData;
  const origin = new URL(requestUrl).origin;
  const [jRes, pRes, mRes] = await Promise.all([
    env.ASSETS.fetch(new Request(`${origin}/api/v1/jurisdictions.json`)),
    env.ASSETS.fetch(new Request(`${origin}/api/v1/providers.json`)),
    env.ASSETS.fetch(new Request(`${origin}/api/v1/portal-status.json`)),
  ]);
  const [jdoc, pdoc, portalDoc] = await Promise.all([
    jRes.json(),
    pRes.json(),
    mRes.ok ? mRes.json() : Promise.resolve({ checked_at: null, probes: [] }),
  ]);
  cachedData = { jdoc, pdoc, portalDoc };
  return cachedData;
}

function providerStatus(p, code) {
  const live = new Set(p.countries_live || []);
  const planned = new Set(p.countries_planned || []);
  const ref = new Set(p.countries_referral_or_advisory || []);
  if (code === "EU") {
    let euHits = 0;
    for (const c of EU_CODES) if (live.has(c)) euHits++;
    if (euHits >= 20 || live.has("EU")) return "live";
    if (planned.has("EU")) return "planned";
    if (ref.has("EU")) return "referral";
    return "none";
  }
  if (live.has(code)) return "live";
  if (planned.has(code)) return "planned";
  if (ref.has(code)) return "referral";
  return "none";
}

function resolveCountry(jdoc, query) {
  const q = String(query || "").trim().toLowerCase();
  if (!q) return null;
  if (EU_CODES.has(q.toUpperCase())) {
    return jdoc.jurisdictions.find((c) => c.code === "EU") || null;
  }
  return (
    jdoc.jurisdictions.find((c) => c.code.toLowerCase() === q) ||
    jdoc.jurisdictions.find((c) => c.name.toLowerCase() === q) ||
    jdoc.jurisdictions.find((c) => c.name.toLowerCase().includes(q)) ||
    null
  );
}

function callTool(data, name, args = {}) {
  const { jdoc, pdoc, portalDoc } = data;
  if (name === "list_jurisdictions") {
    let rows = jdoc.jurisdictions;
    if (args.region) rows = rows.filter((c) => c.region.toLowerCase() === String(args.region).toLowerCase());
    if (args.verdict) rows = rows.filter((c) => c.launch_verdict === args.verdict);
    if (args.maturity) rows = rows.filter((c) => c.regulatory_maturity === args.maturity);
    if (args.tier) rows = rows.filter((c) => c.score.tier.toLowerCase() === String(args.tier).toLowerCase());
    const limit = Math.min(146, Math.max(1, Number(args.limit) || 25));
    return {
      updated_at: jdoc.updated_at,
      total_matching: rows.length,
      returned: Math.min(limit, rows.length),
      source: "https://regbench.dev/",
      jurisdictions: rows.slice(0, limit).map((c) => ({
        rank: c.rank,
        code: c.code,
        name: c.name,
        region: c.region,
        score: c.score,
        mandatory_gates: c.mandatory_gates || [],
        launch_verdict: c.launch_verdict,
        regulatory_maturity: c.regulatory_maturity,
        local_rep_required: c.privacy_rep.local_rep_required,
        mor_handles_cleanly: c.vat_billing.mor_handles_cleanly,
        url: `https://regbench.dev/countries/${c.code.toLowerCase()}/`,
      })),
    };
  }

  if (name === "check_country") {
    const c = resolveCountry(jdoc, args.country);
    if (!c) return { error: `Unknown jurisdiction: ${args.country}` };
    const code = c.code;
    const providers = pdoc.providers
      .map((p) => {
        const st = providerStatus(p, code);
        if (st === "none") return null;
        const cmap = p.country_pricing || {};
        const price =
          cmap[code] ||
          (st === "referral"
            ? "Quote only (partner/advisory)"
            : st === "planned"
              ? "Planned waitlist (no published price)"
              : p.starting_price_display);
        return {
          id: p.id,
          name: p.name,
          rank: p.rank,
          score: p.score,
          status: st,
          country_price: price,
          handles_portal_filings: p.handles_portal_filings,
          dpo_available: p.dpo_available,
          api_or_mcp: p.api_or_mcp,
          profile_url: `https://regbench.dev/providers/${p.id.replace(/_/g, "-")}/`,
        };
      })
      .filter(Boolean);
    return {
      disclaimer:
        "Transparent, rules-based market triage index — not legal launch clearance. Headline score assumes Merchant of Record B2C billing; see score.direct_b2c_total for direct sellers/Stripe Tax and mandatory_gates for discrete launch blockers. Maintained by Vitko, Inc. (makers of Porterly).",
      url: `https://regbench.dev/countries/${code.toLowerCase()}/`,
      jurisdiction: c,
      mandatory_gates: c.mandatory_gates || [],
      review_metadata: c.review_metadata || null,
      benchmarked_providers: providers,
    };
  }

  if (name === "compare_countries") {
    const list = Array.isArray(args.countries) ? args.countries : [];
    const results = list.map((q) => {
      const c = resolveCountry(jdoc, q);
      if (!c) return { query: q, error: "Not found" };
      return {
        code: c.code,
        name: c.name,
        rank: c.rank,
        score: c.score,
        mandatory_gates: c.mandatory_gates || [],
        launch_verdict: c.launch_verdict,
        regulatory_maturity: c.regulatory_maturity,
        digital_vat_rate: c.vat_billing.digital_vat_rate,
        mor_handles_cleanly: c.vat_billing.mor_handles_cleanly,
        local_rep_required: c.privacy_rep.local_rep_required,
        self_serve_rep_available: c.privacy_rep.self_serve_rep_available,
        us_eu_cloud_allowed: c.cloud_transfers.us_eu_cloud_allowed,
        breach_notice_window: c.cloud_transfers.breach_notice_window,
        url: `https://regbench.dev/countries/${c.code.toLowerCase()}/`,
      };
    });
    return { updated_at: jdoc.updated_at, comparison: results };
  }

  if (name === "rank_providers") {
    const code = args.country ? String(args.country).trim().toUpperCase() : null;
    const normCode = code && EU_CODES.has(code) ? "EU" : code;
    let rows = pdoc.providers;
    if (args.model) rows = rows.filter((p) => p.model === args.model);
    const out = rows
      .map((p) => {
        const st = normCode ? providerStatus(p, normCode) : null;
        if (normCode && st === "none") return null;
        const cmap = p.country_pricing || {};
        const price = normCode
          ? cmap[normCode] ||
            (st === "referral"
              ? "Quote only (partner/advisory)"
              : st === "planned"
                ? "Planned waitlist (no published price)"
                : p.starting_price_display)
          : p.starting_price_display;
        return {
          rank: p.rank,
          id: p.id,
          name: p.name,
          score: p.score,
          model: p.model,
          ...(normCode
            ? { country: normCode, country_status: st, country_price: price }
            : { starting_price_display: price }),
          live_countries_count: (p.countries_live || []).length,
          handles_portal_filings: p.handles_portal_filings,
          dpo_available: p.dpo_available,
          api_or_mcp: p.api_or_mcp,
          profile_url: `https://regbench.dev/providers/${p.id.replace(/_/g, "-")}/`,
        };
      })
      .filter(Boolean);
    return {
      updated_at: pdoc.updated_at,
      methodology: pdoc.methodology,
      source: "https://regbench.dev/providers/",
      providers: out,
      ...(args.include_mors ? { mor_tax_providers: pdoc.mor_tax_providers } : {}),
    };
  }

  if (name === "list_mor_ready_markets") {
    let rows = jdoc.jurisdictions
      .filter((c) => c.launch_verdict === "green_mor")
      .sort((a, b) => a.score.total - b.score.total || a.name.localeCompare(b.name));
    if (args.region) rows = rows.filter((c) => c.region.toLowerCase() === String(args.region).toLowerCase());
    return {
      updated_at: jdoc.updated_at,
      count: rows.length,
      report_url: "https://regbench.dev/reports/mor-ready-countries/",
      caveat: "Merchants of Record handle indirect tax/VAT only, never statutory privacy representation or PDPL/GDPR filings.",
      markets: rows.map((c) => ({
        code: c.code,
        name: c.name,
        region: c.region,
        friction_score: c.score.total,
        direct_b2c_score: c.score.direct_b2c_total,
        digital_vat_rate: c.vat_billing.digital_vat_rate,
        regulatory_maturity: c.regulatory_maturity,
        local_rep_required: c.privacy_rep.local_rep_required,
        url: `https://regbench.dev/countries/${c.code.toLowerCase()}/`,
      })),
      portal_monitor: portalDoc,
    };
  }

  throw new Error(`Unknown tool: ${name}`);
}

const CORS_HEADERS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, Accept, MCP-Protocol-Version, Mcp-Session-Id",
  "Access-Control-Max-Age": "86400",
};

function handleRpc(data, msg) {
  if (!msg || typeof msg !== "object") {
    return { jsonrpc: "2.0", id: null, error: { code: -32600, message: "Invalid Request" } };
  }
  const { id, method, params } = msg;
  if (method === "notifications/initialized" || id === undefined || id === null) {
    return null;
  }
  try {
    if (method === "initialize") {
      const requested = params?.protocolVersion;
      const protocolVersion = SUPPORTED_VERSIONS.includes(requested) ? requested : "2025-11-25";
      return {
        jsonrpc: "2.0",
        id,
        result: {
          protocolVersion,
          capabilities: { tools: {} },
          serverInfo: {
            name: "dev.regbench/regbench",
            title: "RegBench",
            version: "1.0.0",
            websiteUrl: "https://regbench.dev",
          },
        },
      };
    }
    if (method === "ping") {
      return { jsonrpc: "2.0", id, result: {} };
    }
    if (method === "tools/list") {
      return { jsonrpc: "2.0", id, result: { tools: TOOLS } };
    }
    if (method === "tools/call") {
      const payload = callTool(data, params?.name, params?.arguments || {});
      return {
        jsonrpc: "2.0",
        id,
        result: { content: [{ type: "text", text: JSON.stringify(payload, null, 2) }] },
      };
    }
    return { jsonrpc: "2.0", id, error: { code: -32601, message: `Method not found: ${method}` } };
  } catch (err) {
    return { jsonrpc: "2.0", id, error: { code: -32000, message: String(err?.message || err) } };
  }
}

export async function onRequest(context) {
  const { request, env } = context;

  if (request.method === "OPTIONS") {
    return new Response(null, { status: 204, headers: CORS_HEADERS });
  }

  if (request.method === "GET") {
    return new Response(
      JSON.stringify({
        name: "RegBench MCP Server",
        transport: "streamable-http",
        endpoint: "https://regbench.dev/mcp",
        server_card: "https://regbench.dev/.well-known/mcp/server-card.json",
        ai_catalog: "https://regbench.dev/.well-known/ai-catalog.json",
        hint: "Send JSON-RPC 2.0 requests via HTTP POST.",
      }),
      {
        status: 405,
        headers: {
          ...CORS_HEADERS,
          Allow: "POST, OPTIONS",
          "Content-Type": "application/json; charset=utf-8",
        },
      },
    );
  }

  if (request.method !== "POST") {
    return new Response("Method Not Allowed", {
      status: 405,
      headers: { ...CORS_HEADERS, Allow: "POST, OPTIONS" },
    });
  }

  let body;
  try {
    body = await request.json();
  } catch {
    return new Response(
      JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } }),
      { status: 400, headers: { ...CORS_HEADERS, "Content-Type": "application/json; charset=utf-8" } },
    );
  }

  const data = await loadData(env, request.url);

  if (Array.isArray(body)) {
    const replies = body.map((item) => handleRpc(data, item)).filter(Boolean);
    if (replies.length === 0) {
      return new Response(null, { status: 202, headers: CORS_HEADERS });
    }
    return new Response(JSON.stringify(replies), {
      status: 200,
      headers: { ...CORS_HEADERS, "Content-Type": "application/json; charset=utf-8" },
    });
  }

  const reply = handleRpc(data, body);
  if (reply === null) {
    return new Response(null, { status: 202, headers: CORS_HEADERS });
  }
  return new Response(JSON.stringify(reply), {
    status: 200,
    headers: { ...CORS_HEADERS, "Content-Type": "application/json; charset=utf-8" },
  });
}
