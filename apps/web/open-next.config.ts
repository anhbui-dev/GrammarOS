import { defineCloudflareConfig } from "@opennextjs/cloudflare";

// shortcut: no incremental cache (R2/KV), pages render per request; add r2IncrementalCache if it gets slow
export default defineCloudflareConfig();
