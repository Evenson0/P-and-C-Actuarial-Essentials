"""Run against the rendered book on the GitHub Ubuntu runner."""
import pathlib, re, subprocess, tempfile, shutil

chrome = shutil.which("google-chrome") or shutil.which("chromium")
assert chrome, "Chrome required"
checks = """
<script>
window.addEventListener('load',()=>{
const tasks = [...document.querySelectorAll('.practice')];
function check(value, label) { if(!value) throw Error(label) }
for(const x of tasks){
 const k=x.dataset.key,f=x.querySelector('form'),s=x.querySelector('summary'),a=f.querySelector('input');
 check(!s.parentNode.open && s.textContent.trim()==='Show solution','hidden');
 if(a.type==='text')a.value='999999';else f.querySelectorAll('input')[k==='A'?1:0].click();
 f.requestSubmit();
 check(x.dataset.state==='fail' && !s.parentNode.open,'incorrect '+k);
 const red=getComputedStyle(f.querySelector('output')).color;
 f.reset();
 if(a.type==='text')a.value=k.replace('.',',');else for(let l of k) f.querySelector('[value="'+l+'"]').click();
 f.requestSubmit();
 check(x.dataset.state==='pass' && !s.parentNode.open,'correct '+k);
 check(red!==getComputedStyle(f.querySelector('output')).color,'colors');
 s.click();check(s.parentNode.open && s.parentNode.textContent.trim().length>16,'solution');
 f.reset();check(!s.parentNode.open && !x.dataset.state,'reset');
}
const lab=document.querySelector('#losslab');
if(lab){
 check(lab.querySelector('output').value.includes('1,800,000'),'initial loss');
 lab.querySelector('input').value=20000;lab.oninput();
 check(lab.querySelector('output').value.includes('3,600,000'),'double exposure')
}
document.body.setAttribute('data-passed',tasks.length);
})
</script>
"""
total = 0
with tempfile.TemporaryDirectory() as tmp:
    for page in sorted(pathlib.Path('_book').glob('0[1-6]-*.html')):
        html = page.read_text()
        # Test the actual rendered markup and inline scripts without remote dependencies.
        html = re.sub(r'<script[^>]* src=[^>]*>.*?</script>', '', html, flags=re.S)
        target = pathlib.Path(tmp) / page.name
        target.write_text(html.replace('</body>', checks + '</body>'))
        result = subprocess.run([chrome,'--headless','--no-sandbox','--disable-gpu','--disable-dev-shm-usage','--user-data-dir='+tmp+'/profile','--dump-dom',target.as_uri()],capture_output=True,text=True,timeout=45,check=True)
        matched = re.search(r'<body[^>]*data-passed="(\d+)"',result.stdout)
        if not matched or not int(matched[1]):
            print(result.stderr[-1200:])
            raise RuntimeError(page.name)
        total += int(matched[1])
        print(page.name, matched[1], 'passed')
assert total >= 27, total
