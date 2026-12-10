"""Audit the current archive, including later user-provided additions."""
from pathlib import Path
import hashlib,json,re,subprocess
from PIL import Image
from verify_catalogue import verify
ROOT=Path(__file__).resolve().parents[1]
def audit():
    verify()
    data=json.loads((ROOT/'catalogue.json').read_text(encoding='utf-8'));assets={a['id']:a for a in data['assets']}
    original=json.loads(subprocess.check_output(['git','show','origin/main:catalogue.json'],cwd=ROOT,text=True,encoding='utf-8'))
    for a in original['assets']:
        assert assets[a['id']]==a,a['id']
        assert hashlib.sha256((ROOT/a['file']).read_bytes()).hexdigest()==a['sha256']
    assert {a['id'] for a in original['assets']}=={a['id'] for a in assets.values() if a.get('origin')=='source'}
    for a in assets.values():
        with Image.open(ROOT/a['file']) as im:
            assert not im.getexif(),a['id']
            assert not any(k.lower() in {'author','artist','comment','description','xmp','xml:com.adobe.xmp'} for k in im.info),a['id']
        assert set(a.get('derived_from',[]))<=assets.keys(),a['id']
    mapping=json.loads((ROOT/'.catalogue/asset-map.json').read_text())['assets']
    assert {a['pdf_number'] for a in mapping}==set(range(1,52))
    assert not {'P27','P33','P44','P46'}&assets.keys()
    # Historical scores apply only to matching recorded hashes.
    report=json.loads((ROOT/'reconstruction/quality-review/final.json').read_text())
    for row in report['assets']:assert row['sha256']==assets[row['id']]['sha256'],row['id']
    additions=json.loads((ROOT/'.catalogue/additions.json').read_text()).get('assets',[]) if (ROOT/'.catalogue/additions.json').exists() else []
    reviewed={r['id'] for r in report['assets']}
    for a in assets.values():
        if a.get('origin')=='reconstructed' and a['id'] not in reviewed:
            assert any(r['id']==a['id'] for r in additions)
            assert a.get('quality_review',{}).get('status')=='user-provided'
    identities=set(subprocess.check_output(['git','log','--format=%an <%ae>|%cn <%ce>'],cwd=ROOT,text=True).splitlines())
    assert identities=={'Artwork Archive <archive@example.invalid>|Artwork Archive <archive@example.invalid>'}
    result={'status':'passed','assets':len(assets),'sources':len(original['assets']),'derivatives':sum(a.get('origin')=='reconstructed' for a in assets.values()),'source_records_and_hashes':'match source branch','historical_review_hashes':'verified','subsequent_additions':'identified without inherited scores','image_metadata':'clean','author_identity':'anonymous'}
    print(json.dumps(result));return result
if __name__=='__main__':audit()
