import subprocess, numpy as np, wave
from PIL import Image, ImageDraw, ImageFont, ImageFilter

UP="/root/.claude/uploads/902b90d4-0c70-5c05-b3b1-1d5b7568a6db/"
W,H,FPS=1920,1080,30
WD="/tmp/claude-0/s/815617267274/scratchpad/vid/"
OUT="/home/user/ALMA/output/home_walkthrough.mp4"
FONT_B="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_R="/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
SW=3840  # internal plate width

def crop_bars(path):
    im=Image.open(path).convert("RGB"); a=np.array(im.convert("L"))
    rows=np.where(a.mean(axis=1)>20)[0]
    return im.crop((0,rows.min()+2,im.width,rows.max()-1))

def plate(im,name,landscape=True):
    if landscape:
        r=max(SW/im.width,(SW*9/16)/im.height)
        im=im.resize((round(im.width*r),round(im.height*r)),Image.LANCZOS)
        l=(im.width-SW)//2; t=(im.height-SW*9//16)//2
        im=im.crop((l,t,l+SW,t+SW*9//16))
    else:
        h=round(im.height*SW/im.width); h-=h%2
        im=im.resize((SW,h),Image.LANCZOS)
    im.save(WD+f"wp_{name}.png"); return im.size

srcs={"living":crop_bars(UP+"d2df7065-image.jpg"),"kitchen":crop_bars(UP+"e6a4eda6-image.jpg"),
      "balcony":crop_bars(UP+"7f2fe012-image.jpg"),"bedroom":crop_bars(UP+"996d06af-image.jpg"),
      "bath":crop_bars(UP+"a403eed6-image.jpg")}
sizes={k:plate(v,k,landscape=(k!="bedroom")) for k,v in srcs.items()}

# ---- labels (small, discreet, lower-left; RTL text) ----
def label_png(name,text,big=None):
    ov=Image.new("RGBA",(W,H),(0,0,0,0)); d=ImageDraw.Draw(ov)
    if big:
        f1=ImageFont.truetype(FONT_B,88); f2=ImageFont.truetype(FONT_R,38)
        sh=Image.new("RGBA",(W,H),(0,0,0,0)); sd=ImageDraw.Draw(sh)
        sd.text((W//2+3,H//2-20+3),big[0],font=f1,fill=(0,0,0,170),anchor="mm",direction="rtl")
        sd.text((W//2+2,H//2+60+2),big[1],font=f2,fill=(0,0,0,150),anchor="mm",direction="rtl")
        ov.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
        d.text((W//2,H//2-20),big[0],font=f1,fill=(255,255,255,255),anchor="mm",direction="rtl")
        d.text((W//2,H//2+60),big[1],font=f2,fill=(240,240,240,255),anchor="mm",direction="rtl")
    f=ImageFont.truetype(FONT_B,44)
    sh=Image.new("RGBA",(W,H),(0,0,0,0)); sd=ImageDraw.Draw(sh)
    sd.text((W-90+2,H-90+2),text,font=f,fill=(0,0,0,180),anchor="rm",direction="rtl")
    ov.alpha_composite(sh.filter(ImageFilter.GaussianBlur(5)))
    d.text((W-90,H-90),text,font=f,fill=(255,255,255,235),anchor="rm",direction="rtl")
    d.rounded_rectangle((W-90-d.textlength(text,font=f,direction="rtl"),H-58,W-90,H-54),radius=2,fill=(255,204,77,230))
    ov.save(WD+f"wl_{name}.png")

label_png("living","הסלון",big=("ברוכים הבאים הביתה","סיור בתוך הבית"))
label_png("kitchen","המטבח"); label_png("balcony","המרפסת")
label_png("bedroom","חדר השינה"); label_png("bath","חדר הרחצה")

# ---- camera moves (zoompan on 3840-wide plates) ----
D=6.0; N=int(D*FPS)
wob=lambda ax,ay:(f"+{ax}*sin(on/11)+{ax*0.6}*sin(on/4.7)", f"+{ay}*sin(on/9)+{ay*0.5}*sin(on*0.36)")
def dolly(fx,fy,z0,z1,ax=14,ay=10):
    wx,wy=wob(ax,ay)
    return (f"zoom='{z0}+({z1}-{z0})*on/{N}':"
            f"x='{fx}*iw*(1-1/zoom){wx}':y='{fy}*ih*(1-1/zoom){wy}'")
def pan(z,x0,x1,fy=0.5,ax=8,ay=8):
    wx,wy=wob(ax,ay); e=f"(on/{N})*(on/{N})*(3-2*on/{N})"
    return (f"zoom='{z}':x='(iw-iw/zoom)*({x0}+({x1}-{x0})*{e}){wx}':y='{fy}*ih*(1-1/zoom){wy}'")

scenes=[  # name, zoompan expr, output size of zoompan, post crop expr
 ("living", dolly(0.50,0.47,1.0,1.24), None),
 ("kitchen",pan(1.16,0.0,1.0,0.5), None),
 ("balcony",dolly(0.40,0.45,1.0,1.22), None),
 ("bedroom",dolly(0.5,0.5,1.0,1.10,ax=10,ay=6), "tilt"),
 ("bath",   dolly(0.55,0.5,1.0,1.26), None),
]
import os
for name,zp,post in ([] if os.environ.get('SKIP_CLIPS') else scenes):
    pw,ph=sizes[name]
    if post=="tilt":
        oh=round(1920*ph/pw); oh-=oh%2
        e=f"(t/{D})*(t/{D})*(3-2*t/{D})"
        y0,y1=260,oh-1080-40
        cam=(f"zoompan={zp}:d={N}:s=1920x{oh}:fps={FPS},crop=1920:1080:0:'{y0}+({y1}-{y0})*{e}'")
    else:
        cam=f"zoompan={zp}:d={N}:s={W}x{H}:fps={FPS}"
    grade="eq=contrast=1.05:saturation=1.08:brightness=0.01,unsharp=5:5:0.4,vignette=PI/6"
    vf=(f"[0:v]{cam},{grade},format=rgba[v];"
        f"[1:v]format=rgba,fade=in:st=0.9:d=0.8:alpha=1,fade=out:st={D-1.3}:d=0.7:alpha=1[t];"
        f"[v][t]overlay=0:0:shortest=1:format=auto,format=yuv420p")
    subprocess.run(["ffmpeg","-y","-loglevel","error","-i",WD+f"wp_{name}.png",
        "-loop","1","-framerate",str(FPS),"-t",str(D),"-i",WD+f"wl_{name}.png",
        "-filter_complex",vf,"-r",str(FPS),"-c:v","libx264","-preset","medium","-crf","16",
        WD+f"wc_{name}.mp4"],check=True)
    print("clip",name,flush=True)

# end card
subprocess.run(["ffmpeg","-y","-loglevel","error","-f","lavfi","-i",f"color=c=0x0b1422:s={W}x{H}:r={FPS}:d=3.0",
    "-loop","1","-framerate",str(FPS),"-t","3.0","-i",WD+"wl_end.png","-filter_complex",
    "[1:v]format=rgba,fade=in:st=0.3:d=0.8:alpha=1,fade=out:st=2.2:d=0.8:alpha=1[t];[0:v][t]overlay=shortest=1,format=yuv420p",
    "-c:v","libx264","-crf","16",WD+"wc_end.mp4"],check=True) if False else None

# ---- assemble: fade in, doorway/whip transitions, fade out ----
order=["living","kitchen","balcony","bedroom","bath"]
trans={"living":("hblur",0.6),"kitchen":("distance",0.8),"balcony":("hblur",0.6),"bedroom":("hblur",0.6)}
inputs=[]; 
for n in order: inputs+=["-i",WD+f"wc_{n}.mp4"]
fc="[0:v]fade=in:st=0:d=1.2[v0];"; prev="[v0]"; off=0.0
for i in range(1,len(order)):
    tr,dur=trans[order[i-1]]; off+=D-dur
    out=f"[x{i}]"
    fc+=f"{prev}[{i}:v]xfade=transition={tr}:duration={dur}:offset={off:.3f}{out};"; prev=out
total=off+D
fc+=f"{prev}fade=out:st={total-1.4:.3f}:d=1.4[vout]"

# ---- audio: ambient pad + faint room tone ----
sr=44100; T=total+0.3
def note(f,dur,vol):
    t=np.linspace(0,dur,int(sr*dur),False)
    env=np.minimum(1,t/1.5)*np.minimum(1,(dur-t)/1.8)
    s=np.sin(2*np.pi*f*t)+0.3*np.sin(2*np.pi*2*f*t+0.3)+0.12*np.sin(2*np.pi*3*f*t)
    return s*env*vol*(1+0.06*np.sin(2*np.pi*0.25*t))
chords=[[261.6,329.6,392.0,523.3],[220.0,261.6,329.6,440.0],[174.6,220.0,261.6,349.2],[196.0,246.9,293.7,392.0]]
audio=np.zeros(int(sr*T)); pos=0.0; i=0
while pos<T:
    L=min(5.5,T-pos); mix=sum(note(f/2 if j==0 else f,L,0.18 if j==0 else 0.09) for j,f in enumerate(chords[i%4]))
    s=int(pos*sr); e=min(len(audio),s+len(mix)); audio[s:e]+=mix[:e-s]; pos+=4.0; i+=1
rng=np.random.default_rng(7)
for k in range(int(total)):
    f=chords[(k//4)%4][rng.integers(1,4)]*2; s=int((k+0.3)*sr); n=note(f,2.2,0.04); e=min(len(audio),s+len(n)); audio[s:e]+=n[:e-s]
tone=rng.normal(0,1,len(audio)); tone=np.convolve(tone,np.ones(40)/40,mode="same")*0.015  # soft room tone
audio=audio/np.abs(audio).max()*0.5+tone
fd=np.ones_like(audio); fi=int(1.5*sr); fo=int(2.5*sr); fd[:fi]=np.linspace(0,1,fi); fd[-fo:]=np.linspace(1,0,fo)
audio=np.clip(audio*fd,-1,1)
with wave.open(WD+"music2.wav","wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((audio*32767).astype(np.int16).tobytes())

subprocess.run(["ffmpeg","-y","-loglevel","error",*inputs,"-i",WD+"music2.wav","-filter_complex",fc,
    "-map","[vout]","-map",f"{len(order)}:a","-t",f"{total:.3f}","-c:v","libx264","-preset","slow","-crf","18",
    "-pix_fmt","yuv420p","-c:a","aac","-b:a","192k","-movflags","+faststart",OUT],check=True)
print("done",OUT,total)
