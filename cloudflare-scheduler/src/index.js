/**
 * HRSolutionX Instagram Exact-Time Cron Scheduler (Cloudflare Worker)
 *
 * Fires daily at 07:12:00 UTC (10:12:00 Europe/Istanbul) with 99.99% reliability
 * and triggers GitHub Actions `instagram-publish.yml` via `workflow_dispatch`.
 *
 * Required Secret in Cloudflare Dashboard (Settings -> Variables and Secrets):
 *   - GITHUB_TOKEN : GitHub token with Actions write permission on the repo
 */

async function dispatchGithubWorkflow(env, workflow, reason) {
  const token = (env.GITHUB_TOKEN || "").trim();
  if (!token) {
    console.error(JSON.stringify({ event: "dispatch_error", reason, workflow, error: "Missing GITHUB_TOKEN secret" }));
    return { ok: false, status: 500, error: "Missing GITHUB_TOKEN secret" };
  }

  const owner = env.GH_OWNER || "elifaksutelgin-source";
  const repo = env.GH_REPO || "hrsolutionx-web";
  const lang = env.IG_LANG || "tr";

  const url = `https://api.github.com/repos/${owner}/${repo}/actions/workflows/${workflow}/dispatches`;
  const resp = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "hrsolutionx-cloudflare-scheduler",
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      ref: "main",
      inputs: {
        lang,
        post_id: "",
        dry_run: false,
      },
    }),
  });

  if (resp.status === 204) {
    console.log(JSON.stringify({ event: "dispatch_success", reason, workflow, lang, timestamp: new Date().toISOString() }));
    return { ok: true, status: 204 };
  }

  const body = await resp.text();
  console.error(JSON.stringify({ event: "dispatch_failed", reason, status: resp.status, body }));
  return { ok: false, status: resp.status, error: body };
}

const START_DATE_IST = "2026-12-28";

export default {
  async scheduled(controller, env, ctx) {
    const istDate = new Date(Date.now() + 3 * 3600 * 1000).toISOString().slice(0, 10);
    if (istDate < START_DATE_IST) {
      console.log(JSON.stringify({ event: "skip_before_start_date", istDate, startDate: START_DATE_IST }));
      return;
    }
    const reason = `cron:${controller.cron}`;
    ctx.waitUntil(
      Promise.all([
        dispatchGithubWorkflow(env, "instagram-publish.yml", reason),
        dispatchGithubWorkflow(env, "linkedin-publish.yml", reason),
      ])
    );
  },

  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/health" || url.pathname === "/") {
      return Response.json({
        status: "ok",
        service: "hrsolutionx-ig-scheduler",
        schedule: "10:00 Europe/Istanbul (07:00 UTC) daily starting 2026-12-28 (Instagram + LinkedIn)",
        workflow: env.GH_WORKFLOW || "instagram-publish.yml",
        hasGithubToken: Boolean(env.GITHUB_TOKEN),
      });
    }

    return new Response("Not Found", { status: 404 });
  },
};
