"""GitHub.com via gh. Only explicit failed-job retries can write."""
import os
import re
from .config import run, require, target


def api(path, pages=False):
    flags = ["--paginate", "--slurp"] if pages else []
    data = run("gh", "api", "--hostname", "github.com", *flags, path, parse=True, timeout=90)
    return [item for page in data for item in page] if pages else data


def eligible(t, issue):
    labels = {x["name"] for x in issue["labels"]}
    roles = [x[4:] for x in labels if x.startswith("mia:") and x != "mia:ready"]
    if issue["state"] != "open" or "pull_request" in issue or "mia:ready" not in labels:
        return None
    if len(roles) != 1 or roles[0] not in t["roles"]:
        return None
    if t["assignee"].lower() not in {x["login"].lower() for x in issue["assignees"]}:
        return None
    return roles[0]


def clear(repo, num):
    blockers = api(f"repos/{repo}/issues/{num}/dependencies/blocked_by?per_page=100", True)
    return all(b.get("state") == "closed" for b in blockers)


def scan(repo, t, read=None):
    read = read or api
    base = "repos/" + repo
    issues = read(base + "/issues?state=open&per_page=100", True)
    runs = read(base + "/actions/runs?per_page=15")["workflow_runs"]
    rows, pulls = [], []
    for i in issues:
        n = int(i["number"])
        if "pull_request" in i:
            pulls.append(n)
            continue
        role = eligible(t, i) if t else None
        state = "backlog"
        if role:
            state = "ready" if clear(repo, n) else "blocked"
        rows.append(dict(n=n, title=i["title"], role=role, state=state,
                         updated=i["updated_at"], priority="priority:high" in {x["name"] for x in i["labels"]}))
    return {"issues": rows, "pulls": pulls, "runs": [
        dict(id=int(r["id"]), name=r["name"], status=r["conclusion"] or r["status"],
             sha=r["head_sha"][:8]) for r in runs]}


def retry(c, repo, rid, apply):
    """Retry only previously audited, non-deploying, same-repo PR jobs."""
    trusted = target(c, repo)["ci"]
    base = f"repos/{repo}/actions/runs/{rid}"
    r = api(base)
    require(r["event"] == "pull_request" and r["status"] == "completed"
            and r["conclusion"] == "failure" and r["run_attempt"] == 1
            and (r.get("head_repository") or {}).get("full_name", "").lower() == repo,
            "Solo primo fallimento PR interna")
    path = r["path"]
    require(re.fullmatch(r"\.github/workflows/[A-Za-z0-9_-]+\.ya?ml", path)
            and path in trusted and re.fullmatch("[a-f0-9]{40}", trusted[path]),
            "Workflow test non autorizzato")
    require(len(r["pull_requests"]) == 1, "PR non univoca")
    pr = api(f"repos/{repo}/pulls/{int(r['pull_requests'][0]['number'])}")
    require(pr["state"] == "open" and pr["head"]["sha"] == r["head_sha"], "SHA superato")
    for ref in (r["head_sha"], pr["base"]["sha"]):
        blob = api(f"repos/{repo}/contents/{path}?ref={ref}")
        require(blob["sha"] == trusted[path], "Workflow cambiato. Serve nuovo audit.")
    if apply:
        require(os.environ.get("MIA_CI_TOKEN"), "Serve MIA_CI_TOKEN solo per il retry")
        run("gh", "api", "--hostname", "github.com", "-X", "POST", base + "/rerun-failed-jobs",
            env={**os.environ, "GH_TOKEN": os.environ["MIA_CI_TOKEN"]})
    print("Retry richiesto" if apply else "Simulazione retry", repo, rid, path)


def merged_evidence(repo, n):
    """Only free a slot on a closed issue tied to the exact merged commit."""
    base = f"repos/{repo}/issues/{n}"
    issue = api(base)
    if issue["state"] != "closed" or issue.get("state_reason") != "completed":
        return None
    events = api(base + "/events?per_page=100", True)
    last = next((e for e in reversed(events) if e["event"] in ("closed", "reopened")), {})
    sha = last.get("commit_id") or ""
    if last.get("event") != "closed" or not re.fullmatch("[a-f0-9]{40}", sha):
        return None
    for pr in api(f"repos/{repo}/commits/{sha}/pulls?per_page=100", True):
        if (pr.get("merged_at") and pr["merge_commit_sha"] == sha
                and pr["base"]["repo"]["full_name"].lower() == repo):
            return f"PR #{int(pr['number'])} merged at {sha}"
    return None
