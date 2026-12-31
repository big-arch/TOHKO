// One eligibility rule for the passport link and the additional outfit picker.
(() => {
  'use strict';
  const supported = new Set(['колготки', 'чулки', 'легинсы', 'велосипедки']);
  const children = /детск|девоч|мальч|подростк|detski|detsko|(?:^|[\s/_-])(?:kids?|junior|child(?:ren)?|girls?|boys?|baby)(?:$|[\s/_-])/iu;
  function normalize(r, src) {
    if (!r || !/^[a-z0-9][a-z0-9_-]{1,120}$/i.test(r.id || '') || !r.title ||
        !supported.has(r.productKind) || r.gender === 'kids' || r.origin === 'archive' ||
        /^archive-/.test(r.id) || r.imageNeedsReview) return null;
    if (children.test(r.title) || (r.categories || []).some(c => children.test(c.name + ' ' + c.url))) return null;
    if (r.productKind === 'чулки' && !String(r.source).includes('/chulki-pod-poyas/')) return null;
    const image = src(r.image);
    if (!image) return null;
    return {id:r.id, title:r.title, brand:r.brand || '', kind:r.productKind, gender:r.gender,
      den:Number.isFinite(r.den) && r.den > 0 ? r.den : null, image, thumbnail:src(r.thumbnail) || image};
  }
  const permitted = (cut, kind) => {
    if (cut === 'belt') return kind === 'чулки';
    if (cut === 'garter') return kind === 'колготки' || kind === 'чулки';
    return supported.has(kind);
  };
  const label = {колготки:'Колготки', чулки:'Чулки под пояс', легинсы:'Легинсы', велосипедки:'Велосипедки'};
  const api = {normalize, permitted, label};
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else window.TonkoLayer = api;
})();
