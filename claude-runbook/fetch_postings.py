import requests,re,json,sys,time
from bs4 import BeautifulSoup
H={"User-Agent":"Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120 Safari/537.36","Accept-Language":"en-US,en;q=0.9"}
out={}
# jobs_raw.tsv: one LinkedIn job ID per line (tab-separated extra columns are ignored)
ids=[l.split("\t")[0] for l in open("jobs_raw.tsv",encoding="utf-8") if l.strip()]
if len(sys.argv)>1: ids=ids[:int(sys.argv[1])]
for i in ids:
    for url in (f"https://www.linkedin.com/jobs-guest/jobs/api/jobPosting/{i}", f"https://www.linkedin.com/jobs/view/{i}/"):
        try:
            r=requests.get(url,headers=H,timeout=20)
        except Exception as e:
            out[i]={"err":str(e)[:100]}; continue
        if r.status_code==200:
            s=BeautifulSoup(r.text,"html.parser")
            d=s.select_one(".show-more-less-html__markup") or s.select_one(".description__text")
            if d:
                out[i]={"text":d.get_text("\n",strip=True)}; break
        out[i]={"err":f"status {r.status_code}"}
    time.sleep(1.5)
json.dump(out,open("desc.json","w"),ensure_ascii=False)
for k,v in out.items(): print(k, v.get("err") or len(v["text"]))
