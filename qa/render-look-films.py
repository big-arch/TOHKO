"""Optional local source for the three silent TONKO guides. Not part of the Pages build.
Usage on Windows: python qa/render-look-films.py (Pillow, ffmpeg, Georgia and Arial).
Editorial stills stay fixed. FFmpeg composites a 24 fps animated typography and diagram strip.
"""
from pathlib import Path
import subprocess
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / 'tights-guide'
OUT = SITE / 'assets/video'
CACHE = ROOT / '.cache/film-frames'
FPS = 24
SECONDS = 8
SCENES = {
    'layers': ('Слои', [
        ('layer', .5, 'Велосипедки\nи горошек', 'Сначала наденьте колготки.\nРасправьте горошек, затем\nдобавьте плотные шорты.', 'Два слоя', '12.5', 'hem'),
        ('velodrome', .5, 'Для бега\nи разминки', 'Длинные тайтсы — вниз.\nШорты — сверху. Поднимите\nколено и проверьте пояс.', 'Свободный шаг', '5', 'step'),
        ('pair', .38, 'Длина\nверха', 'Если верх свободный,\nоставьте край велосипедок\nна виду. Проверьте сидя.', 'Линия низа', '9', 'hem'),
    ]),
    'men': ('Мужской гардероб', [
        ('city', .5, 'Бермуды\nи колготки', 'Оставьте колено открытым.\nТон обуви повторите\nв поясе или пиджаке.', 'Город', '12', 'hem'),
        ('loft', .5, 'Трикотаж\nдля дома', 'Проверьте пояс в кресле.\nЕсли он скручивается,\nпримерьте другую высоту.', 'Посадка', '7', 'step'),
        ('night', .5, 'Синий\nи глянец', 'К блестящим легинсам\nподберите матовую рубашку.\nОставьте её навыпуск.', 'Вечер', '7', 'glow'),
    ]),
    'light': ('Свет на ткани', [
        ('satin', .08, 'Глубокий\nвинный', 'Взгляните на колено.\nСветлая полоса подчёркивает\nизгиб даже в одном цвете.', 'Цвет', '6', 'glow'),
        ('city', .5, 'Солнце\nна ступенях', 'Встаньте боком к окну.\nСравните тон на свету\nи в тени под шортами.', 'Дневной свет', '7', 'glow'),
        ('night', .5, 'Лаковый\nблик', 'Повернитесь к лампе.\nНа гладкой поверхности\nблик станет резче.', 'Вечерний свет', '5', 'glow'),
    ])
}
META = {
    'layers': ('Велосипедки поверх колготок и тайтсов', ['leggings','cycling','tights','men']),
    'men': ('Три мужских образа. Город, дом и вечер', ['men','leggings','tights','shine']),
    'light': ('Как увидеть блеск ткани', ['tights','shine','leggings']),
}


@lru_cache(maxsize=32)
def font(name, size):
    return ImageFont.truetype('C:/Windows/Fonts/' + name + '.ttf', size)


def draw(frame, scene, heading, index):
    photo, pos, title, detail, legend, width, diagram = scene
    t = frame / FPS
    fill, ink, accent = [
        ('#421323', '#fcf1e5', '#e7ad93'),
        ('#f6f0e7', '#241a1b', '#8a2f46'),
        ('#201c21', '#fff1de', '#f0ac96')][index]
    page = Image.new('RGB', (704,720), fill)
    paint = ImageDraw.Draw(page)
    def ease(delay, length=.48):
        return 1 - (1 - max(0, min(1, (t-delay)/length))) ** 3
    def text(x,y,s,name='arial',scale=34,color=ink,delay=0,limit=613):
        if t < delay:
            return
        while paint.textlength(s, font=font(name,scale)) > limit:
            scale -= 1
        assert scale >= 18
        paint.text((x, y+round((1-ease(delay))*12)), s, font=font(name,scale), fill=color, anchor='lt')
    text(46,42,'Т О Н К О','arialbd',23)
    text(236,43,heading.upper(),'arial',21,accent)
    text(598,43,f'0{index+1}/3','arial',21)
    paint.line((46,91,46+int(609*ease(0,.7)),91),fill=accent,width=2)
    for i, line in enumerate(title.splitlines()):
        text(43,141+85*i,line,'georgiai' if i else 'georgia',75,ink,.18*i)
    for i,line in enumerate(detail.splitlines()):
        text(46,364+i*48,line,'arial',38,ink,.42+.07*i)
    p = ease(1.05,2.6)
    text(46,583,legend,'arial',27,accent,.84,248)
    x, y = 329, 595
    if t > .85 and diagram == 'glow':
        for i in range(63):
            highlight = (i - (10+39*p)) / float(width)
            h = 7 + round(46/(1+highlight**2))
            paint.line((x+5*i,y+h//2,x+5*i,y-h//2),fill=accent,width=3)
    if t > .85 and diagram == 'hem':
        for n,length in enumerate([264,176,301]):
            paint.line((x,y-18+17*n,x+int(length*ease(1.1+.25*n,.93)),y-18+17*n),fill=accent,width=5)
    if t > .85 and diagram == 'step':
        for i in range(3):
            xx = x + 48 + 94*i
            k = (i+1)*9*ease(.96+i*.23)
            paint.line((xx-24,y-26,xx+k,y,xx-28,y+26),fill=accent,width=4)
    for i in range(3):
        x=46+i*205
        paint.line((x,665,x+193,665),fill=accent,width=1)
        fraction = 1 if i<index else t/SECONDS if i==index else 0
        if fraction:
            paint.line((x,665,x+int(193*fraction),665),fill=ink,width=4)
    return page.tobytes()


def ff(args, **kw):
    return subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y',*args], check=True,**kw)


def render(name, scenes):
    slug = 'tonko-' + name
    subject, items = scenes
    clips = []
    for i,scene in enumerate(items):
        photo,pos = scene[:2]
        clip = CACHE / f'{slug}-{i}.mp4'
        still = SITE / 'assets/runway' / (photo+'.webp')
        args = ['ffmpeg','-hide_banner','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24',
                '-s','704x720','-r',str(FPS),'-i','pipe:0','-loop','1','-framerate',str(FPS),'-i',str(still),
                '-filter_complex',f'[1:v]scale=576:720:force_original_aspect_ratio=increase:flags=lanczos,crop=576:720:(iw-576)*{pos}:(ih-720)/2,setsar=1,format=yuv420p[still];[0:v]format=yuv420p[titles];[still][titles]hstack=shortest=1[out]',
                '-map','[out]','-an','-threads','4','-vcodec','libx264','-crf','17','-preset','veryfast','-pix_fmt','yuv420p',str(clip)]
        with subprocess.Popen(args,stdin=subprocess.PIPE) as process:
            for frame in range(FPS*SECONDS):
                process.stdin.write(draw(frame,scene,subject,i))
            process.stdin.close()
            assert process.wait() == 0
        clips.append("file '"+clip.name+"'")
    playlist = CACHE / (slug+'.txt')
    playlist.write_text('\n'.join(clips)+'\n',encoding='ascii')
    film = OUT / (slug+'.mp4')
    ff(['-f','concat','-i',str(playlist),'-c','copy','-movflags','+faststart',str(film)])
    ff(['-ss','2.4','-i',str(film),'-frames:v','1','-q:v','2',str(OUT/(slug+'.jpg'))])
    print(slug,film.stat().st_size,flush=True)


if __name__ == '__main__':
    CACHE.mkdir(parents=True,exist_ok=True)
    for name, scenes in SCENES.items():
        render(name, scenes)
