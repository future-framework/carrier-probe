# What a real GitLab says while people sign in with it: everybody in it is made up here.
import os, base64, hashlib, html, http.cookiejar, json, re, secrets, subprocess, time, urllib.error, urllib.parse, urllib.request
AT = "http://127.0.0.1:8929"; PW = "Kx9-wander-plume-204"; TOKEN = "glpat-made-up-for-this-look"
def sh(*a): 
    o = subprocess.run(a, capture_output=True, text=True); print("$", " ".join(a)[:160], "->", o.returncode, (o.stdout + o.stderr)[-900:].strip()); return o
t0 = time.time()
sh("docker", "run", "-d", "--name", "gl", "-p", "127.0.0.1:8929:8929", "--shm-size", "256m", "-e",
   "GITLAB_OMNIBUS_CONFIG=external_url '" + AT + "'; gitlab_rails['initial_root_password'] = '" + PW + "'; prometheus_monitoring['enable'] = false; puma['worker_processes'] = 2; sidekiq['concurrency'] = 5; gitlab_kas['enable'] = false; registry['enable'] = false;",
   "gitlab/gitlab-ce:" + os.environ["VERSION"] + "-ce.0")
class No(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a): return None
def ask(method, path, body=None, head=None, op=None, form=None):
    data = json.dumps(body).encode() if body is not None else urllib.parse.urlencode(form).encode() if form is not None else None
    h = {"content-type": "application/json"} if body is not None else {}
    h.update(head or {})
    r = urllib.request.Request(path if path.startswith("http") else AT + path, data=data, method=method, headers=h)
    try: a = (op or urllib.request.build_opener(No)).open(r, timeout=60)
    except urllib.error.HTTPError as e: a = e
    except Exception as e: return 0, {}, str(e)
    return a.status if hasattr(a, "status") else a.code, dict(a.headers), a.read().decode("utf-8", "replace")
while True:
    s = ask("GET", "/users/sign_in")[0]
    if s == 200: break
    if time.time() - t0 > 900: raise SystemExit("GitLab did not start: " + str(s))
    time.sleep(5)
print("up after", round(time.time() - t0), "s")
sh("docker", "exec", "gl", "gitlab-rails", "runner", "t = User.find_by_username('root').personal_access_tokens.create!(scopes: ['api', 'sudo'], name: 'look', expires_at: 5.days.from_now, token: nil) rescue nil; t = User.find_by_username('root').personal_access_tokens.build(scopes: ['api'], name: 'look2', expires_at: 5.days.from_now); t.set_token('" + TOKEN + "'); t.save!; puts t.id")
print("token after", round(time.time() - t0), "s")
NAMES = ("ann", "ben", "cyd", "dan", "eve", "fay", "gil", "hal", "ivy")
def api(method, path, body=None):
    s, h, b = ask(method, "/api/v4" + path, body, {"private-token": TOKEN}); print(method, path, s, b[:90].replace("\n", " ")); return json.loads(b) if b.strip()[:1] in "[{" and b.strip() else {}
ver = api("GET", "/version")
users = {n: api("POST", "/users", {"username": n, "name": n.title() + " Vale", "email": n + "@acme.test", "password": PW, "skip_confirmation": True}) for n in NAMES}
g = api("POST", "/groups", {"name": "Acme", "path": "acme", "visibility": "private"})
sub = api("POST", "/groups", {"name": "Platform", "path": "platform", "visibility": "private", "parent_id": g.get("id")})
for n, lvl in [("ann", 50)] + [(n, 30) for n in NAMES[1:]]: api("POST", f"/groups/{g['id']}/members", {"user_id": users[n]["id"], "access_level": lvl})
BACK = "http://127.0.0.1:4567/signin/done"
app = api("POST", "/applications", {"name": "SuperCI", "redirect_uri": BACK, "scopes": "openid profile", "confidential": True})
ID, SECRET = app["application_id"], app["secret"]
def token(form): return ask("POST", "/oauth/token", form=form)
print("wrong code", token({"client_id": ID, "client_secret": SECRET, "grant_type": "authorization_code", "code": "nope", "redirect_uri": BACK})[::2])
print("wrong secret", token({"client_id": ID, "client_secret": "nope", "grant_type": "authorization_code", "code": "nope", "redirect_uri": BACK})[::2])
print("wrong id", token({"client_id": "nope", "client_secret": SECRET, "grant_type": "authorization_code", "code": "nope", "redirect_uri": BACK})[::2])
def meta(page):
    m = re.search(r'name="csrf-token" content="([^"]+)"', page); return html.unescape(m[1]) if m else None
