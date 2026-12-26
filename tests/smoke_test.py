import os, sys, time, json, hmac, hashlib, redis, fakeredis
os.environ.update(DATABASE_URL="sqlite:////tmp/smoke.db", ENABLE_EVAL="1")
os.environ.pop("GROQ_API_KEY", None)
F=fakeredis.FakeRedis(decode_responses=True); redis.from_url=lambda *a,**k:F
sys.path.insert(0,os.getcwd())
from app import create_app
import app.tasks.dispatch as tasks
import threading
def run(i): x=threading.Thread(target=tasks.dispatch,args=(i,)); x.start(); x.join()
tasks.dispatch.delay=run; tasks.dispatch.apply_async=lambda *a,**k:None
c=create_app().test_client(); H=lambda u:{"Authorization":"Bearer "+u["token"]}
def t(name,r,code): assert r.status_code==code,(name,r.data); print("OK " if r.status_code==code else "FAIL", name, r.status_code, "" if r.status_code==code else r.data[:200]); return r
a=t("actors",c.post("/api/eval/actors",json={"riders":1,"restaurants":1,"customers":1,"near":{"lat":19.07,"lng":72.87},"rider_capacity":2}),201).json
rd,rs,cu=a["riders"][0],a["restaurants"][0],a["customers"][0]
b={"restaurant_id":rs["id"],"items":[{"name":"x","qty":2,"price":50}]}
o=t("order",c.post("/api/orders",json=b,headers=H(cu)|{"Idempotency-Key":"k"}),201).json; u=f"/api/orders/{o['id']}"
t("idempotent",c.post("/api/orders",json=b,headers=H(cu)|{"Idempotency-Key":"k"}),200)
t("unpaid accept",c.post(u+"/status",json={"status":"ACCEPTED"},headers=H(rs)),409)
raw=json.dumps({"id":"e1","type":"payment.succeeded","data":{"order_id":o["id"],"amount":o["total"]}}); ts=str(int(time.time()))
sig=hmac.new(b"whsec_aiopen_r2_test",f"{ts}.{raw}".encode(),hashlib.sha256).hexdigest()
w=lambda s:c.post("/api/payments/webhook",data=raw,content_type="application/json",headers={"X-Signature":f"t={ts},v1={s}"})
t("forged",w("00"),401); t("webhook",w(sig),200); t("replay",w(sig),409)
t("ping",c.post(f"/api/riders/{rd['id']}/location",json={"lat":19.071,"lng":72.871},headers=H(rd)),204)
for s in ("ACCEPTED","READY"): t(s,c.post(u+"/status",json={"status":s},headers=H(rs)),200)
of=t("offers",c.get(f"/api/riders/{rd['id']}/offers",headers=H(rd)),200).json["offers"]
url=f"/api/riders/{rd['id']}/offers/{of[0]['offer_id']}/accept"
t("accept",c.post(url,headers=H(rd)),200); t("double accept",c.post(url,headers=H(rd)),409)
t("get",c.get(u,headers=H(cu)),200)
r=c.get(u+"/track",headers=H(cu),buffered=False); print("track",r.status_code,next(iter(r.response))[:80]); r.close()
for s in ("PICKED_UP","DELIVERED"): t(s,c.post(u+"/status",json={"status":s},headers=H(rd)),200)
t("support",c.post("/api/support/ask",json={"order_id":o["id"],"question":"where is my order?"},headers=H(cu)),200)
t("docs",c.get("/docs"),200); t("openapi",c.get("/openapi.json"),200)
