const worker = {
  async scheduled(_event, env) {
    const r = await fetch(`${env.API_ORIGIN}/api/v1/cron/tick`, {
      method: "POST",
      headers: { "x-cron-secret": env.CRON_SECRET },
      signal: AbortSignal.timeout(90_000), // a sleeping free server takes up to a minute to wake
    });
    if (!r.ok) throw new Error(`tick failed: ${r.status}`);
  },
};

export default worker;
