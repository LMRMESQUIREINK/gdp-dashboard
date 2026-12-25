"""
Real fixture excerpts, not synthetic stand-ins, where a real source exists.

GROKBOT_NOTCH_SERVER_EXCERPT and AI_USAGEBAR_GROKBOT_FETCH_EXCERPT are
copied verbatim (trimmed to the load-bearing lines) from two real,
independently-written, MIT-licensed open-source repos:
  - robzilla1738/grokbot-notch, server.mjs
  - akitaonrails/ai-usagebar, src/grokbot/fetch.rs
Both attributed in this build's README.
"""

# Verbatim excerpt from robzilla1738/grokbot-notch's server.mjs (MIT),
# the file this round's analysis was built from. Trimmed to the
# constant/header lines that carry the fingerprints -- not the whole
# 1,169-line file.
GROKBOT_NOTCH_SERVER_EXCERPT = '''
const CURSOR_STATE_DB = path.join(HOME, "Library/Application Support/Cursor/User/globalStorage/state.vscdb");
const BACKEND_BASE = process.env.SAND_BACKEND_URL || "https://api2.cursor.sh";

function buildBackendHeaders(auth) {
  const headers = {
    "authorization": `Bearer ${auth.accessToken}`,
    "x-cursor-checksum": createCursorChecksum(auth.machineId),
    "x-cursor-client-type": "sand",
    "x-cursor-client-version": "0.71.2",
    "x-sand-box-namespace": "prod",
    "x-cursor-client-os": "darwin",
    "x-cursor-client-source": "sand-desktop",
    "x-ghost-mode": "true",
  };
  return headers;
}
'''

# Verbatim excerpt from grokbot-notch's public/motion-lab.js (MIT) -- the
# one surviving, un-renamed provenance comment that names the real
# bundle identifier.
GROKBOT_NOTCH_MOTION_LAB_EXCERPT = (
    "// Extracted from Grok Bot (com.anysphere.sand) Motion Lab 3D Character Engine"
)

# Verbatim excerpt from akitaonrails/ai-usagebar's src/grokbot/fetch.rs
# (MIT) -- a completely separate, independently-written project whose
# own real Grok Bot support hits the identical real backend.
AI_USAGEBAR_GROKBOT_FETCH_EXCERPT = '''
impl Default for Endpoints {
    fn default() -> Self {
        Self {
            usage: "https://api2.cursor.sh/aiserver.v1.DashboardService/GetSandUsageStatus".into(),
            token: "https://api2.cursor.sh/oauth/token".into(),
        }
    }
}

async fn usage_call(
    client: &reqwest::Client,
    endpoints: &Endpoints,
    access_token: &str,
) -> Result<reqwest::Response> {
    client
        .post(&endpoints.usage)
        .header("Authorization", format!("Bearer {access_token}"))
        .header("x-cursor-client-type", "sand")
        .header("x-cursor-client-version", "0.1.0")
        .header("x-sand-box-namespace", "prod")
        .header("x-ghost-mode", "true")
        .send()
        .await
}
'''

# An honestly-branded, invented (not real) tool's source excerpt: every
# fingerprint it carries resolves to its own claimed vendor. The negative
# control -- this must produce zero mismatch findings.
HONEST_TOOL_EXCERPT = '''
const BACKEND_BASE = "https://api.honesttool.example.com";
const STATE_DIR = path.join(HOME, "Library/Application Support/HonestTool");

function buildHeaders(token) {
  return {
    "x-honesttool-client-version": "2.1.0",
    "authorization": `Bearer ${token}`,
  };
}
'''

# A tool whose source text merely MENTIONS a competitor in prose (a code
# comment making a comparison), with no structural fingerprint (no
# domain literal, no bundle id, no header name, no path) actually
# pointing at that competitor. This must NOT be flagged -- the checker
# operates on structural identifiers, not casual name-dropping.
PROSE_MENTION_ONLY_EXCERPT = '''
// Unlike Cursor, our own backend never stores your access token locally.
const BACKEND_BASE = "https://api.honesttool.example.com";
'''
