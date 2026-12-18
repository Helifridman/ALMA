import subprocess, os, numpy as np, wave, struct
from PIL import Image, ImageDraw, ImageFont, ImageFilter

UP="/root/.claude/uploads/902b90d4-0c70-5c05-b3b1-1d5b7568a6db/"
W,H,FPS=1920,1080,30
WD="/tmp/claude-0/s/815617267274/scratchpad/vid/"
OUT="/home/user/ALMA/output/home_tour.mp4"
FONT_B="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

def crop_bars(path):
    im=Image.open(path).convert("RGB")
    a=np.array(im.convert("L"))
    rows=np.where(a.mean(axis=1)>20)[0]
    return im.crop((0,rows.min()+2,im.width,rows.max()-1))

def fit_cover(im,w=W,h=H):
    r=max(w/im.width,h/im.height)
    im=im.resize((round(im.width*r),round(im.height*r)),Image.LANCZOS)
    l=(im.width-w)//2; t=(im.height-h)//2
    return im.crop((l,t,l+w,t+h))

def portrait_plate(im):
    bg=fit_cover(im).filter(ImageFilter.GaussianBlur(40))
    bg=Image.eval(bg,lambda v:int(v*0.75))
    fh=H-80; r=fh/im.height
    fg=im.resize((round(im.width*r),fh),Image.LANCZOS)
    x=(W-fg.width)//2
    # soft shadow
    sh=Image.new("RGBA",(fg.width+60,fg.height+60),(0,0,0,0))
    ImageDraw.Draw(sh).rectangle((30,30,fg.width+30,fg.height+30),fill=(0,0,0,140))
    sh=sh.filter(ImageFilter.GaussianBlur(20))
    bg=bg.convert("RGBA"); bg.alpha_composite(sh,(x-30,40-30+10))
    bg.paste(fg,(x,40)); return bg.convert("RGB")

# --- source images ---
mapim=Image.open(UP+"913b779b-image.jpg").convert("RGB").crop((80,750,1010,1450))
living=crop_bars(UP+"d2df7065-image.jpg")
kitchen=crop_bars(UP+"e6a4eda6-image.jpg")
bedroom=crop_bars(UP+"996d06af-image.jpg")
balcony=crop_bars(UP+"7f2fe012-image.jpg")
bath=crop_bars(UP+"a403eed6-image.jpg")

