"""fetch_kit.py <public Drive folder id> <outdir> : list a link-shared Drive folder recursively and download every file."""
import html, json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
def ls(i):
    t = subprocess.run(['curl', '-sSL', '-m', '60', f'https://drive.google.com/embeddedfolderview?id={i}#list'], capture_output=True, text=True).stdout
    return [(m[1], m[2], html.unescape(m[3]).replace('/', '_')) for m in re.finditer(r'<div class="flip-entry" id="entry-([^"]+)".*?<a href="([^"]+)".*?flip-entry-title">(.*?)</div>', t, re.S)]
def walk(i, p=''):
    for j, href, name in ls(i):
        if name in ('.', '..'): continue
        if '/folders/' in href: yield from walk(j, p+name+'/')
        else: yield j, p+name
def get(x):
    i, p = x; d = os.path.join(sys.argv[2], p); os.makedirs(os.path.dirname(d), exist_ok=True)
    r = subprocess.run(['curl', '-sSL', '-m', '540', '-o', d, '-w', '%{http_code} %{size_download}', f'https://drive.usercontent.google.com/download?id={i}&export=download&confirm=t'], capture_output=True, text=True); return p, r.stdout
if __name__ == '__main__':
    with ThreadPoolExecutor(6) as ex:
        for r in ex.map(get, list(walk(sys.argv[1]))): print(*r)
