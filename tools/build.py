"""Builds the static site from apps.json and src/privacy/*.md.
Run: python3 tools/build.py   (writes HTML next to the sources)"""
import html, json, re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
APPS = json.loads((ROOT / 'apps.json').read_text())
# Public contact address for privacy questions. Empty = point to the Google Play page.
CONTACT_EMAIL = (ROOT / 'contact.txt').read_text().strip() if (ROOT / 'contact.txt').exists() else ''
UPDATED_AR, UPDATED_EN = '25 ديسمبر 2026', '25 December 2026'
DEV = 'Bilal Apps'

CSS = """
:root{--g:#2F7A5C;--bg:#F6F9F7;--ink:#1b2620;--soft:#5b6a62;--card:#fff;--line:#DDE8E1}
@media (prefers-color-scheme:dark){:root{--bg:#121815;--ink:#e8efeb;--soft:#a9b7b0;--card:#1b231f;--line:#2b3832;--g:#6FB394}}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:17px/1.75 system-ui,-apple-system,"Segoe UI",Tahoma,"Noto Sans Arabic",sans-serif}
main{max-width:760px;margin:0 auto;padding:28px 18px 60px}
header.top{display:flex;align-items:center;gap:12px;margin-bottom:18px}
header.top .dot{width:42px;height:42px;border-radius:12px;background:var(--accent,var(--g));flex:none}
header.top b{font-size:1.15rem}header.top small{display:block;color:var(--soft);font-size:.85rem}
section.card{background:var(--card);border:1px solid var(--line);border-radius:18px;padding:6px 22px 18px;margin:16px 0}
h1{font-size:1.45rem;line-height:1.4;margin:18px 0 4px}h2{font-size:1.08rem;margin:22px 0 4px;color:var(--accent,var(--g))}
p,li{color:var(--ink)}.meta{color:var(--soft);font-size:.9rem;margin:0 0 6px}
a{color:var(--accent,var(--g))}code{background:var(--line);padding:1px 6px;border-radius:6px;font-size:.88em;direction:ltr;display:inline-block}
ul{padding-inline-start:22px}.apps{list-style:none;padding:0;display:grid;gap:10px}
.apps li a{display:flex;justify-content:space-between;gap:10px;background:var(--card);border:1px solid var(--line);border-radius:14px;padding:12px 16px;text-decoration:none;color:var(--ink)}
.apps li a span:last-child{color:var(--soft);font-size:.9rem;direction:ltr}
footer{color:var(--soft);font-size:.85rem;text-align:center;margin-top:30px}
.big{font-size:3rem;margin:10px 0 0}
"""

def page(title, body, accent=None, lang='ar'):
    style = f' style="--accent:{accent}"' if accent else ''
    d = 'rtl' if lang == 'ar' else 'ltr'
    return f"""<!doctype html>
<html lang="{lang}" dir="{d}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>{html.escape(title)}</title><meta name="robots" content="index,follow">
<style>{CSS}</style></head><body{style}><main>
{body}
<footer>{DEV} · <a href="/">التطبيقات / Apps</a></footer>
</main></body></html>
"""

def inline(t):
    t = html.escape(t, quote=False)
    t = re.sub(r'`([^`]+)`', r'<code>\1</code>', t)
    t = re.sub(r'\*\*([^*]+)\*\*', r'<strong>\1</strong>', t)
    t = re.sub(r'\[([^\]]+)\]\(([^)\s]+)\)', r'<a href="\2">\1</a>', t)
    return t

def md(text):
    out, para, inlist = [], [], False
    def flush():
        nonlocal para
        if para: out.append('<p>' + inline(' '.join(para)) + '</p>'); para = []
    for line in text.splitlines():
        s = line.strip()
        if s.startswith('## '):
            flush(); out.append('</ul>' if inlist else ''); inlist = False
            out.append('<h2>' + inline(s[3:]) + '</h2>')
        elif s.startswith('- '):
            flush()
            if not inlist: out.append('<ul>'); inlist = True
            out.append('<li>' + inline(s[2:]) + '</li>')
        elif not s:
            flush()
            if inlist: out.append('</ul>'); inlist = False
        else:
            if inlist: out.append('</ul>'); inlist = False
            para.append(s)
    flush()
    if inlist: out.append('</ul>')
    return '\n'.join(x for x in out if x)

