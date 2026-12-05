"""Additional editable concert layouts. All cue subdivisions use reviewed vocal anchors."""
import copy,json
from pathlib import Path
from lyric_timing import fade_length

# name, size, baseline centre, foreground, backing, fade, direction
BOOK = {
'karaoke':('霓虹跟唱',12,.65,'DFE4FF',None,0,'从观众熟悉的副歌进入，整句保留，唱过的字随实唱转为湖蓝。把换镜留到整句结束。'),
'type':('打字来信',10,.63,'382C22','F6E8CE',0,'从像写信的第一句开始，米纸底左排，逐字写出，末尾带光标。留住停顿和呼吸。'),
'focus':('追光单字',13,.62,'9B9DAA',None,0,'选咬字分明的短句，只点亮正在唱的字，前后字退灰。用稳定近景跟住口型。'),
'tape':('家用录像带',9,.66,'ECFFF3',None,0,'从笑场后的起唱或自然交流切入。左上 PLAY 和右上片内秒数模拟回放，保留手持感。'),
'ticket':('巡演票根',10,.64,'1E2027','FFBA77',.06,'先交代舞台全景，再进演唱中景。橙色票面、分隔线与逐句票号构成一张票根。'),
'echo':('山谷回声',12,.62,'F5F3FF',None,.22,'选长尾音。两层淡紫小字向上渐次出现，主句留在下方。尾音可切空间远景。'),
'steps':('阶梯说唱',11,.58,'FFFFFF','31215C',0,'按换气切成短组，三句从左上走到右下，下一轮归位。第三句重音再切近景。'),
'vinyl':('黑胶唱片面',10,.65,'FFEACE',None,.28,'从有辨识度的前奏进，左上唱片符号与 SIDE A 常驻，歌词居中。间奏留给乐手。'),
'score':('乐谱节拍',10,.64,'FFF9E8',None,0,'选节奏清楚的弹唱。歌词上方四格拍点循环点亮，按人工标注的拍点推进，和弦转换时换景。'),
'poster':('独立乐队海报',17,.60,'FF704A',None,.04,'副歌短句顶格左排，巨字配小号场次索引。每个重句从小到大展开，镜头保持稳定。'),
'polaroid':('即时相纸',9,.64,'323433','FFFAEB',.18,'选笑容或对视，米白相纸签名条配手记编号。乐句末短留人物表情，不冻结口型。'),
'terminal':('终端指令',9,.65,'83FF96','07190F',0,'选电子或节奏布鲁斯，左排绿色指令行，独立状态栏逐句更新。鼓组进来时切侧机位。'),
'chapter':('黑场章节牌',11,.61,'FAF3E4','171717',.3,'按叙事转折划章。章号置于黑底歌词上方，底下保留现场。换章才换景，避免频繁编号。'),
'duetline':('上下接龙',11,.65,'FFFFFF',None,.1,'当前句居中，上一句缩小置顶作回看。适合连续叙事，长停顿后清空上一句。'),
'breath':('呼吸光环',11,.63,'FFE2F3',None,.22,'选延长音和轻声段，圆环在歌词上方随整句缓慢扩张回落。保持单一近景到收声。')}
TIMED={'karaoke','type','focus'}
def expand(song):
    mode=song.get('style')
    if mode not in TIMED|{'score'}:return song
    out=[]
    for c in song.get('captions',[]):
        v=c['text']
        if mode=='score':
            beats=c.get('beats',[])
            if not beats or any(not c['start']<=t<c['end'] for t in beats) or any(a>=b for a,b in zip(beats,beats[1:])):
                raise ValueError('乐谱节拍须填写句内递增的实测 beats，单位为正文秒')
            times=[c['start']]+[t for t in beats if t>c['start']]
        else:
            anchors=c.get('syllables')
            if not anchors:raise ValueError('逐字风格需要核准的 syllables，不能均分推测')
            pos=[i for i,ch in enumerate(v) if ch.isalnum()]+[len(v)]
            times=[c['start']]+[p['start'] for p in anchors[1:]]
        for j,a in enumerate(times):
            b=times[j+1] if j+1<len(times) else c['end']
            if b<=a:raise ValueError('字幕起点或逐字锚点需复核')
            d=dict(c,start=a,end=b,full=v,step=j)
            if mode=='score':d['step']=sum(t<=a for t in beats)-1
            else:
                d['span']=(0 if mode=='karaoke' else pos[j],pos[j+1])
                if mode=='type':d['text']=v[:pos[j+1]]+'│'
            out.append(d)
    return dict(song,captions=out)

