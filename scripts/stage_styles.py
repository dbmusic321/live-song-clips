"""Native editable caption layouts for live performances."""
from pathlib import Path
from lyric_timing import fade_length

from encore import BOOK
NAMES = set(BOOK) | {'cinema','radio','pulse','dialogue','scroll'}

def tracks(timeline, song, cues, cn, en, text, bounds, scale, lyric):
    mode = song['style']
    sans = Path('/System/Library/Fonts/STHeiti Medium.ttc')
    if not sans.exists():
        sans = cn
    main, sub, tags = [], [], []
    for i,(c,a,b) in enumerate(cues):
        right = c.get('side', ('left','right')[i%2]) == 'right'
        x,y,size,fg,bg,align,fade = {
            'cinema':(.47,.666,8.6,'FFD674',None,'center',.09),
            'radio':(.14,.646,9,'B7FFE3','122C32','left',0),
            'pulse':(.47,.59,16,'171717','E2FF39','center',0),
            'dialogue':(.80 if right else .14,.65 if right else .59,10,
                        'FFFFFF','873756' if right else '224B79','right' if right else 'left',.12),
            'scroll':(.77 if right else .17,.55,8.8,'E4F6EA',None,'center',.32)
        }[mode]
        if mode=='scroll':
            x=.77 if c.get('side')=='right' else .17
        y=c.get('y',y)
        value=lyric(c,song,'text')
        font=cn if mode=='scroll' else sans
        f=fade_length(song.get('caption_fade',fade),b-a)
        fx=(f,f) if f else None
        def fit(v,sz,font):
            while sz>=5:
                _,(l,t,r,d)=bounds(v,.47,.5,sz,font)
                if r-l<=.65 and (mode!='scroll' or d-t<=.29):
                    return sz,(r-l)/2
                sz-=.25
            raise ValueError('请按乐句拆短字幕：'+v)
        size,half=fit(value,size,font)
        if align=='right': x-=half
        if align=='left': x+=half
        item=text(value,a,b,x,y,size,fg,font,fade=fx,bold=mode in ('pulse','dialogue'),
                  background=bg,shadow_alpha=0 if bg else .85)
        main.append(item)
        if mode=='pulse' and b-a>=.24:
            scale(item,[(0,.78),(.08,1),(.16,.95)])
        if mode=='radio':
            tags.append(text('ON AIR   /   %02d'%(i+1),a,b,.14,y-.051,6.3,'122C32',en,
                             align='left',background='89EAC5',shadow_alpha=0))
        if c.get('english'):
            v=c['english']
            sz,_=fit(v,6.6,en)
            sub.append(text(v,a,b,.47,.72 if mode=='scroll' else y+(.075 if mode=='pulse' else .052),
                            sz,fg if mode=='cinema' else 'FFFFFF',en,fade=fx))
    timeline.track('text','中文字幕',main)
    timeline.track('text','英文字幕',sub)
    if tags: timeline.track('text','电台句号牌',tags)