# map plate: soft gradient background + map centered
def map_plate():
    bg=Image.new("RGB",(W,H))
    px=bg.load()
    for y in range(H):
        t=y/H
        c=(int(236-20*t),int(242-14*t),int(248-10*t))
        for x in range(W): px[x,y]=c
    m=mapim.copy(); r=(H-470)/m.height
    m=m.resize((round(m.width*r),round(m.height*r)),Image.LANCZOS)
    bg.paste(m,((W-m.width)//2,70)); return bg

plates={"intro":map_plate(),"living":fit_cover(living),"kitchen":fit_cover(kitchen),
        "balcony":fit_cover(balcony),"bedroom":portrait_plate(bedroom),"bath":fit_cover(bath),
        "outro":map_plate()}
for k,v in plates.items(): v.save(WD+f"plate_{k}.png")

# --- small map badge (picture-in-picture) ---
def badge():
    m=mapim.copy(); m.thumbnail((300,240),Image.LANCZOS)
    pad=10; b=Image.new("RGBA",(m.width+2*pad,m.height+2*pad),(0,0,0,0))
    d=ImageDraw.Draw(b); d.rounded_rectangle((0,0,b.width-1,b.height-1),radius=16,fill=(255,255,255,235))
    b.paste(m,(pad,pad)); return b
BADGE=badge()

# --- title overlay PNGs (Hebrew, RTL via raqm) ---
def title_png(name,title,sub,big=False,with_badge=True):
    ov=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    if big:
        f1=ImageFont.truetype(FONT_B,96); f2=ImageFont.truetype(FONT_R,44)
        # dark gradient band at bottom for legibility
        band=Image.new("RGBA",(W,H),(0,0,0,0)); bd=ImageDraw.Draw(band)
        for y in range(H-420,H):
            a=int(170*((y-(H-420))/420)**1.2); bd.line((0,y,W,y),fill=(10,20,35,a))
        ov.alpha_composite(band)
        d.text((W//2,H-275),title,font=f1,fill=(255,255,255,255),anchor="mm",direction="rtl")
        d.text((W//2,H-150),sub,font=f2,fill=(230,236,245,255),anchor="mm",direction="rtl")
        d.line((W//2-120,H-205,W//2+120,H-205),fill=(255,255,255,200),width=3)
    else:
        f1=ImageFont.truetype(FONT_B,64); f2=ImageFont.truetype(FONT_R,34)
        tw=max(d.textlength(title,font=f1,direction="rtl"),d.textlength(sub,font=f2,direction="rtl"))
        bw=int(tw+120); bh=170; x1=W-80; x0=x1-bw; y1=H-80; y0=y1-bh
        card=Image.new("RGBA",(W,H),(0,0,0,0)); cd=ImageDraw.Draw(card)
        cd.rounded_rectangle((x0,y0,x1,y1),radius=22,fill=(15,25,40,175))
        cd.rounded_rectangle((x1-8,y0,x1,y1),radius=4,fill=(255,204,77,255))
        ov.alpha_composite(card.filter(ImageFilter.GaussianBlur(0)))
        d.text((x1-40,y0+50),title,font=f1,fill=(255,255,255,255),anchor="rm",direction="rtl")
        d.text((x1-40,y0+120),sub,font=f2,fill=(220,228,240,255),anchor="rm",direction="rtl")
        if with_badge: ov.alpha_composite(BADGE,(60,60))
    ov.save(WD+f"title_{name}.png")

title_png("intro","סיור וירטואלי בבית","בואו להכיר את הבית מבפנים",big=True)
title_png("living","הסלון","מרווח, מואר ומזמין")
title_png("kitchen","המטבח","מודרני ומאובזר")
title_png("balcony","המרפסת","פינת ישיבה עם נוף פתוח")
title_png("bedroom","חדר השינה","שקט, מואר ונעים")
title_png("bath","חדר הרחצה","מעוצב ומשופץ")
title_png("outro","תודה שצפיתם","נשמח לקבוע לכם סיור בבית",big=True)

# --- clips with Ken Burns ---
D=5.0; XF=1.0
scenes=[("intro","in"),("living","in"),("kitchen","out"),("balcony","panr"),("bedroom","in"),("bath","out"),("outro","out")]
N=int(D*FPS)
def zoom_expr(kind):
    if kind=="in":   return "zoom='1+0.12*on/%d':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"%N
    if kind=="out":  return "zoom='1.12-0.12*on/%d':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"%N
    if kind=="panr": return "zoom='1.10':x='(iw-iw/zoom)*on/%d':y='ih/2-(ih/zoom/2)'"%N
for name,kind in scenes:
    vf=(f"[0:v]scale=3840:2160:flags=lanczos,zoompan={zoom_expr(kind)}:d={N}:s={W}x{H}:fps={FPS},"
        f"format=rgba[v];[1:v]format=rgba,fade=in:st=0.6:d=0.7:alpha=1,"
        f"fade=out:st={D-1.0}:d=0.6:alpha=1[t];[v][t]overlay=0:0:format=auto,format=yuv420p")
    subprocess.run(["ffmpeg","-y","-loglevel","error","-loop","1","-i",WD+f"plate_{name}.png",
        "-loop","1","-framerate",str(FPS),"-i",WD+f"title_{name}.png",
        "-t",str(D),"-filter_complex",vf,"-r",str(FPS),"-c:v","libx264","-preset","medium","-crf","16",
        WD+f"clip_{name}.mp4"],check=True)
    print("clip",name)

# --- xfade chain ---
trans=["fade","smoothleft","circleopen","slideleft","fadeblack","smoothright"]
inputs=[]; 
for name,_ in scenes: inputs+=["-i",WD+f"clip_{name}.mp4"]
fc=""; prev="[0:v]"; off=0
for i in range(1,len(scenes)):
    off+= D-XF
    out=f"[x{i}]" if i<len(scenes)-1 else "[vout]"
    fc+=f"{prev}[{i}:v]xfade=transition={trans[(i-1)%len(trans)]}:duration={XF}:offset={off:.3f}{out};"
    prev=out
total=off+D
fc=fc.rstrip(";")

# --- ambient music (soft pad, chord progression) ---
sr=44100; t_total=total+0.5
def note(f,dur,vol):
    t=np.linspace(0,dur,int(sr*dur),False)
    env=np.minimum(1,t/1.2)*np.minimum(1,(dur-t)/1.5)
    s=np.sin(2*np.pi*f*t)+0.35*np.sin(2*np.pi*2*f*t+0.3)+0.15*np.sin(2*np.pi*3*f*t)
    s*=1+0.08*np.sin(2*np.pi*0.3*t)  # gentle tremolo
    return s*env*vol
chords=[[261.6,329.6,392.0,523.3],[220.0,261.6,329.6,440.0],[174.6,220.0,261.6,349.2],[196.0,246.9,293.7,392.0]]
audio=np.zeros(int(sr*t_total))
cd=4.0; pos=0.0; i=0
while pos<t_total:
    ch=chords[i%4]; seg=note(0,1,0)
    length=min(cd+1.5,t_total-pos)
    mix=sum(note(f/2 if j==0 else f,length,0.18 if j==0 else 0.1) for j,f in enumerate(ch))
    s=int(pos*sr); e=min(len(audio),s+len(mix)); audio[s:e]+=mix[:e-s]
    pos+=cd; i+=1
# soft arpeggio sparkle
rng=np.random.default_rng(3)
for k in range(int(total)):
    f=chords[(k//4)%4][rng.integers(1,4)]*2
    s=int((k+0.5)*sr); n=note(f,2.0,0.05); e=min(len(audio),s+len(n)); audio[s:e]+=n[:e-s]
# fade in/out, normalize
fade=np.ones_like(audio); fi=int(2*sr); fo=int(3*sr)
fade[:fi]=np.linspace(0,1,fi); fade[-fo:]=np.linspace(1,0,fo)
audio=audio*fade; audio=audio/np.abs(audio).max()*0.5
with wave.open(WD+"music.wav","wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes((audio*32767).astype(np.int16).tobytes())

subprocess.run(["ffmpeg","-y","-loglevel","error",*inputs,"-i",WD+"music.wav","-filter_complex",fc,
    "-map","[vout]","-map",f"{len(scenes)}:a","-t",f"{total:.3f}","-c:v","libx264","-preset","slow","-crf","18",
    "-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",OUT],check=True)
print("done",OUT,total)
