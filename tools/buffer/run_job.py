"""Run one Buffer job with the BUFFER_API_KEY secret (GraphQL API at https://api.buffer.com).
This repo is public, so results never contain account, organization, channel or post ids, and the key is never printed.
Channels are resolved by service name at run time.
Job JSON:
  {"type": "check"}   -> confirm the key works; report which services are connected (names only)
  {"type": "posts", "posts": [{"ref", "service": "facebook|youtube|tiktok", "text", "videoUrl", "dueAt", "draft", "metadata"}]}
Result: post-results/<job>.json with ok/error per item."""
import json, os, sys, urllib.request, urllib.error

KEY = os.environ.get("BUFFER_API_KEY", "")
job_path, out_path = sys.argv[1], sys.argv[2]
job = json.load(open(job_path))
res = {"job": os.path.basename(job_path), "type": job.get("type")}


def gql(query, variables=None):
    body = json.dumps({"query": query, "variables": variables or {}}).encode()
    rq = urllib.request.Request("https://api.buffer.com", data=body, headers={"Content-Type": "application/json", "Authorization": "Bearer " + KEY, "User-Agent": "latchlore-render"})
    try:
        with urllib.request.urlopen(rq, timeout=90) as r:
            return r.status, json.loads(r.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, {"errors": [{"message": e.read().decode()[:600]}], "retry_after": e.headers.get("Retry-After")}
    except Exception as e:
        return 0, {"errors": [{"message": repr(e)[:300]}]}


def errs(body):
    return [str(e.get("message", ""))[:300] for e in (body.get("errors") or [])]


def channels():
    st, b = gql("query { account { organizations { id } } }")
    if errs(b):
        return None, {"status": st, "errors": errs(b)}
    out = {}
    for o in b["data"]["account"]["organizations"]:
        st, c = gql("query($o: OrganizationId!) { channels(input: { organizationId: $o }) { id name service } }", {"o": o["id"]})
        if errs(c):
            return None, {"status": st, "errors": errs(c)}
        for ch in c["data"]["channels"]:
            out[ch["service"].lower()] = ch
    return out, None


if not KEY:
    res["error"] = "BUFFER_API_KEY secret is missing"
else:
    ch, err = channels()
    if err:
        res["error"] = err
    elif job["type"] == "check":
        res["ok"] = True
        res["services"] = sorted({k: v["name"] for k, v in ch.items()}.items())
    elif job["type"] == "posts":
        M = """mutation($input: CreatePostInput!) { createPost(input: $input) {
          ... on PostActionSuccess { post { status dueAt } }
          ... on MutationError { message } } }"""
        res["posts"] = []
        for p in job["posts"]:
            c = ch.get(p["service"])
            if not c:
                res["posts"].append({"ref": p.get("ref"), "ok": False, "error": "service not connected: " + p["service"]}); continue
            inp = {"text": p["text"], "channelId": c["id"], "schedulingType": "automatic", "mode": "customScheduled" if p.get("dueAt") else "addToQueue"}
            if p.get("dueAt"): inp["dueAt"] = p["dueAt"]
            if p.get("draft"): inp["saveToDraft"] = True
            if p.get("videoUrl"): inp["assets"] = [{"video": {"url": p["videoUrl"]}}]
            if p.get("metadata"): inp["metadata"] = p["metadata"]
            st, b = gql(M, {"input": inp})
            r = ((b.get("data") or {}).get("createPost") or {})
            item = {"ref": p.get("ref"), "service": p["service"], "http": st}
            if r.get("post"):
                item.update(ok=True, status=r["post"].get("status"), dueAt=r["post"].get("dueAt"))
            else:
                item.update(ok=False, error=(r.get("message") or "; ".join(errs(b)))[:400])
            res["posts"].append(item)
json.dump(res, open(out_path, "w"), indent=1)
print("job done:", res.get("type"), "error" if "error" in res else "ok")
