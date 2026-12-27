from pathlib import Path
from unittest.mock import patch
import sys
import unittest
import copy
import json

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import free_news as free

SOURCE={'id':'example','site':'https://example.org','name':'Example'}


class FreeNews(unittest.TestCase):
    def test_long_source_allows_more_detail_only_for_free_reviews(self):
        # Distinct numbered observations exercise the word budget and number checks together.
        source=' '.join(f'Observation {i} describes the fabric from several angles under studio lighting.' for i in range(80))
        def section(start):
            return {'heading':f'Образец {start}', 'paragraphs':[' '.join(
                f'На снимке {i} показан один из вариантов освещения полотна при студийной съёмке.'
                for i in range(start,start+6))]}
        article={'usable':True,'displayTitle':'Как освещали образцы полотна для каталога',
                 'summary':'В каталоге собраны снимки ткани при разном освещении и с разных точек.',
                 'sections':[section(0),section(6),section(12),section(18)]}
        with self.assertRaisesRegex(ValueError,'summary length'):
            free.validate_result(article,source)
        self.assertEqual(free.validate(article,source)['sections'],article['sections'])
        # A long source may contain only a short passage relevant to hosiery.
        brief={**article,'sections':article['sections'][:1]}
        self.assertEqual(free.validate(brief,source)['sections'],brief['sections'])
        with self.assertRaisesRegex(ValueError,'summary length'):
            free.validate(article,' '.join(source.split()[:400]))
        with self.assertRaisesRegex(ValueError,'Verbatim'):
            free.validate(article,source+' '+article['sections'][0]['paragraphs'][0])
        with self.assertRaisesRegex(ValueError,'numerical'):
            free.validate({**article,'summary':article['summary']+' Снято 999 образцов.'},source)
        article['sections'][0]['paragraphs'].append(article['sections'][0]['paragraphs'][0])
        with self.assertRaisesRegex(ValueError,'summary length'):
            free.validate(article,source)

    def test_both_passes_adapt_to_the_source_without_padding_short_news(self):
        reply={'done':True,'response':'{"usable": false}',
               'choices':[{'finish_reason':'stop','message':{'content':'{"usable": false}'}}]}
        with patch.object(free,'urlopen') as network:
            network.return_value.__enter__.return_value.read.return_value=json.dumps(reply).encode()
            for engine in ('llama','ollama'):
                for draft in (None,{'usable':True,'summary':'draft'}):
                    for count,target,sections,budget in ((140,80,'1–2',1000),(360,180,'2–3',1000),(950,320,'3–4',1450)):
                        with self.subTest(engine=engine,draft=bool(draft),words=count):
                            free.ask_local({'title':'Tights','source':'Brand'},'word '*count,'model',
                                           'http://localhost:11434',engine,draft=draft)
                            data=json.loads(network.call_args.args[0].data)
                            prompt=data['system'] if engine=='ollama' else data['messages'][0]['content']
                            tokens=data['options']['num_predict'] if engine=='ollama' else data['max_tokens']
                            self.assertIn(f'около {target} слов',prompt)
                            self.assertIn('можно короче',prompt)
                            self.assertIn(f'{sections} раздела',prompt)
                            self.assertEqual(tokens,budget)

    def test_word_budget_applies_to_the_whole_story_and_schema_stays_local(self):
        for count,ceiling,parts in [(140,91,1),(230,149,2),(450,292,3),(950,380,4)]:
            brief,_=free.review_scope('source '*count)
            self.assertIn(f'от 70 до {ceiling}',brief)
            schema=free.local_schema(count)['properties']['sections']
            self.assertEqual(schema['maxItems'],parts)
            self.assertEqual(schema['items']['properties']['paragraphs']['maxItems'],1)
        self.assertEqual(free.SCHEMA['properties']['sections']['items']['properties']['paragraphs']['maxItems'],3)

    def test_revise_oversize_review_once_preserving_all_checks(self):
        from types import SimpleNamespace
        source=' '.join(f'Observation {i} captures jacket and tights in different light.' for i in range(20))
        args=SimpleNamespace(model='model',endpoint='http://127.0.0.1:11435',engine='llama')
        def answer(n):
            return {'usable':True,'displayTitle':'Съёмка колготок при разном освещении',
                    'summary':'Для серии образов с жакетом фотограф менял направление света.',
                    'sections':[{'heading':'Свет на ткани','paragraphs':[' '.join(
                        f'На снимке {i} видны блики на складках жакета и рисунок колготок.'
                        for i in range(n))]}]}
        large,short=answer(12),answer(6)
        hint,goal=free.editor_feedback(large,source)
        self.assertIn('Сделай короче', hint)
        self.assertIn(str(len(free.words(free.text_fields(large)))),hint)
        self.assertLess(goal, free.word_limit(len(free.words(source)),380))
        with patch.object(free,'ask_local',side_effect=[large,short]) as inference:
            result=free.checked_review({},source,{'usable':True},args,free.time.monotonic()+500)
            self.assertEqual(result['sections'],short['sections'])
            self.assertEqual(inference.call_args.kwargs['draft'],large)
            self.assertEqual(inference.call_count,2)
        unsupported=dict(short,summary=short['summary']+' Всего 999 снимков.')
        with patch.object(free,'ask_local',side_effect=[large,unsupported]) as inference:
            with self.assertRaisesRegex(ValueError,'numerical'):
                free.checked_review({},source,{},args,free.time.monotonic()+500)
            self.assertEqual(inference.call_count,2)
        for reply,remaining,error in [(large,130,'summary length'),(unsupported,500,'numerical'),
                                      ({'usable':False},500,'Insufficient facts')]:
            with patch.object(free,'ask_local',return_value=reply) as inference:
                with self.assertRaisesRegex(ValueError,error):
                    free.checked_review({},source,{},args,free.time.monotonic()+remaining)
                self.assertEqual(inference.call_count,1)

    def test_model_instructions_and_confused_trouser_break_do_not_reach_readers(self):
        from types import SimpleNamespace
        source=' '.join(f'Image {i} shows the hem of trousers, cuff, dress socks and ankle when sitting.' for i in range(24))
        args=SimpleNamespace(model='model',endpoint='http://127.0.0.1:11435',engine='llama')
        good={'usable':True,'displayTitle':'Как сидят классические брюки',
              'summary':'Видимая часть носка зависит от длины брючины и высоты обуви.',
              'sections':[{'heading':'Складка над обувью','paragraphs':[' '.join(
                  f'На фотографии {i} хорошо виден край брючины при сидении и можно сравнить длину носков.'
                  for i in range(6))]}]}
        for phrase,issue in [('Не стоит делать абсолютных обещаний непрозрачности.','Editorial instructions'),
                             ('Защита от стрелок при сидении','Trouser fit'),
                             ('Сверьте DRAFT с материалом SOURCE.','Editorial instructions')]:
            bad=copy.deepcopy(good)
            bad['sections'][0]['heading']=phrase
            with self.subTest(phrase=phrase):
                with self.assertRaisesRegex(ValueError,issue):
                    free.validate(bad,source)
                with patch.object(free,'ask_local',side_effect=[bad,good]) as inference:
                    self.assertEqual(free.checked_review({},source,{},args,free.time.monotonic()+500)['summary'],good['summary'])
                    self.assertEqual(inference.call_count,2)
                with patch.object(free,'ask_local',side_effect=[bad,bad]) as inference:
                    with self.assertRaisesRegex(ValueError,issue):
                        free.checked_review({},source,{},args,free.time.monotonic()+500)
                    self.assertEqual(inference.call_count,2)

    def test_chafing_is_not_translated_as_scratching(self):
        fields={'displayTitle':'Советы по уходу за одеждой','summary':'Бренд делится рекомендациями по обращению с антицарапающими шортами.',
                'sections':[{'heading':'Бережное обращение','paragraphs':['Русское описание изделия с конкретными советами из публикации производителя.']}]}
        with patch.object(free,'validate_result',return_value=fields):
            checked=free.validate({},'Care for tights and anti-chafing shorts.')
            self.assertIn('шортами от натирания',checked['summary'])
            self.assertIn('антицарапающими',fields['summary'])
            with self.assertRaises(ValueError):free.validate({},'Unrelated source without that term.')
    def test_editorial_pass_receives_source_and_draft_on_loopback(self):
        reply={'choices':[{'finish_reason':'stop','message':{'content':'{"usable": false}'}}]}
        with patch.object(free,'urlopen') as network:
            network.return_value.__enter__.return_value.read.return_value=json.dumps(reply).encode()
            free.ask_local({'title':'Tights','source':'Brand'},'Original source','model','http://127.0.0.1:11435','llama',draft={'usable':True,'summary':'draft'},timeout=115)
            request=network.call_args.args[0];data=json.loads(request.data)
            self.assertEqual(network.call_args.kwargs['timeout'],115)
            self.assertEqual(data['messages'][0]['content'],free.review_scope('Original source')[0]+free.REVIEW_INSTRUCTIONS)
            context=json.loads(data['messages'][1]['content'])
            self.assertEqual(context['SOURCE'],'Original source')
            self.assertEqual(context['DRAFT']['summary'],'draft')

    def test_known_translation_failures_are_not_published(self):
        fields={'displayTitle':'Русский обзор моделей','summary':'Краткое русское описание изделия из источника.',
                'sections':[{'heading':'Особенности','paragraphs':[]} ]}
        for paragraph in ['Матовая ткань не отражает свет при обычном освещении.', 'Для мужчин в возрасте 170 см предлагают колготки с мягким поясом.']:
            fields['sections'][0]['paragraphs']=[paragraph]
            with patch.object(free,'validate_result',return_value=fields):
                with self.assertRaises(ValueError):free.validate({},'170 cm')

    def test_first_draft_cannot_be_merged_without_editorial_check(self):
        draft={'id':'unreviewed','summary':'Русское вступление к обзору изделия. '*10,
               'sections':[{'heading':'Детали','paragraphs':['Описание изделия и его особенностей по публикации производителя. '*10]}],
               'localSummary':{'model':'model'}}
        news={'items':[]};free.apply_saved(news,{'items':[draft]})
        self.assertEqual(news['items'],[])

    def test_polish_terms_cannot_be_written_in_cyrillic(self):
        fields={'displayTitle':'Русский обзор моделей','summary':'Русское вступление к обзору материалов производителя.',
                'sections':[{'heading':'Детали','paragraphs':[]}]}
        for text in ['Пазнокти должны быть гладкими перед надеванием колготок.',
                     'Ногавку сворачивают постепенно, не растягивая ткань.',
                     'Колготки с коронками из новой коллекции подходят к платью.']:
            fields['sections'][0]['paragraphs']=[text]
            with patch.object(free,'validate_result',return_value=fields):
                with self.assertRaises(ValueError):free.validate({},'paznokcie, nogawka, koronka')

    def test_feed_uses_full_content_not_a_teaser(self):
        body='Useful source information about tights and construction. '*40
        xml=f'<rss xmlns:content="http://purl.org/rss/1.0/modules/content/"><channel><item><title>Tights</title><link>https://example.org/a</link><description>Only a headline.</description><content:encoded><![CDATA[<p>{body}</p>]]></content:encoded></item></channel></rss>'.encode()
        data=free.complete_feed(xml,SOURCE)
        self.assertEqual(data['https://example.org/a']['text'],body.strip())
        self.assertEqual(free.complete_feed(xml.replace(body.encode(),b'short'),SOURCE),{})

    def test_feed_dtd_and_foreign_links_rejected(self):
        with self.assertRaises(ValueError):free.complete_feed(b'<!DOCTYPE rss><rss/>',SOURCE)
        xml=('<rss><channel><item><link>https://other.org/a</link><content>'+('word '*200)+'</content></item></channel></rss>').encode()
        self.assertEqual(free.complete_feed(xml,SOURCE),{})

    def test_paid_and_cloud_endpoints_rejected_before_network(self):
        with patch.object(free,'urlopen') as network:
            for endpoint,model in [('https://api.openai.com','qwen3:4b'),('http://localhost:11434','qwen-cloud'),('http://user:pass@localhost','qwen3:4b')]:
                with self.assertRaises(ValueError):free.ask_local({},'',model,endpoint)
            network.assert_not_called()

    def test_repeated_or_unsupported_claims_are_rejected(self):
        fields={'displayTitle':'Как устроены тонкие колготки','summary':'Этот русский текст описывает фактуру и посадку изделия по данным источника.',
                'sections':[{'heading':'Конструкция','paragraphs':['Подробное описание устройства изделия объясняет особенности его конструкции без новых обещаний.']} ]}
        with patch.object(free,'validate_result',return_value=fields):
            fields['sections'][0]['paragraphs']=[fields['summary']]
            with self.assertRaisesRegex(ValueError,'Repeated'):free.validate({},'source')
            fields['sections'][0]['paragraphs']=['Эта модель имеет плотность 999 DEN и совершенно другую структуру полотна.']
            with self.assertRaisesRegex(ValueError,'numerical'):free.validate({},'source 20 DEN')

    def test_unreadable_records_do_not_replace_ready_editions(self):
        original={'id':'one','summary':'Existing complete introduction '*6,'sections':[{'heading':'Facts','paragraphs':['Existing independently prepared text. '*20]}]}
        news={'items':[original]};before=copy.deepcopy(original)
        free.apply_saved(news,{'items':[{'id':'one','title':'Bad incomplete overwrite'}]})
        self.assertEqual(news['items'][0]['summary'],before['summary'])

    def test_mixed_alphabet_translation_is_not_published(self):
        fields={'displayTitle':'Подкolanówki на первом плане','summary':'Русское описание новой коллекции колготок.',
                'sections':[{'heading':'Стиль','paragraphs':['Подробное описание нового изделия из коллекции.']} ]}
        with patch.object(free,'validate_result',return_value=fields):
            with self.assertRaisesRegex(ValueError,'Mixed alphabets'):free.validate({},'source')

    def test_complete_review_merges_and_keeps_original_date(self):
        source={'id':'example','site':'https://example.org','name':'Example'}
        article={'id':'one','url':'https://example.org/a','publisherUrl':'https://example.org/a',
                 'sourceId':'example','source':'Example','publishedAt':'2026-11-01T00:00:00Z','language':'en',
                 'displayTitle':'Новый русский обзор конструкции колготок','summary':'Подробное вступление к самостоятельному обзору устройства и применения изделия.',
                 'sections':[{'heading':'Особенности конструкции','paragraphs':['Факты о конструкции изделия объяснены в отдельном русском обзоре. '*14]}],
                 'localSummary':{'model':'local','generatedAt':'2026-11-26T00:00:00Z','reviewPass':True}}
        with patch.object(free,'sources',return_value=[source]):
            result=free.apply_saved({'items':[]},{'items':[article]})
        self.assertEqual(len(result['items']),1)
        self.assertEqual(result['items'][0]['publishedAt'],'2026-11-01T00:00:00Z')
        self.assertEqual(result['items'][0]['summary'],article['summary'])

    def test_photo_matches_source_and_preserves_actual_credit(self):
        media=[{'id':'a','source':'https://example.org/a','image':'assets/updates/a.webp','width':1200,'height':900,'alt':'Black tights','author':'Brand'}]
        image=free.illustration({'url':'https://example.org/a','title':'Collection'},media)
        self.assertEqual(image['source'],'https://example.org/a')
        self.assertIn('из этой публикации',image['caption'])
        self.assertIsNone(free.illustration({'url':'https://example.org/b','title':'Unrelated event'},media))

    def test_mens_first_pair_uses_a_clothed_mens_photo(self):
        media=json.loads((free.DATA/'editorial-media.json').read_text(encoding='utf-8'))
        photo=free.illustration({'url':'https://nylo.us/example','sourceId':'nylo',
                                'title':'How to wear tights for guys: choosing your first pair'},media)
        self.assertEqual(photo['src'],'assets/style/style-better-shorts.webp')

    def test_nylo_service_and_opaque_stories_have_no_generic_cover(self):
        media=json.loads((free.DATA/'editorial-media.json').read_text(encoding='utf-8'))
        for title in ['Discreet pantyhose shipping', 'Our 14-day return rule', '120 denier tights for men']:
            with self.subTest(title=title):
                self.assertIsNone(free.illustration({'url':'https://nylo.us/example','sourceId':'nylo','title':title},media))

    def test_merge_replaces_legacy_cover_and_respects_reviewed_text_only_choice(self):
        common={'sourceId':'nylo','source':'NYLO','language':'en','publishedAt':'2026-11-26T00:00:00Z',
                'displayTitle':'Русский обзор колготок','summary':'Описание подходящей пары колготок и особенностей заказа.',
                'sections':[{'heading':'Особенности','paragraphs':['Подробности о модели и её особенностях. '*12]}],
                'localSummary':{'reviewPass':True},'illustration':{'src':free.LEGACY_NYLO_COVER}}
        formal={**common,'id':'33fb75cb03381778','title':'Black tie socks','url':'https://nylo.us/blogs/journal/black-tie'}
        returns={**common,'id':'450d4300552df5d0','title':'Return rule','url':'https://nylo.us/blogs/journal/returns',
                 'illustration':{'src':'assets/style/unrelated.webp'}}
        unknown={**formal,'id':'other','title':'Another NYLO article','url':'https://nylo.us/blogs/journal/another'}
        result=free.apply_saved({'items':[]},{'items':[formal,returns,unknown]})
        published={row['id']:row for row in result['items']}
        self.assertEqual(published[formal['id']]['illustration']['src'],'assets/news/nylo-black-tie.webp')
        self.assertNotIn('illustration',published[returns['id']])
        self.assertNotIn('illustration',published[unknown['id']])
        self.assertEqual(published[formal['id']]['summary'],common['summary'])

    def test_opaque_article_does_not_use_a_ten_den_macro(self):
        media=json.loads((free.DATA/'editorial-media.json').read_text(encoding='utf-8'))
        photo=free.illustration({'url':'https://example.org/b','title':'Understanding 50 denier tights'},media)
        self.assertNotIn('wolford-3',photo['src'])
        self.assertIn('Тематическая',photo['caption'])

    def test_verified_subject_wins_over_generic_history_or_business_illustration(self):
        media=json.loads((free.DATA/'editorial-media.json').read_text(encoding='utf-8'))
        source={'sourceId':'bracatus','url':'https://bracatus.com/testing'}
        for title,photo in [('Колготки OMSA Attiva 40 в 1990-х','pack-omsa-attiva'),
                            ('Производство Swedish Stockings','swedish-factory'),
                            ('Новая упаковка Swedish Stockings','ss-pack'),
                            ('История бренда Сары Блейкли','sara-blakely')]:
            with self.subTest(title=title):
                result=free.illustration({**source,'title':title},media)
                asset=next(m for m in media if m['id']==photo)
                self.assertEqual(result['src'],asset['image'])
                self.assertEqual(result['source'],asset['source'])
                self.assertIn('Тематическая',result['caption'])
        self.assertIsNone(free.named_photo({'title':'OMSA Attiva 20', 'displayTitle':'OMSA Attiva 40'}))
        self.assertIsNone(free.named_photo({'title':'OMSA Attiva 400'}))
        for source_id in ('swedish','swedish-stockings'):
            self.assertEqual(free.named_photo({'title':'Hosiery Production in Italy','sourceId':source_id}),'swedish-factory')
            self.assertIsNone(free.named_photo({'title':'A festive outfit','sourceId':source_id}))

    def test_subject_priority_is_limited_to_recent_fresh_candidates(self):
        rows=[{'id':str(n),'title':'История колготок','publishedAt':str(n)} for n in range(9,1,-1)]
        ranked=free.submission_order(rows,[],{'8':{}},{'8','7','2'})
        self.assertEqual(ranked[0]['id'],'7')
        self.assertCountEqual(ranked,rows)
        self.assertEqual(free.submission_order(rows,[],{}, {'2'})[0]['id'],'9')

    def test_collection_cannot_borrow_an_unrelated_brand_picture(self):
        media=json.loads((free.DATA/'editorial-media.json').read_text(encoding='utf-8'))
        self.assertIsNone(free.illustration({'url':'https://example.org/b','title':'50 Denier Tights Colour Collection'},media))

    def test_workflow_has_no_paid_secrets_and_requires_public_repository(self):
        text=(free.ROOT/'.github/workflows/free-articles.yml').read_text(encoding='utf8')
        self.assertNotIn('secrets.',text)
        self.assertIn('repository.private == false',text)
        self.assertIn('127.0.0.1',text)
        self.assertIn('sha256sum --check',text)
        self.assertIn('uses: ./.github/workflows/pages.yml',text)


if __name__=='__main__':unittest.main()