def browser(n):
    op = urllib.request.build_opener(No, urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
    s, h, page = ask("GET", "/users/sign_in", op=op)
    forms = re.findall(r"(?s)<form.*?</form>", page)
    if n == "ann": print("LOGIN PAGE", s, len(page), "forms", len(forms), [f[:700] for f in forms][:2], "meta", bool(meta(page)))
    s, h, b = ask("POST", "/users/sign_in", op=op, form={"authenticity_token": meta(page), "user[login]": n, "user[password]": PW, "user[remember_me]": "0"})
    print("LOGIN", n, s, h.get("Location"), b[:200])
    return op
def signs_in(n, op):
    v = secrets.token_urlsafe(40); ch = base64.urlsafe_b64encode(hashlib.sha256(v.encode()).digest()).rstrip(b"=").decode(); st = secrets.token_urlsafe(12)
    q = {"client_id": ID, "redirect_uri": BACK, "response_type": "code", "scope": "openid profile", "state": st, "code_challenge": ch, "code_challenge_method": "S256"}
    s, h, page = ask("GET", "/oauth/authorize?" + urllib.parse.urlencode(q), op=op)
    to = h.get("Location"); how = "sent on"
    if not to and "Redirecting" in page:
        how = "a page that goes on"; m = re.search(r'href="(http[^"]+code=[^"]+)"', page); to = html.unescape(m[1]) if m else None
        if n == "ann": print("THE PAGE THAT GOES ON", re.sub(r"\s+", " ", page)[:1300])
    elif not to:
        how = "asked"; s, h, page = ask("POST", "/oauth/authorize", op=op, form={"authenticity_token": meta(page), **q}); to = h.get("Location")
    code = urllib.parse.parse_qs(urllib.parse.urlparse(to or "").query).get("code", [""])[0]
    if not code: print("SIGNS IN", n, how, s, to, re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page))[:200]); return {}
    s, h, b = token({"client_id": ID, "client_secret": SECRET, "grant_type": "authorization_code", "code": code, "redirect_uri": BACK, "code_verifier": v})
    print("SIGNS IN", n, how, s, "expires_in", json.loads(b).get("expires_in") if s == 200 else b[:200])
    return json.loads(b) if s == 200 else {}
def short(s, h, b): return s, (h.get("WWW-Authenticate") or "")[:120], re.sub(r"\s+", " ", re.sub(r'"(access_token|refresh_token|id_token)":"[^"]*"', r'"\1":"…"', b))[:170]
def whose(t): return short(*ask("GET", "/oauth/userinfo", head={"authorization": "Bearer " + t.get("access_token", "")}))
def renews(t):
    s, h, b = token({"client_id": ID, "client_secret": SECRET, "grant_type": "refresh_token", "refresh_token": t.get("refresh_token", ""), "redirect_uri": BACK})
    return short(s, h, b), (json.loads(b) if s == 200 else {})
def looks(n, what, t):
    print(f"=== {n}: {what}"); print("  whose, old token:", whose(t)); r, new = renews(t); print("  renews:", r)
    if new: print("  whose, new token:", whose(new))
    else: print("  renews again:", renews(t)[0])
    print("  a code nobody was given:", short(*token({"client_id": ID, "client_secret": SECRET, "grant_type": "authorization_code", "code": "0" * 64, "redirect_uri": BACK, "code_verifier": "0" * 64}))[:3])
    return new

have = {}
for n in NAMES: op = browser(n); have[n] = (op, signs_in(n, op))
ids = {n: users[n]["id"] for n in NAMES}
have["ann"] = (have["ann"][0], looks("ann", "nothing changed", have["ann"][1]))
t = signs_in("ann", have["ann"][0]); have["ann"] = (have["ann"][0], t or have["ann"][1])
api("POST", f"/users/{ids['ben']}/block"); looks("ben", "blocked", have["ben"][1])
api("POST", f"/users/{ids['cyd']}/ban"); looks("cyd", "banned", have["cyd"][1])
sh("docker", "exec", "gl", "gitlab-rails", "runner", "u = User.find_by_username('dan'); u.update_columns(last_activity_on: 200.days.ago, current_sign_in_at: 200.days.ago, created_at: 300.days.ago)")
api("POST", f"/users/{ids['dan']}/deactivate"); looks("dan", "deactivated", have["dan"][1])
api("DELETE", f"/users/{ids['eve']}"); time.sleep(20); looks("eve", "deleted, what they made kept", have["eve"][1])
api("DELETE", f"/users/{ids['fay']}?hard_delete=true"); time.sleep(20); looks("fay", "deleted with everything", have["fay"][1])
api("DELETE", f"/groups/{g['id']}/members/{ids['gil']}"); looks("gil", "out of the group", have["gil"][1])
sh("docker", "exec", "gl", "gitlab-rails", "runner", "u = User.find_by_username('hal'); Authn::OauthApplication.revoke_tokens_and_grants_for(" + str(app["id"]) + ", u) rescue Doorkeeper::Application.revoke_tokens_and_grants_for(" + str(app["id"]) + ", u)"); looks("hal", "took the application's access away", have["hal"][1])
api("PUT", f"/users/{ids['ivy']}", {"password": PW + "-x", "email": "ivy@acme.test"}); have["ivy"] = (have["ivy"][0], looks("ivy", "given another password", have["ivy"][1]) or have["ivy"][1])
api("PUT", f"/groups/{g['id']}", {"require_two_factor_authentication": True, "two_factor_grace_period": 0}); time.sleep(3)
have["ann"] = (have["ann"][0], looks("ann", "the group asks for a second factor", have["ann"][1]) or have["ann"][1])
api("PUT", f"/groups/{g['id']}", {"require_two_factor_authentication": False}); time.sleep(3)
api("PUT", "/application/settings", {"enforce_terms": True, "terms": "Made-up terms"}); time.sleep(3)
have["ann"] = (have["ann"][0], looks("ann", "terms to accept", have["ann"][1]) or have["ann"][1])
api("PUT", "/application/settings", {"enforce_terms": False}); time.sleep(3)
api("PUT", f"/groups/{g['id']}", {"path": "acme-two", "name": "Acme Two"}); have["ann"] = (have["ann"][0], looks("ann", "the group renamed", have["ann"][1]) or have["ann"][1])
new = api("POST", f"/applications/{app['id']}/renew-secret"); looks("ann", "the application's secret renewed there", have["ann"][1])
SECRET = new.get("secret", SECRET); t = looks("ann", "with the new secret", have["ann"][1]) or have["ann"][1]
api("DELETE", f"/applications/{app['id']}"); looks("ann", "the application deleted", t)
print("done after", round(time.time() - t0), "s")