def contact(lang):
    if CONTACT_EMAIL:
        e = html.escape(CONTACT_EMAIL)
        return (f'لأي سؤال عن الخصوصية أو لطلب حذف بياناتك، راسلنا على <a href="mailto:{e}">{e}</a>.' if lang == 'ar'
                else f'For privacy questions or data deletion requests, email <a href="mailto:{e}">{e}</a>.')
    return ('لأي سؤال عن الخصوصية، راسلنا على البريد الإلكتروني الموجود في صفحة التطبيق على Google Play.' if lang == 'ar'
            else "For privacy questions, email us at the address listed on the app's Google Play page.")

def policy(slug, ar, en, pkg, color, account):
    src = (ROOT / 'src/privacy' / f'{slug}.md').read_text()
    ar_part, en_part = src.split('\n---\n', 1)
    def body(part, lang):
        lines = part.strip().splitlines()
        # drop the title and the "last updated" line; we write our own
        lines = [l for l in lines if not l.startswith('# ') and not l.startswith('آخر تحديث') and not l.startswith('Last updated')]
        txt = '\n'.join(lines)
        # replace the contact section with the current contact text
        txt = re.sub(r'(## (التواصل|Contact)\n)[^\n]*', lambda m: m.group(1) + '@@CONTACT@@', txt)
        h = md(txt).replace('<p>@@CONTACT@@</p>', '<p>' + contact(lang) + '</p>')
        return h
    head = f'<header class="top"><div class="dot"></div><div><b>{html.escape(ar)}</b><small>{html.escape(en)} · {DEV}</small></div></header>'
    arh = (f'<section class="card" dir="rtl" lang="ar"><h1>سياسة الخصوصية: {html.escape(ar)}</h1>'
           f'<p class="meta">آخر تحديث: {UPDATED_AR} · المطوّر: {DEV} · معرّف التطبيق: <code>{pkg}</code></p>{body(ar_part,"ar")}</section>')
    enh = (f'<section class="card" dir="ltr" lang="en"><h1>Privacy Policy: {html.escape(en)}</h1>'
           f'<p class="meta">Last updated: {UPDATED_EN} · Developer: {DEV} · App ID: <code>{pkg}</code></p>{body(en_part,"en")}</section>')
    return page(f'سياسة الخصوصية - {ar} | Privacy Policy - {en}', head + arh + enh, color)

