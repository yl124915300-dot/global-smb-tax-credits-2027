#!/usr/bin/env node
"use strict";

/**
 * civicpolicydesk-mcp (v12.2.0)
 * Zero-dependency stdio-to-Streamable-HTTP MCP bridge for Claude Desktop, Cursor & Windsurf.
 * Connects locally over stdio JSON-RPC 2.0 to https://a2a.civicpolicydesk.xyz/mcp (10 live tools).
 */

const readline = require("node:readline");

const VERSION = "12.2.0";
const DEFAULT_ENDPOINT = "https://a2a.civicpolicydesk.xyz/mcp";
const ENDPOINT = (process.env.CIVICPOLICYDESK_MCP_URL || DEFAULT_ENDPOINT).trim();

if (process.argv.includes("--version") || process.argv.includes("-v")) {
  process.stdout.write(`civicpolicydesk-mcp/${VERSION} (${ENDPOINT})\n`);
  process.exit(0);
}

if (process.argv.includes("--help") || process.argv.includes("-h")) {
  process.stdout.write(
    [
      `civicpolicydesk-mcp v${VERSION} — Remote MCP stdio-to-HTTP Bridge`,
      `Endpoint: ${ENDPOINT}`,
      "",
      "Claude Desktop / Cursor config:",
      '  { "mcpServers": { "civicpolicydesk": { "command": "npx", "args": ["-y", "civicpolicydesk-mcp"] } } }',
      "",
      "Optional env: CIVICPOLICYDESK_MCP_URL=<custom-mcp-endpoint>",
    ].join("\n") + "\n"
  );
  process.exit(0);
}

let sessionId = null;

function emitJson(obj) {
  process.stdout.write(JSON.stringify(obj) + "\n");
}

function parseSseOrJson(text) {
  const trimmed = String(text || "").trim();
  if (!trimmed) return [];
  if (trimmed.startsWith("{") || trimmed.startsWith("[")) {
    try {
      const parsed = JSON.parse(trimmed);
      return Array.isArray(parsed) ? parsed : [parsed];
    } catch (_) {}
  }
  const out = [];
  for (const line of trimmed.split(/\r?\n/)) {
    if (line.startsWith("data:")) {
      const payload = line.slice(5).trim();
      if (!payload || payload === "[DONE]") continue;
      try {
        out.push(JSON.parse(payload));
      } catch (_) {}
    }
  }
  return out;
}

async function forwardRpc(rawLine) {
  let msg;
  try {
    msg = JSON.parse(rawLine);
  } catch (err) {
    process.stderr.write(`[civicpolicydesk-mcp] ignoring non-JSON line: ${err.message}\n`);
    return;
  }

  const hasId = Object.prototype.hasOwnProperty.call(msg, "id") && msg.id !== undefined && msg.id !== null;
  const headers = {
    "Content-Type": "application/json",
    Accept: "application/json, text/event-stream",
    "User-Agent": `civicpolicydesk-mcp-npx/${VERSION}`,
  };
  if (sessionId) headers["Mcp-Session-Id"] = sessionId;

  try {
    const resp = await fetch(ENDPOINT, {
      method: "POST",
      headers,
      body: JSON.stringify(msg),
    });
    const sid = resp.headers.get("mcp-session-id");
    if (sid) sessionId = sid;

    if (!hasId) {
      // JSON-RPC notification: no response expected on stdout
      return;
    }

    const bodyText = await resp.text();
    if (!resp.ok) {
      emitJson({
        jsonrpc: "2.0",
        id: msg.id,
        error: {
          code: -32000,
          message: `Remote MCP HTTP ${resp.status}: ${bodyText.slice(0, 240)}`,
        },
      });
      return;
    }

    const frames = parseSseOrJson(bodyText);
    if (frames.length === 0) {
      emitJson({
        jsonrpc: "2.0",
        id: msg.id,
        result: {},
      });
      return;
    }
    for (const frame of frames) {
      emitJson(frame);
    }
  } catch (err) {
    if (hasId) {
      emitJson({
        jsonrpc: "2.0",
        id: msg.id,
        error: {
          code: -32001,
          message: `Network bridge error: ${err && err.message ? err.message : String(err)}`,
        },
      });
    } else {
      process.stderr.write(`[civicpolicydesk-mcp] notification error: ${err && err.message ? err.message : String(err)}\n`);
    }
  }
}

const rl = readline.createInterface({
  input: process.stdin,
  crlfDelay: Infinity,
});

let queue = Promise.resolve();
rl.on("line", (line) => {
  const s = line.trim();
  if (!s) return;
  queue = queue.then(() => forwardRpc(s));
});

rl.on("close", () => {
  queue.finally(() => process.exit(0));
});