def tint(t,item,span,color):
    m=t.materials['texts'][-1]
    assert m['id']==item['material_id']
    data=json.loads(m['content']);v=data['text'];base=data['styles'][0]
    data['styles']=[]
    for a,b,active in [(0,span[0],False),(*span,True),(span[1],len(v),False)]:
        if b<=a:continue
        s=copy.deepcopy(base)
        s['range']=[len(v[:p].encode('utf-16-le'))//2 for p in (a,b)]
        if active:s['fill']['content']['solid']['color']=[int(color[i:i+2],16)/255 for i in (0,2,4)]
        data['styles'].append(s)
    m['content']=json.dumps(data,ensure_ascii=False)

def build(t,song,cues,cn,en,text,bounds,scale,length):
    mode=song['style'];_,size,y0,fg,bg,fade,_=BOOK[mode]
    sans=Path('/System/Library/Fonts/STHeiti Medium.ttc')
    font=cn if mode in ('type','vinyl','chapter','polaroid') or not sans.exists() else sans
    layers={};fps=t.data.get('fps',30)
    def put(track,v,a,b,x,y,z,col,face=font,back=None,left=False,fx=0,width=.64,bold=False):
        while z>=4.5:
            _,(l,u,r,d)=bounds(v,.47,.5,z,face)
            if r-l<=width:break
            z-=.25
        else:raise ValueError('请拆短歌词或标签 '+v)
        if left:x+=(r-l)/2
        f=fade_length(fx,b-a)
        item=text(v,a,b,x,y,z,col,face,background=back,shadow_alpha=0 if back else .75,
                  fade=(f,f) if f else None,bold=bold)
        layers.setdefault(track,[]).append(item)
        return item
    if mode=='tape':
        put('回放','PLAY  >',0,length,.21,.20,7,'EAFFF0',en)
        for j in range(int(length)+1):
            a=round(j*fps)/fps;b=min(length,round((j+1)*fps)/fps)
            if b>a:put('片内时间',f'{j//60:02}:{j%60:02}',a,b,.73,.20,7,'EAFFF0',en)
    if mode=='vinyl':
        put('唱片','◎',0,length,.21,.22,19,'FFAA65')
        put('唱片面','SIDE   A',0,length,.35,.22,6,'FFEACE',en)
    for i,(c,a,b) in enumerate(cues):
        v=c['text'];y=c.get('y',y0);x=.47;z=size;w=.64
        if '\n' in v:raise ValueError('新增风格每组用单行，请按乐句拆分')
        left=mode in ('type','poster','terminal','steps','polaroid')
        if left:x=.15
        if mode=='steps':x+=.09*(i%3);y+=.045*(i%3);w=.44
        if mode=='type':
            while z>=5:
                _,(l,_,r,_)=bounds(c['full']+'│',.47,.5,z,font)
                if r-l<=w:break
                z-=.25
        m=put('中文字幕',v,a,b,x,y,z,fg,font,bg,left,song.get('caption_fade',fade),w,mode=='poster')
        if mode in ('karaoke','focus'):tint(t,m,c['span'],'29E9FF' if mode=='karaoke' else 'FFE24D')
        if c.get('english'):put('英文字幕',c['english'],a,b,.47,y+(.068 if mode=='poster' else .054),6,'FFFFFF',en)
        def tag(v,x,y,col='FFFFFF',z=6,back=None,face=en):
            return put('版式标记',v,a,b,x,y,z,col,face,back)
        if mode=='ticket':tag(f'ADMIT ONE    - - - - - -    No. {i+1:03}',.47,y-.05,'FFBA77')
        if mode=='echo':
            for j in (1,2):
                start=round((a+(b-a)*j*.16)*fps)/fps
                if start<b:put('回声'+str(j),v,start,b,.47,y-.058*j,9-j,'BAA6DF' if j==1 else '8574AD',fx=.18)
        if mode=='score':
            step=c['step'];tag('   '.join('●' if step>=0 and k==step%4 else '○' for k in range(4)),.47,y-.052,'FFCB60',7,face=font)
        if mode=='poster':
            tag(f'LIVE    /    {i+1:02}',.24,y-.075,'FFFFFF')
            if b-a>.2:scale(m,[(0,.84),(.18,1)])
        if mode=='polaroid':tag(f'frame   {i+1:02}    /    memories',.31,y-.045,'343434',5,'FFFAEB')
        if mode=='terminal':tag(f'>  vocal.play( {i+1:02} )  _',.31,y-.046,'83FF96',6,'07190F')
        if mode=='chapter':tag('CHAPTER   '+str(c.get('chapter','I')),.47,y-.064,'FBD298',7,'171717')
        if mode=='duetline' and i and a-cues[i-1][2]<1.4:
            put('上句',cues[i-1][0]['text'],a,b,.47,y-.058,7,'AABACB',fx=.12)
        if mode=='breath':
            ring=tag('○',.47,y-.086,'FFAECE',14,face=font)
            if b-a>.15:scale(ring,[(0,.48),((b-a)*.65,1),(b-a-1/fps,.48)])
    for name,items in layers.items():t.track('text',name,items)
