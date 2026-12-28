"""Merge sourced outfit photographs and rebuild their gallery entry points."""
import html
import json
import re
from pathlib import Path

SITE=Path(__file__).resolve().parents[1]/'tights-guide'
H=lambda value:html.escape(str(value),quote=True)

def main():
    registry=json.loads((SITE/'data/style-photos.json').read_text(encoding='utf-8'))
    photos=registry['items'];ids=set();new=[]
    for p in photos:
        ident=p['id']
        if not re.fullmatch(r'style-[a-z0-9-]+',ident) or ident in ids:raise ValueError('Invalid or duplicate style ID')
        ids.add(ident)
        for key in ('src','thumb'):
            if not re.fullmatch(r'assets/style/[a-z0-9-]+\.webp',p[key]) or not (SITE/p[key]).is_file():raise ValueError('Missing style image')
        if p.get('denVerified') and (type(p.get('den')) is not int or not 1<=p['den']<=200 or not p.get('model')):raise ValueError('Missing density evidence')
        new.append(dict(id=ident,image=p['src'],thumbnail=p['thumb'],title=p['title'],category=p['category'],
            tags=p['tags'],author=p['credit'],source=p['source'],origin='publisher',
            license='Фотография из указанной публикации; права принадлежат её автору.',licenseUrl=p['source'],
            width=p['width'],height=p['height'],alt=p['alt'],caption=p['caption'],
            den=p.get('den'),denVerified=p['denVerified'],brand=p.get('brand',''),model=p.get('model',''),
            srcset=f"{p['thumb']} {p.get('thumbWidth',min(480,p['width'],int(p['width']*650/p['height'])))}w, {p['src']} {p['width']}w"))
    path=SITE/'data/editorial-media.json';old=json.loads(path.read_text(encoding='utf-8'))
    # The daily image job may already have built a complete responsive set.
    # Keep it when the registered original is unchanged and every file still exists.
    previous = {p['id']: p for p in old}
    for entry in new:
        prior = previous.get(entry['id'], {})
        variants = prior.get('responsive') or []
        if not variants or any(entry[key] != prior.get(key) for key in ('image','width','height','source')):
            continue
        if all(v.get('src') == f"assets/responsive/{entry['id']}-{v.get('width')}.webp"
               and type(v.get('width')) is int and (SITE/v['src']).is_file() for v in variants):
            entry['responsive'] = variants
            entry['srcset'] = ', '.join(f"{v['src']} {v['width']}w" for v in variants)
    merged=new+[p for p in old if not p['id'].startswith('style-')]
    series = Path(__file__).parent / "series"
    translated = json.loads((series/"gallery-ru.json").read_text("utf-8"))
    outfits = {i["image"]:i["slug"] for i in json.loads((series/"looks.json").read_text("utf-8"))}
    for p in merged:
        p.pop("outfitSlug", None)
        if p["id"] in outfits:
            p["outfitSlug"] = outfits[p["id"]]
        if p.get("origin") != "feed":
            continue
        caption = translated.get(p["id"])
        if caption and caption["hash"] == p.get("contentHash"):
            p.update(title=caption["title"],caption=caption["caption"],alt=caption["caption"])
        elif not re.search(r'[А-Яа-яЁё]',p.get('title','')):
            p.update(title=f"Съёмка {p['author']}",alt=f"Фотография из коллекции {p['author']}",
                     caption="Из журнала марки. Дата и оригинал указаны в источнике.")
    # Start with outfit photographs. Catalogue-only views remain available by density.
    order = dict.fromkeys(outfits, 0)
    merged.sort(key=lambda p: order.get(p["id"], 2 if p.get("denVerified") else 1))
    path.write_text(json.dumps(merged,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (SITE/'data/photos.js').write_text('window.PHOTO_DATA='+json.dumps([p for p in merged if p['category'] not in ('business','archive')],ensure_ascii=False)+';\n',encoding='utf-8')

    def card(p):
        label=f"{p['den']} DEN · {p['brand']}" if p.get('denVerified') else p['sourceLabel']
        return f'''<figure><a href="lookbook.html#photo-{H(p['id'])}" aria-label="Открыть: {H(p['title'])}"><img src="{H(p['src'])}" srcset="{H(p['thumb'])} {p['thumbWidth']}w, {H(p['src'])} {p['width']}w" sizes="(max-width: 620px) 90vw, 32vw" alt="{H(p['alt'])}" width="{p['width']}" height="{p['height']}" loading="lazy"></a><figcaption><strong>{H(p['title'])}</strong><span>{H(label)}</span></figcaption></figure>'''
    byid={p['id']:p for p in photos}
    outfit_ids=['style-better-sneakers','style-nylo-knit','outfit-men-white','style-nylo-white-shirt']
    for p in merged:
        if p['id'] in outfit_ids and p['id'] not in byid:
            byid[p['id']] = dict(p,src=p['image'],thumb=p['image'],thumbWidth=p['width'],sourceLabel=p['author'])
    couple_ids=['style-couple-city']
    byid["adrian-weekend"]=dict(next(p for p in merged if p["id"]=="adrian-weekend"))
    duo=byid["adrian-weekend"]
    duo.update(src=duo["image"],thumb=duo["image"],thumbWidth=duo["width"],sourceLabel=duo["author"])
    couple_ids.append("adrian-weekend")
    section='''<!-- tonko-style-photos --><section class="portal-container style-collection" id="men-photo-collection"><p class="portal-eyebrow">Мужские образы</p><h2>Шорты, трикотаж и рубашки</h2><p class="style-intro">Шорты, пиджак, привычная обувь — колготки становятся частью комплекта. Смотрите фотографии целиком и сохраняйте понравившиеся сочетания.</p><div class="style-photo-grid">'''+''.join(card(byid[i]) for i in outfit_ids)+'''</div><a class="experience-text-link" href="lookbook.html?filter=men">Все мужские фотографии →</a><div class="style-density"><div><p class="portal-eyebrow">Плотность указана брендом</p><h3>10, 20 и 40 DEN</h3><p>Три примера из каталогов NYLO и Glamory. Сравните прозрачность на голени и линию мыска. Полный кадр и источник открываются по нажатию.</p><a class="experience-text-link" href="lookbook.html?filter=men-sheer">Рассмотреть модели до 40 DEN →</a></div><div class="style-density-images">'''+''.join(card(byid[i]) for i in ['style-nylo10-black','style-glamory-classic20-black','style-glamory-support40-black'])+'''</div></div><h3>Вдвоём</h3><p class="style-intro">Городская прогулка и архивная съёмка бренда. Близкие оттенки или общий рисунок связывают два образа.</p><div class="style-photo-grid style-couple-grid">'''+''.join(card(byid[i]) for i in couple_ids)+'''</div><a class="experience-text-link" href="lookbook.html?filter=couple">Парные образы в галерее →</a></section><!-- /tonko-style-photos -->'''
    path=SITE/'men.html';text=path.read_text(encoding='utf-8')
    text=re.sub(r'<!-- tonko-style-photos -->.*?<!-- /tonko-style-photos -->','',text,flags=re.S)
    anchor='<!-- experience-related -->'
    if anchor not in text:anchor='</main>'
    text=text.replace(anchor,section+anchor,1)
    if 'href="style-photos.css' not in text:text=text.replace('</head>','<link rel="stylesheet" href="style-photos.css?v=14"></head>')
    path.write_text(text,encoding='utf-8')
    path=SITE/'lookbook.html';text=path.read_text(encoding='utf-8')
    for value,label in [('men-sheer','Мужские ≤40 DEN'),('couple','Вдвоём')]:
        if f'data-gallery-filter="{value}"' not in text:
            text=re.sub(r'(<button[^>]*data-gallery-filter="men"[^>]*>.*?</button>)',lambda m:m[1]+f'<button data-gallery-filter="{value}" aria-pressed="false">{label}</button>',text,count=1)
    path.write_text(text,encoding='utf-8')
    for path in SITE.glob('*.html'):
        text=path.read_text(encoding='utf-8');text=re.sub(r'editorial\.js(?:\?v=[^"\s]+)?','editorial.js?v=20261227-01',text)
        path.write_text(text,encoding='utf-8')
    print(f'Style gallery: {len(photos)} new photographs; total {len(merged)} media records')

if __name__=='__main__':main()
