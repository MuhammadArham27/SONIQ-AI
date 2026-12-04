"""Palette mathematics; all derived colours retain a documented source."""
import colorsys,json,pathlib
BASE=dict(zip(['Bubblegum','Lavender mist','Mint cream','Peach fizz','Sage','Clay rose','Cocoa','Amethyst','Antique gold','Dusty pink','Teal wave','Cream paper','Glacier blue','Frost violet','Orchid glow'],['#FFB3D1','#C9B6FF','#B8F2D8','#FFCBA4','#8A9A7B','#B5838D','#6F4E37','#7B4FB3','#D4A843','#E8899B','#1F6F78','#FFF0CC','#60A5FA','#A78BFA','#F0ABFC']))
MOOD_COLORS={'happy':['Peach fizz','Antique gold'],'sad':['Glacier blue','Frost violet'],'relaxed':['Sage','Mint cream'],'energetic':['Dusty pink','Peach fizz','Antique gold'],'romantic':['Bubblegum','Clay rose','Dusty pink'],'focus':['Teal wave','Glacier blue'],'sleep':['Amethyst','Frost violet'],'party':['Orchid glow','Bubblegum','Glacier blue'],'angry/intense':['Dusty pink','Cocoa','Amethyst'],'nostalgic':['Cream paper','Cocoa','Antique gold'],'melancholic-rain':['Glacier blue','Sage','Clay rose'],'auto':[]}
def rgb(h):return tuple(int(h[i:i+2],16)/255 for i in (1,3,5))
def hexrgb(c):return '#'+''.join(f'{round(x*255):02X}' for x in c)
def derive(name,l,s=.3):
    h,_,_=colorsys.rgb_to_hls(*rgb(BASE[name]));return hexrgb(colorsys.hls_to_rgb(h,l,s))
def blend(a,b,t):return hexrgb([x*(1-t)+y*t for x,y in zip(rgb(a),rgb(b))])
def luminance(h):return sum(w*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for w,x in zip((.2126,.7152,.0722),rgb(h)))
def contrast(a,b):
    x,y=sorted([luminance(a),luminance(b)]);return (y+.05)/(x+.05)
INK=derive('Cocoa',.12,.35);CREAM=derive('Cream paper',.97,.6)
def accent_text(h):return max((INK,CREAM),key=lambda t:contrast(t,h))
def token(h,source=None,derived=False):return {'hex':h,'is_derived':derived,'adjusted_from':source if derived else None}
def build():
    themes={}
    for slug,name,lang,colors,style,shape in [('candy-bloom','Candy Bloom','K-pop',['Bubblegum','Lavender mist','Orchid glow','Peach fizz'],'mesh','soft'),('sage-cottage','Sage Cottage','Other',['Sage','Mint cream','Antique gold','Cocoa'],'glass','paper'),('rose-clay-vintage','Rose Clay Vintage','Hindi',['Clay rose','Dusty pink','Antique gold','Cocoa'],'mesh','retro'),('teal-oasis','Teal Oasis','Arabic',['Teal wave','Antique gold','Mint cream','Peach fizz'],'spotlight','geometric'),('amethyst-night','Amethyst Night','Other',['Amethyst','Frost violet','Orchid glow','Lavender mist'],'aurora','soft'),('glacier-aurora','Glacier Aurora','English',['Glacier blue','Frost violet','Mint cream','Orchid glow'],'aurora','glass')]:
        t={'name':name,'description':f'{name} · {shape} surfaces','recommended_language':lang,'background_style':style,'shape':shape,'fonts':'system-ui, Noto Sans, Noto Sans Arabic, Noto Sans Telugu, Noto Sans Devanagari, Noto Sans KR, sans-serif','colours':colors,'schemes':{}}
        for scheme in ('light','dark'):
            dark=scheme=='dark';src='Amethyst' if slug in ('candy-bloom','amethyst-night') else 'Teal wave' if slug in ('teal-oasis','glacier-aurora') else 'Cocoa'
            bg=derive(src,.10,.30) if dark else BASE['Cream paper'];surface=derive(src,.15,.25) if dark else derive('Cream paper',.97,.45);raised=derive(src,.20,.25) if dark else derive('Cream paper',.94,.4)
            accent=BASE[colors[1] if dark else colors[0]];fg=CREAM if dark else INK;muted=derive('Lavender mist',.76,.20) if dark else derive('Cocoa',.30,.25);focus=derive(colors[0],.75,.4) if dark else derive(colors[0],.30,.55)
            roles={}
            def d(k,v,s):roles[k]=token(v,s,True)
            def b(k,s):roles[k]=token(BASE[s])
            d('bg',bg,src) if dark else b('bg','Cream paper');d('bg-alt',blend(bg,BASE[colors[1]],.12),colors[1]);d('surface',surface,src if dark else 'Cream paper');d('surface-raised',raised,src if dark else 'Cream paper');d('border',focus,colors[0]);d('text',fg,'Cream paper' if dark else 'Cocoa');d('text-muted',muted,'Lavender mist' if dark else 'Cocoa');roles['accent']=token(accent);d('accent-contrast',accent_text(accent),'Cocoa' if accent_text(accent)==INK else 'Cream paper');b('highlight',colors[2]);d('focus-ring',focus,colors[0]);
            for k,s in [('success','Teal wave'),('warning','Antique gold'),('danger','Dusty pink')]:d(k,derive(s,.76 if dark else .29,.45),s)
            for i,s in enumerate(colors[:3]):d('merge-'+chr(97+i),blend(bg,BASE[s],.14),s)
            t['schemes'][scheme]=roles
        themes[slug]=t
    return {'base_colours':BASE,'themes':themes,'language_map':{'K-pop':'candy-bloom','Hindi':'rose-clay-vintage','Telugu':'rose-clay-vintage','Arabic':'teal-oasis','English':'glacier-aurora'},'mood_colours':MOOD_COLORS,'derived_neutrals':{'ink':token(INK,'Cocoa',True),'cream':token(CREAM,'Cream paper',True)}}
def regions(roles,mood):
    bg=roles['bg']['hex'];base=[roles['merge-'+k]['hex'] for k in 'abc'];return [bg,roles['surface']['hex'],roles['surface-raised']['hex'],roles['bg-alt']['hex']]+base+[blend(bg,BASE[c],.14) for c in MOOD_COLORS[mood]]
def measure(data):
    out=[]
    for slug,t in data['themes'].items():
        for scheme,r in t['schemes'].items():
            for mood in MOOD_COLORS:
                endpoints=regions(r,mood);colors=[blend(a,b,i/4) for a in endpoints for b in endpoints for i in range(5)];out.append({'theme':slug,'scheme':scheme,'mood':mood,'text':min(contrast(r['text']['hex'],x) for x in colors),'muted':min(contrast(r['text-muted']['hex'],x) for x in colors),'focus':min(contrast(r['focus-ring']['hex'],x) for x in colors),'accent_contrast':contrast(r['accent']['hex'],r['accent-contrast']['hex'])})
    return out
if __name__=='__main__':
    p=pathlib.Path(__file__).parent;data=build();(p/'config/themes.json').write_text(json.dumps(data,indent=2)+'\n');(p/'docs/THEME_CONTRAST.json').write_text(json.dumps(measure(data),indent=2)+'\n');print({k:min(r[k] for r in measure(data)) for k in ('text','muted','focus','accent_contrast')});print('custom accent min',min(contrast(h,accent_text(h)) for h in BASE.values()))
