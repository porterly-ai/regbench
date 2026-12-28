#!/usr/bin/env node
/**
 * RegBench Read-Only MCP Server (stdio JSON-RPC 2.0, zero external dependencies).
 * Exposes RegBench's 146-jurisdiction (172-country) SaaS Launch Friction Index,
 * 20 scored privacy representative providers, and 6 MoR/tax engines to AI agents.
 *
 * Open-source MIT dataset maintained by Vitko, Inc. (makers of Porterly).
 * Operational reference only — not legal or tax advice.
 */

import fs from "node:fs";
import path from "node:path";
import readline from "node:readline";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DATA_DIR = path.resolve(__dirname, "..", "data");

const jdoc = JSON.parse(fs.readFileSync(path.join(DATA_DIR, "jurisdictions.json"), "utf8"));
const pdoc = JSON.parse(fs.readFileSync(path.join(DATA_DIR, "providers.json"), "utf8"));
const portalDoc = fs.existsSync(path.join(DATA_DIR, "portal-status.json"))
  ? JSON.parse(fs.readFileSync(path.join(DATA_DIR, "portal-status.json"), "utf8"))
  : { checked_at: null, probes: [] };

const EU_CODES = new Set([
  "AT","BE","BG","HR","CY","CZ","DK","EE","FI","FR","DE","GR","HU","IE",
  "IT","LV","LT","LU","MT","NL","PL","PT","RO","SK","SI","ES","SE",
]);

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

function resolveCountry(query) {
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
      "Get the complete 4-pillar SaaS compliance dossier (digital VAT/MoR, local privacy rep, government portals, cloud transfers, primary sources) plus country-specific verified provider pricing for a jurisdiction (ISO-2 code or name).",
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
    description: "Compare 2 to 6 jurisdictions side by side across friction scores, digital VAT/MoR handling, local privacy rep requirements, and cloud transfer rules.",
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
      "Rank and compare the 20 scored privacy representative providers (0-100 deterministic score) and optionally filter by country coverage or self-serve model. Also includes the 6 Merchant of Record / tax engines.",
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

function callTool(name, args = {}) {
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
        launch_verdict: c.launch_verdict,
        regulatory_maturity: c.regulatory_maturity,
        local_rep_required: c.privacy_rep.local_rep_required,
        mor_handles_cleanly: c.vat_billing.mor_handles_cleanly,
        url: `https://regbench.dev/countries/${c.code.toLowerCase()}/`,
      })),
    };
  }

  if (name === "check_country") {
    const c = resolveCountry(args.country);
    if (!c) return { error: `Unknown jurisdiction: ${args.country}` };
    const code = c.code;
    const providers = pdoc.providers
      .map((p) => {
        const st = providerStatus(p, code);
        if (st === "none") return null;
        const cmap = p.country_pricing || {};
        const price =
          cmap[code] ||
          (st === "referral" ? "Quote only (partner/advisory)" : st === "planned" ? "Planned waitlist (no published price)" : p.starting_price_display);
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
      const c = resolveCountry(q);
      if (!c) return { query: q, error: "Not found" };
      return {
        code: c.code,
        name: c.name,
        rank: c.rank,
        score: c.score,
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
            (st === "referral" ? "Quote only (partner/advisory)" : st === "planned" ? "Planned waitlist (no published price)" : p.starting_price_display)
          : p.starting_price_display;
        return {
          rank: p.rank,
          id: p.id,
          name: p.name,
          score: p.score,
          model: p.model,
          ...(normCode ? { country: normCode, country_status: st, country_price: price } : { starting_price_display: price }),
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

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });

function send(msg) {
  process.stdout.write(JSON.stringify(msg) + "\n");
}

rl.on("line", (line) => {
  const trimmed = line.trim();
  if (!trimmed) return;
  let req;
  try {
    req = JSON.parse(trimmed);
  } catch {
    return;
  }
  const { id, method, params } = req;
  if (method === "notifications/initialized") return;

  try {
    if (method === "initialize") {
      send({
        jsonrpc: "2.0",
        id,
        result: {
          protocolVersion: "2024-11-05",
          capabilities: { tools: {} },
          serverInfo: { name: "regbench", version: "1.0.0" },
        },
      });
    } else if (method === "tools/list") {
      send({ jsonrpc: "2.0", id, result: { tools: TOOLS } });
    } else if (method === "tools/call") {
      const payload = callTool(params?.name, params?.arguments || {});
      send({
        jsonrpc: "2.0",
        id,
        result: { content: [{ type: "text", text: JSON.stringify(payload, null, 2) }] },
      });
    } else if (method === "ping") {
      send({ jsonrpc: "2.0", id, result: {} });
    } else if (id !== undefined) {
      send({ jsonrpc: "2.0", id, error: { code: -32601, message: `Method not found: ${method}` } });
    }
  } catch (err) {
    if (id !== undefined) {
      send({ jsonrpc: "2.0", id, error: { code: -32000, message: String(err?.message || err) } });
    }
  }
});
