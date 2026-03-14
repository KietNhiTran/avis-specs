/**
 * Tests that each MCP server defined in .github/copilot/mcp.json starts correctly
 * by performing the MCP initialize handshake over stdio.
 */

import { spawn } from 'child_process';
import { readFileSync } from 'fs';
import { fileURLToPath } from 'url';
import { dirname, join } from 'path';

const __dirname = dirname(fileURLToPath(import.meta.url));
const repoRoot = join(__dirname, '..');

const MCP_CONFIG_PATH = join(repoRoot, '.github', 'copilot', 'mcp.json');
const INITIALIZE_TIMEOUT_MS = 60_000;

const INIT_REQUEST =
  JSON.stringify({
    jsonrpc: '2.0',
    id: 1,
    method: 'initialize',
    params: {
      protocolVersion: '2024-11-05',
      capabilities: {},
      clientInfo: { name: 'mcp-startup-test', version: '1.0.0' },
    },
  }) + '\n';

/**
 * Spawns an MCP server, sends an initialize request, and resolves with the
 * server's result object on success or rejects with an Error on failure.
 */
function testMCPServer(serverName, command, args) {
  return new Promise((resolve, reject) => {
    const proc = spawn(command, args, { stdio: ['pipe', 'pipe', 'pipe'] });

    let stdout = '';
    let stderr = '';
    let settled = false;

    const finish = (err, result) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      try {
        proc.kill();
      } catch {
        // process may have already exited
      }
      if (err) reject(err);
      else resolve(result);
    };

    const timer = setTimeout(() => {
      finish(
        new Error(
          `${serverName}: timed out after ${INITIALIZE_TIMEOUT_MS / 1000}s – no initialize response received`
        )
      );
    }, INITIALIZE_TIMEOUT_MS);

    proc.stdout.on('data', (chunk) => {
      stdout += chunk.toString();
      // MCP uses newline-delimited JSON-RPC messages; also try the trailing
      // (potentially complete) segment that lacks a final newline.
      const lines = stdout.split('\n');
      stdout = lines.pop(); // keep any incomplete trailing line

      // Include the trailing segment so a message without a final newline is
      // still processed.
      const candidates = stdout.trim() ? [...lines, stdout] : lines;

      for (const line of candidates) {
        if (!line.trim()) continue;
        let msg;
        try {
          msg = JSON.parse(line);
        } catch {
          continue; // skip non-JSON lines (e.g. banner text)
        }

        if (msg.id === 1 && msg.result) {
          finish(null, msg.result);
          return;
        }
        if (msg.id === 1 && msg.error) {
          finish(
            new Error(
              `${serverName}: initialize returned JSON-RPC error ${msg.error.code}: ${msg.error.message}`
            )
          );
          return;
        }
      }
    });

    proc.stderr.on('data', (chunk) => {
      stderr += chunk.toString();
    });

    proc.on('error', (err) => {
      finish(
        new Error(
          `${serverName}: failed to spawn process – ${err.message}`
        )
      );
    });

    proc.on('exit', (code) => {
      if (!settled) {
        finish(
          new Error(
            `${serverName}: process exited unexpectedly (code ${code})${stderr ? `\nstderr: ${stderr.trim()}` : ''}`
          )
        );
      }
    });

    proc.stdin.write(INIT_REQUEST);
  });
}

async function main() {
  let config;
  try {
    config = JSON.parse(readFileSync(MCP_CONFIG_PATH, 'utf-8'));
  } catch (err) {
    console.error(`Failed to read MCP config at ${MCP_CONFIG_PATH}: ${err.message}`);
    process.exit(1);
  }

  const servers = config.mcpServers ?? {};
  const names = Object.keys(servers);

  if (names.length === 0) {
    console.error('No MCP servers defined in mcp.json');
    process.exit(1);
  }

  console.log(`Testing ${names.length} MCP server(s) from ${MCP_CONFIG_PATH}\n`);

  let passed = 0;
  let failed = 0;

  for (const name of names) {
    const { command, args = [] } = servers[name];
    process.stdout.write(`  ${name} … `);
    try {
      const result = await testMCPServer(name, command, args);
      const info = result.serverInfo
        ? `${result.serverInfo.name ?? 'unknown'} v${result.serverInfo.version ?? 'unknown'}`
        : '(no serverInfo)';
      console.log(`PASS  (${info})`);
      passed++;
    } catch (err) {
      console.log(`FAIL\n    ${err.message}`);
      failed++;
    }
  }

  console.log(`\n${passed} passed, ${failed} failed`);

  if (failed > 0) process.exit(1);
}

main();
