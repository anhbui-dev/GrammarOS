const worker = {
  async scheduled(event, env) {
    // the free server sleeps after 15 idle minutes: ping it in between, run the reminder tick only on the hour
    const tick = new Date(event.scheduledTime).getUTCMinutes() === 0;
    const r = await fetch(`${env.API_ORIGIN}/api/v1/${tick ? "cron/tick" : "health"}`, {
      method: tick ? "POST" : "GET",
      headers: tick ? { "x-cron-secret": env.CRON_SECRET } : {},
      signal: AbortSignal.timeout(90_000), // a sleeping free server takes up to a minute to wake
    });
    if (!r.ok) throw new Error(`${tick ? "tick" : "ping"} failed: ${r.status}`);
  },
};

export default worker;
