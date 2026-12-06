import requests,re,json,sys,time,random
from bs4 import BeautifulSoup
H={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36","Accept-Language":"en-US,en;q=0.9"}
out={}
# jobs_raw.tsv: one LinkedIn job ID per line (tab-separated extra columns are ignored)
# Writes desc.json: {id: {"text": description, "criteria": {"Seniority level": ...}}} or {id: {"err": ...}}
ids=[l.split("\t")[0] for l in open("jobs_raw.tsv",encoding="utf-8") if l.strip()]
if len(sys.argv)>1: ids=ids[:int(sys.argv[1])]
def get(url,tries=4):
    for n in range(tries):
        try:
            r=requests.get(url,headers=H,timeout=20)
        except Exception as e:
            err=str(e)[:100]; time.sleep(3); continue
        if r.status_code in (429,999,503):  # rate limited: back off and retry
            err=f"status {r.status_code}"; time.sleep(8*(n+1)+random.random()*4); continue
        return r,None
    return None,err
for i in ids:
    for url in (f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{i}", f"https://www.linkedin.com/jobs/view/{i}/"):
        r,err=get(url)
        if r is not None and r.status_code==200:
            s=BeautifulSoup(r.text,"html.parser")
            d=s.select_one(".show-more-less-html__markup") or s.select_one(".description__text")
            if d:
                crit={}
                for c in s.select(".description__job-criteria-item"):
                    k=c.select_one(".description__job-criteria-subheader"); v=c.select_one(".description__job-criteria-text")
                    if k and v: crit[k.get_text(strip=True)]=v.get_text(" ",strip=True)
                out[i]={"text":d.get_text("\n",strip=True),"criteria":crit}; break
        out[i]={"err":err or f"status {r.status_code}"}
    time.sleep(1.5)
json.dump(out,open("desc.json","w"),ensure_ascii=False)
for k,v in out.items(): print(k, v.get("err") or len(v["text"]))
