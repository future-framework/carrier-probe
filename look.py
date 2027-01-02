# What a real GitLab says while people sign in with it: everybody in it is made up here.
import base64, hashlib, html, http.cookiejar, json, re, secrets, subprocess, time, urllib.error, urllib.parse, urllib.request
AT = "http://127.0.0.1:8929"; PW = "Kx9-wander-plume-204"; TOKEN = "glpat-made-up-for-this-look"
def sh(*a): 
    o = subprocess.run(a, capture_output=True, text=True); print("$", " ".join(a)[:160], "->", o.returncode, (o.stdout + o.stderr)[-900:].strip()); return o
t0 = time.time()
sh("docker", "run", "-d", "--name", "gl", "-p", "127.0.0.1:8929:8929", "--shm-size", "256m", "-e",
   "GITLAB_OMNIBUS_CONFIG=external_url '" + AT + "'; gitlab_rails['initial_root_password'] = '" + PW + "'; prometheus_monitoring['enable'] = false; puma['worker_processes'] = 2; sidekiq['concurrency'] = 5; gitlab_kas['enable'] = false; registry['enable'] = false;",
   "gitlab/gitlab-ce:19.7.0-ce.0")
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
def api(method, path, body=None):
    s, h, b = ask(method, "/api/v4" + path, body, {"private-token": TOKEN}); print(method, path, s, b[:260]); return json.loads(b) if b.strip()[:1] in "[{" and b.strip() else {}
ver = api("GET", "/version")
users = {n: api("POST", "/users", {"username": n, "name": n.title() + " Vale", "email": n + "@acme.test", "password": PW, "skip_confirmation": True}) for n in ("ann", "ben", "cyd")}
g = api("POST", "/groups", {"name": "Acme", "path": "acme", "visibility": "private"})
sub = api("POST", "/groups", {"name": "Platform", "path": "platform", "visibility": "private", "parent_id": g.get("id")})
for n, lvl in (("ann", 50), ("ben", 30)): api("POST", f"/groups/{g['id']}/members", {"user_id": users[n]["id"], "access_level": lvl})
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
    print("AUTHORIZE", n, s, h.get("Location"), len(page))
    to = h.get("Location")
    if not to:
        forms = re.findall(r"(?s)<form.*?</form>", page)
        print("CONSENT FORMS", len(forms), [f[:1500] for f in forms][:3])
        print("CONSENT WORDS", re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", re.sub(r"(?s)<(script|style).*?</\1>", " ", page)))[:900])
        s, h, b = ask("POST", "/oauth/authorize", op=op, form={"authenticity_token": meta(page), **q})
        to = h.get("Location"); print("AGREED", s, to, b[:300])
    code = urllib.parse.parse_qs(urllib.parse.urlparse(to or "").query).get("code", [""])[0]
    bad = token({"client_id": ID, "client_secret": SECRET, "grant_type": "authorization_code", "code": code, "redirect_uri": BACK, "code_verifier": "x" * 50})
    print("TOKEN with another verifier", bad[0], bad[2][:300])
    s, h, b = token({"client_id": ID, "client_secret": SECRET, "grant_type": "authorization_code", "code": code, "redirect_uri": BACK, "code_verifier": v})
    print("TOKEN", n, s, re.sub(r'"(access_token|refresh_token|id_token)":"[^"]{6}[^"]*"', r'"\1":"…"', b)[:500])
    return json.loads(b) if s == 200 else {}
def whose(n, t):
    s, h, b = ask("GET", "/oauth/userinfo", head={"authorization": "Bearer " + t.get("access_token", "")}); print("USERINFO", n, s, b[:900]); return b
def renews(n, t):
    s, h, b = token({"client_id": ID, "client_secret": SECRET, "grant_type": "refresh_token", "refresh_token": t.get("refresh_token", ""), "redirect_uri": BACK})
    print("RENEWS", n, s, re.sub(r'"(access_token|refresh_token|id_token)":"[^"]{6}[^"]*"', r'"\1":"…"', b)[:400]); return json.loads(b) if s == 200 else {}
have = {}
for n in ("ann", "ben", "cyd"):
    op = browser(n); have[n] = (op, signs_in(n, op)); whose(n, have[n][1])
op, t = have["ann"]; print("again, asked nothing:"); t2 = signs_in("ann", op); whose("ann", t2)
t3 = renews("ann", t2); whose("ann", t3); print("the same renewal twice:"); renews("ann", t2)
api("DELETE", f"/groups/{g['id']}/members/{users['ben']['id']}"); b2 = renews("ben", have["ben"][1]); whose("ben", b2)
api("POST", f"/users/{users['cyd']['id']}/block"); c2 = renews("cyd", have["cyd"][1]); whose("cyd", c2 or have["cyd"][1]); print("cyd signs in again:"); signs_in("cyd", browser("cyd"))
api("PUT", f"/groups/{g['id']}", {"path": "acme-two", "name": "Acme Two"}); a4 = renews("ann", t3); whose("ann", a4)
api("DELETE", f"/users/{users['ben']['id']}?hard_delete=true"); time.sleep(8); b3 = renews("ben", b2); whose("ben", b3 or b2)
print("done after", round(time.time() - t0), "s")
