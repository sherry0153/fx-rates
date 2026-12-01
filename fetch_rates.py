import os, json, smtplib, urllib.request, datetime, html
from decimal import Decimal, ROUND_HALF_UP
from email.mime.text import MIMEText
from email.header import Header
from zoneinfo import ZoneInfo

URL = os.environ["RATE_URL"]
MAIL_TO = os.environ.get("MAIL_TO", "sherry.tsai@kdanmobile.com")
PAGE_URL = os.environ.get("PAGE_URL", "")
# 信件中只列這些幣別（與公司系統相同）
MAIL_CODES = ["CNY", "EUR", "GBP", "HKD", "JPY", "TWD", "SGD", "THB", "USD"]
NAMES = {"ARS":"阿根廷披索","AUD":"澳元","BRL":"巴西里爾","CAD":"加元","CHF":"瑞士法郎","CLP":"智利比索",
 "CNY":"人民幣","DKK":"丹麥克郎","EUR":"歐元","GBP":"英鎊","HKD":"港幣","IDR":"印尼盾","ILS":"以色列新謝克爾",
 "INR":"印度盧比","JPY":"日幣","KRW":"韓元","MYR":"馬來西亞令吉","NOK":"挪威克郎","NZD":"紐西蘭幣",
 "PEN":"秘魯索爾","PHP":"菲律賓披索","PLN":"波蘭茲羅提","SEK":"瑞典克朗","SGD":"新加坡幣","THB":"泰銖",
 "TWD":"台幣","USD":"美金","VND":"越南盾","ZAR":"南非幣"}

req = urllib.request.Request(URL, headers={"User-Agent": "Mozilla/5.0"})
data = json.loads(urllib.request.urlopen(req, timeout=60).read().decode("utf-8-sig"))

rows = []
for it in data["items"]:
    b, s = Decimal(it["buyValue"]), Decimal(it["sellValue"])
    avg = ((b + s) / 2).quantize(Decimal("0.000001"), rounding=ROUND_HALF_UP)
    rows.append((it["code"], NAMES.get(it["code"], ""), b, s, avg))

fmt = lambda d: f"{d[:4]}/{d[4:6]}/{d[6:]}"
period = f"{fmt(data['start'])} ~ {fmt(data['end'])}"
today = datetime.datetime.now(ZoneInfo("Asia/Taipei")).date()
warn = ""
if data["start"] != today.strftime("%Y%m01"):
    warn = f"⚠️ 注意：海關目前提供的是 {period}，不是本月 1-10 日，可能尚未更新，請勿直接回填。"

def table(rs, with_bs=True):
    h = "<tr><th>幣別代號</th><th>幣別名稱</th>" + ("<th>買進</th><th>賣出</th>" if with_bs else "") + "<th>匯率（買賣平均）</th></tr>"
    body = ""
    for c, n, b, s, a in rs:
        body += f"<tr><td>{c}</td><td>{n}</td>" + (f"<td>{b.normalize():f}</td><td>{s.normalize():f}</td>" if with_bs else "") + f"<td><b>{a}</b></td></tr>"
    return f"<table>{h}{body}</table>"

css = ("body{font-family:-apple-system,'Noto Sans TC',sans-serif;max-width:760px;margin:24px auto;padding:0 16px}"
       "table{border-collapse:collapse;width:100%}th,td{border:1px solid #ccc;padding:6px 10px;text-align:right}"
       "th:nth-child(-n+2),td:nth-child(-n+2){text-align:left}th{background:#eef2f7}.w{background:#fff3cd;padding:10px;border-radius:6px}")
updated = datetime.datetime.now(ZoneInfo("Asia/Taipei")).strftime("%Y/%m/%d %H:%M")
w = f'<p class="w">{warn}</p>' if warn else ""

page = (f"<!doctype html><html lang='zh-TW'><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>GC331 報關匯率 {period}</title><style>{css}</style>"
        f"<h2>GC331 每旬報關適用外幣匯率</h2><p>期間：{period}｜更新：{updated}（台灣時間）<br>匯率 = (買進 + 賣出) ÷ 2</p>{w}{table(rows)}")
os.makedirs("docs", exist_ok=True)
open("docs/index.html", "w", encoding="utf-8").write(page)

mail_rows = [r for r in rows if r[0] in MAIL_CODES]
mail_rows.sort(key=lambda r: MAIL_CODES.index(r[0]))
link = f"<p>全部幣別：<a href='{PAGE_URL}'>{PAGE_URL}</a></p>" if PAGE_URL else ""
body = (f"<style>{css}</style><h3>GC331 報關匯率 {period}</h3><p>匯率 = (買進 + 賣出) ÷ 2</p>{w}"
        f"{table(mail_rows, with_bs=False)}{link}")
msg = MIMEText(body, "html", "utf-8")
msg["Subject"] = Header(f"【匯率通知】{today.year}/{today.month:02d} 月 1-10 日報關匯率" + ("（尚未更新！）" if warn else ""), "utf-8")
msg["From"] = os.environ["SMTP_USER"]
msg["To"] = MAIL_TO
with smtplib.SMTP_SSL(os.environ.get("SMTP_HOST", "smtp.gmail.com"), 465) as s:
    s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASS"])
    s.send_message(msg)
print("done", period)