def main():
    (ROOT / 'privacy').mkdir(exist_ok=True)
    items = []
    for slug, ar, en, pkg, color, account in APPS:
        (ROOT / 'privacy' / f'{slug}.html').write_text(policy(slug, ar, en, pkg, color, account))
        items.append(f'<li><a href="/privacy/{slug}.html"><span>{html.escape(ar)}</span><span>{html.escape(en)}</span></a></li>')
    idx = (f'<header class="top"><div class="dot"></div><div><b>{DEV}</b><small>تطبيقات أندرويد بسيطة ومفيدة · Simple, useful Android apps</small></div></header>'
           '<h1>سياسات الخصوصية · Privacy policies</h1><p class="meta">اختر التطبيق لقراءة سياسة خصوصيته. · Pick an app to read its privacy policy.</p>'
           f'<ul class="apps">{"".join(items)}</ul>'
           '<p><a href="/delete-account.html">حذف الحساب في كنّاش وصيانة السيارة · Account deletion (Kunnash, Car Care)</a></p>')
    (ROOT / 'index.html').write_text(page(f'{DEV} - سياسات الخصوصية', idx))
    mail = (f'<a href="mailto:{html.escape(CONTACT_EMAIL)}?subject=Delete%20my%20account">{html.escape(CONTACT_EMAIL)}</a>'
            if CONTACT_EMAIL else None)
    ar_mail = (f'<li>أو راسلنا من نفس الإيميل الذي سجّلت به على {mail} بعنوان «احذف حسابي»، ونحذفه خلال 7 أيام.</li>' if mail
               else '<li>أو راسلنا من نفس الإيميل الذي سجّلت به على البريد الموجود في صفحة التطبيق على Google Play، بعنوان «احذف حسابي»، ونحذفه خلال 7 أيام.</li>')
    en_mail = (f'<li>Or email {mail} from the address you signed up with, subject "Delete my account". We delete it within 7 days.</li>' if mail
               else '<li>Or email the address listed on the app\'s Google Play page from the address you signed up with, subject "Delete my account". We delete it within 7 days.</li>')
    dele = ('<header class="top"><div class="dot"></div><div><b>حذف الحساب · Account deletion</b><small>كنّاش (Kunnash) · صيانة السيارة (Car Care) · ' + DEV + '</small></div></header>'
            '<section class="card" dir="rtl" lang="ar"><h1>كيف تحذف حسابك وبياناتك</h1>'
            '<p>الحساب اختياري في تطبيقي <strong>كنّاش</strong> و<strong>صيانة السيارة</strong> من ' + DEV + '، ويُستعمل فقط لحفظ نسخة من بياناتك.</p>'
            '<h2>طريقة الحذف</h2><ul>'
            '<li><strong>كنّاش:</strong> افتح التطبيق ← أيقونة الحساب في الأعلى ← حسابي ← حذف الحساب.</li>'
            '<li><strong>صيانة السيارة:</strong> افتح التطبيق ← أيقونة الحساب في الأعلى ← حذف الحساب.</li>'
            + ar_mail + '</ul>'
            '<h2>ما الذي يُحذف</h2><ul><li>إيميلك وحسابك.</li><li>كل النسخ الاحتياطية لبياناتك على خوادمنا (Supabase).</li></ul>'
            '<p>يُحذف كل ذلك نهائيًا فور الحذف من التطبيق، ولا نحتفظ بأي نسخة. البيانات المحفوظة على هاتفك تبقى حتى تحذف التطبيق أو تمسح بياناته.</p></section>'
            '<section class="card" dir="ltr" lang="en"><h1>How to delete your account and data</h1>'
            '<p>Accounts are optional in <strong>Kunnash</strong> and <strong>Car Care</strong> by ' + DEV + ', and are used only to keep a backup of your data.</p>'
            '<h2>How to delete</h2><ul>'
            '<li><strong>Kunnash:</strong> open the app → account icon at the top → My account → Delete account.</li>'
            '<li><strong>Car Care:</strong> open the app → account icon at the top → Delete account.</li>'
            + en_mail + '</ul>'
            '<h2>What is deleted</h2><ul><li>Your email and account.</li><li>All backups of your data on our servers (Supabase).</li></ul>'
            '<p>Everything is deleted permanently right away when you delete from the app; we keep no copy. Data stored on your phone stays until you uninstall the app or clear its data.</p></section>')
    (ROOT / 'delete-account.html').write_text(page('حذف الحساب | Account deletion', dele))
    conf = ('<section class="card" style="text-align:center"><p class="big">✅</p><h1>تم تأكيد إيميلك</h1>'
            '<p>ارجع الآن إلى التطبيق واضغط «أكّدت إيميلي» لتسجيل الدخول.</p><hr style="border:0;border-top:1px solid var(--line)">'
            '<h1 dir="ltr">Your email is confirmed</h1><p dir="ltr">Go back to the app and tap "I confirmed" to sign in.</p></section>')
    (ROOT / 'confirmed.html').write_text(page('تم تأكيد إيميلك | Email confirmed', conf))
    (ROOT / '404.html').write_text(page('404', '<h1>الصفحة غير موجودة · Page not found</h1><p><a href="/">الرجوع · Back</a></p>'))
    (ROOT / '.nojekyll').write_text('')

main()
