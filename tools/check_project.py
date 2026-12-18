from pathlib import Path
import re,xml.etree.ElementTree as ET,json
root=Path(__file__).resolve().parents[1]; res=root/'Android/app/src/main/res'; ids=set(); layouts=set(); symbols={}; errors=[]; ns='{http://schemas.android.com/apk/res/android}'
for folder in res.iterdir():
    if folder.is_dir() and folder.name != 'values':
        kind=folder.name.split('-')[0]
        symbols.setdefault(kind,set()).update(p.stem for p in folder.iterdir() if p.is_file())
for p in res.rglob('*.xml'):
    tree=ET.parse(p).getroot(); kind=p.parent.name
    if kind=='layout': layouts.add(p.stem)
    if kind=='values':
        for n in tree:
            if n.get('name'): symbols.setdefault(n.tag,set()).add(n.get('name'))
    else: symbols.setdefault(kind,set()).add(p.stem)
    found=[e.get(ns+'id') for e in tree.iter() if e.get(ns+'id')]; ids.update(x.split('/')[-1] for x in found if x.startswith('@+id/'))
    if len(found)!=len(set(found)): errors.append(f'Duplicate ID: {p}')
for p in res.rglob('*.xml'):
    for kind,name in re.findall(r'@(color|drawable|string|layout|style|dimen|id)/(\w+)',p.read_text(encoding='utf-8')):
        if name not in (ids if kind=='id' else symbols.get(kind,set())): errors.append(f'Missing {kind}/{name} in {p.name}')
for p in (root/'Android/app/src/main/java').rglob('*.kt'):
    text=p.read_text(encoding='utf-8'); missing=set(re.findall(r'(?<!android\.)R\.id\.(\w+)',text))-ids; missing_layout=set(re.findall(r'(?<!android\.)R\.layout\.(\w+)',text))-layouts
    if missing or missing_layout: errors.append(f'{p}: {missing}, {missing_layout}')
print(json.dumps({'layouts':len(layouts),'unique_ids':len(ids),'errors':errors},ensure_ascii=False,indent=2)); assert not errors
