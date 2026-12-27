import asyncio, datetime, os, subprocess, textwrap, math, wave, struct
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import edge_tts

W, H = 1080, 1920
OUT = Path("output")
TMP = Path("work")
OUT.mkdir(exist_ok=True)
TMP.mkdir(exist_ok=True)

STORIES = [
    [("female", "Mas, kenapa kamu diam saja sejak tadi?"), ("male", "Aku sedang menghitung, berapa kali kamu bilang tidak apa-apa."), ("female", "Kalau begitu hitung juga berapa kali aku menunggu kamu peka.")],
    [("male", "Aku sudah menyiapkan kejutan kecil untukmu."), ("female", "Apa itu?"), ("male", "Hari ini aku yang cuci piring. Kamu istirahat saja.")],
    [("female", "Kita tidak harus selalu sepakat, kan?"), ("male", "Betul. Yang penting kita tetap saling mendengarkan."), ("female", "Nah, itu baru jawaban yang aku suka.")],
    [("male", "Kok senyum sendiri?"), ("female", "Ingat janji kamu mau ajak aku jalan."), ("male", "Aku ingat. Dompetku juga sedang mengingatkan.")],
    [("female", "Menurutmu rumah tangga bahagia itu apa?"), ("male", "Bukan tanpa masalah, tapi selalu mau menyelesaikannya bersama."), ("female", "Setuju. Asal jangan aku terus yang mulai bicara.")],
    [("male", "Maaf ya, tadi aku terlalu sibuk."), ("female", "Aku cuma ingin didengar sebentar."), ("male", "Sekarang aku siap mendengar. Cerita, ya.")],
    [("female", "Kamu tahu hal sederhana yang bikin aku bahagia?"), ("male", "Apa?"), ("female", "Saat kamu pulang dan benar-benar hadir untuk keluarga.")],
]

def font(size, bold=False):
    candidates = ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
    for p in candidates:
        if Path(p).exists(): return ImageFont.truetype(p, size)
    return ImageFont.load_default()

def draw_character(draw, x, y, female, pose=0):
    pose = pose % 3
    # Consistent polished 2.5D couple illustration.
    skin=(238,190,155); outline=(75,55,50)
    draw.ellipse((x-5,y+265,x+155,y+300),fill=(205,190,174))
    if female:
        draw.ellipse((x+82,y+5,x+132,y+105),fill=(91,53,35),outline=outline,width=4)
        draw.rounded_rectangle((x+43,y+205,x+65,y+285),radius=10,fill=skin)
        draw.rounded_rectangle((x+91,y+205,x+113,y+285),radius=10,fill=skin)
        draw.rounded_rectangle((x+26,y+270,x+72,y+294),radius=12,fill=(250,250,248),outline=(120,120,120),width=3)
        draw.rounded_rectangle((x+87,y+270,x+133,y+294),radius=12,fill=(250,250,248),outline=(120,120,120),width=3)
        draw.polygon([(x+37,y+85),(x+112,y+85),(x+145,y+235),(x+3,y+235)],fill=(133,194,229),outline=(67,112,143))
        draw.polygon([(x+37,y+85),(x+72,y+95),(x+51,y+230),(x+3,y+235)],fill=(157,211,239))
        draw.line((x+74,y+103,x+74,y+225),fill=(112,172,210),width=4)
        arm_poses = [((10,190),(137,185)), ((0,160),(150,150)), ((18,180),(125,145))]
        left_hand, right_hand = arm_poses[pose]
        draw.line((x+39,y+105,x+left_hand[0],y+left_hand[1]),fill=skin,width=20)
        draw.ellipse((x+left_hand[0]-10,y+left_hand[1]-10,x+left_hand[0]+10,y+left_hand[1]+10),fill=skin)
        draw.line((x+111,y+105,x+right_hand[0],y+right_hand[1]),fill=skin,width=20)
        draw.ellipse((x+right_hand[0]-10,y+right_hand[1]-10,x+right_hand[0]+10,y+right_hand[1]+10),fill=skin)
        draw.rectangle((x+60,y+65,x+91,y+105),fill=skin)
        draw.ellipse((x+31,y-5,x+116,y+91),fill=skin,outline=outline,width=4)
        draw.pieslice((x+26,y-20,x+121,y+75),180,355,fill=(91,53,35),outline=outline,width=4)
        draw.ellipse((x+23,y+17,x+48,y+77),fill=(91,53,35))
        draw.ellipse((x+39,y+39,x+48,y+48),fill=(55,45,40))
        draw.ellipse((x+91,y+39,x+100,y+48),fill=(55,45,40))
        draw.arc((x+58,y+47,x+86,y+72),10,160,fill=(145,65,65),width=4)
        draw.arc((x+40,y-8,x+102,y+44),195,280,fill=(151,103,75),width=4)
    else:
        draw.rounded_rectangle((x+43,y+205,x+68,y+282),radius=9,fill=(35,35,42))
        draw.rounded_rectangle((x+91,y+205,x+116,y+282),radius=9,fill=(35,35,42))
        draw.rounded_rectangle((x+25,y+270,x+75,y+296),radius=10,fill=(45,45,50))
        draw.rounded_rectangle((x+88,y+270,x+138,y+296),radius=10,fill=(45,45,50))
        draw.polygon([(x+35,y+85),(x+113,y+85),(x+130,y+235),(x+17,y+235)],fill=(130,48,66),outline=outline)
        draw.polygon([(x+36,y+90),(x+70,y+98),(x+55,y+230),(x+18,y+235)],fill=(153,61,78))
        arm_poses = [((8,188),(140,188)), ((-4,150),(150,155)), ((15,175),(126,145))]
        left_hand, right_hand = arm_poses[pose]
        draw.line((x+40,y+105,x+left_hand[0],y+left_hand[1]),fill=skin,width=22)
        draw.ellipse((x+left_hand[0]-11,y+left_hand[1]-11,x+left_hand[0]+11,y+left_hand[1]+11),fill=skin)
        draw.line((x+110,y+105,x+right_hand[0],y+right_hand[1]),fill=skin,width=22)
        draw.ellipse((x+right_hand[0]-11,y+right_hand[1]-11,x+right_hand[0]+11,y+right_hand[1]+11),fill=skin)
        draw.rectangle((x+62,y+65,x+93,y+105),fill=skin)
        draw.ellipse((x+31,y-5,x+117,y+92),fill=skin,outline=outline,width=4)
        for cx,cy,rx in [(38,10,20),(57,-8,22),(80,-13,22),(101,7,20),(112,25,15),(48,27,15)]:
            draw.ellipse((x+cx-rx//2,y+cy-rx//2,x+cx+rx//2,y+cy+rx//2),fill=(37,31,30),outline=outline,width=3)
        draw.ellipse((x+48,y+40,x+57,y+49),fill=(45,38,35))
        draw.ellipse((x+91,y+40,x+100,y+49),fill=(45,38,35))
        draw.arc((x+64,y+48,x+91,y+72),10,160,fill=(145,65,65),width=4)
        draw.rounded_rectangle((x+55,y+124,x+99,y+168),radius=8,fill=(111,35,54))
        draw.text((x+62,y+132),"AP",font=font(27,True),fill=(255,245,230))

def make_panel(text, speaker, index):
    # Warm illustrated home interior with layered depth and consistent branding.
    im=Image.new("RGB",(W,H))
    px=im.load()
    top=(250,235,218); bottom=(224,210,194)
    for yy in range(H):
        t=yy/(H-1)
        col=tuple(int(top[k]*(1-t)+bottom[k]*t) for k in range(3))
        for xx in range(W): px[xx,yy]=col
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((38,45,W-38,H-45),radius=58,fill=(255,250,243),outline=(164,126,102),width=7)
    d.rounded_rectangle((78,83,1002,225),radius=32,fill=(111,55,65))
    d.text((112,112),"KISAH RUMAH TANGGA",font=font(42,True),fill=(255,246,232))
    d.text((114,170),"AP 3D  •  CERITA SEHARI-HARI",font=font(25,True),fill=(239,211,190))
    d.rounded_rectangle((88,285,992,1190),radius=30,fill=(241,226,205))
    d.rectangle((89,1010,991,1188),fill=(202,174,147))
    d.rectangle((125,375,405,690),fill=(157,197,207),outline=(116,91,77),width=12)
    d.line((265,382,265,683),fill=(248,241,222),width=10)
    d.line((132,530,398,530),fill=(248,241,222),width=10)
    d.rectangle((105,355,145,720),fill=(171,105,93))
    d.rectangle((385,355,425,720),fill=(171,105,93))
    d.rounded_rectangle((560,830,930,1090),radius=45,fill=(174,126,104),outline=(124,83,69),width=6)
    d.rounded_rectangle((585,855,755,1005),radius=28,fill=(205,158,129))
    d.rounded_rectangle((770,855,900,1005),radius=28,fill=(205,158,129))
    draw_character(d,350,760,True,index)
    draw_character(d,620,760,False,index)
    d.rounded_rectangle((82,1240,998,1770),radius=42,fill=(255,255,255),outline=(187,151,126),width=5)
    speaker_name="DIA" if speaker=="female" else "AP"
    accent=(82,142,179) if speaker=="female" else (137,54,70)
    d.rounded_rectangle((118,1280,320,1350),radius=24,fill=accent)
    d.text((153,1292),speaker_name,font=font(35,True),fill=(255,255,255))
    lines=textwrap.wrap(text,width=28)
    y=1400
    for line in lines:
        d.text((130,y),line,font=font(47,True),fill=(48,43,41))
        y+=72
    d.text((90,1810),"Cerita sederhana, makna untuk bersama.",font=font(24),fill=(111,82,69))
    path=TMP/f"panel_{index}.png"
    im.save(path)
    return path

async def make_voice(text, speaker, index):
    primary = "id-ID-GadisNeural" if speaker=="female" else "id-ID-ArdiNeural"
    fallback = "id-ID-ArdiNeural" if speaker=="female" else "id-ID-GadisNeural"
    path = TMP/f"voice_{index}.mp3"
    last_error = None
    for voice in (primary, fallback, primary, fallback):
        try:
            await edge_tts.Communicate(text, voice).save(str(path))
            if path.exists() and path.stat().st_size > 1000:
                return path
            raise RuntimeError("Audio kosong atau terlalu kecil")
        except Exception as exc:
            last_error = exc
            await asyncio.sleep(3)
    raise RuntimeError(f"Gagal membuat audio setelah 4 percobaan: {last_error}")

def run(cmd):
    subprocess.run(cmd, check=True)

def main():
    now = datetime.datetime.now(datetime.timezone.utc)
    slot = os.getenv("VIDEO_SLOT","pagi")
    day_index = (now.date().toordinal() + (1 if slot=="sore" else 0)) % len(STORIES)
    story = STORIES[day_index]
    clips=[]
    for i,(speaker,line) in enumerate(story):
        panel=make_panel(line,speaker,i)
        voice=asyncio.run(make_voice(line,speaker,i))
        clip=TMP/f"clip_{i}.mp4"
        # Each illustrated panel gets a gentle zoom, voice, and a 10-second scene duration.
        direction = "1" if i % 2 == 0 else "-1"
        vf=f"zoompan=z='min(zoom+0.0009,1.055)':x='iw/2-(iw/zoom/2)+{direction}*on*0.12':y='ih/2-(ih/zoom/2)':d=300:s=1080x1920:fps=30,format=yuv420p"
        run(["ffmpeg","-y","-loop","1","-i",str(panel),"-i",str(voice),"-vf",vf,"-af","apad=pad_dur=10","-t","10","-r","30","-c:v","libx264","-preset","ultrafast","-c:a","aac","-b:a","128k","-shortest",str(clip)])
        clips.append(clip)
    concat=TMP/"concat.txt"
    concat.write_text("\n".join(f"file '{p.resolve()}'" for p in clips),encoding="utf-8")
    stamp=now.strftime("%Y%m%d") + "_" + slot
    target=OUT/f"AP3D_{stamp}.mp4"
    run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-c","copy","-movflags","+faststart",str(target)])

    # Original gentle instrumental generated locally; no paid or downloaded music.
    music = TMP/"ap3d_music.wav"
    sample_rate, duration = 24000, 30
    notes = [261.63, 329.63, 392.00, 329.63, 293.66, 349.23, 440.00, 349.23]
    with wave.open(str(music), "w") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        frames = bytearray()
        for n in range(sample_rate * duration):
            t = n / sample_rate
            freq = notes[int(t / 3.75) % len(notes)]
            fade = min(1.0, t / 1.5, (duration - t) / 2.0)
            value = math.sin(2 * math.pi * freq * t) * 0.55 + math.sin(2 * math.pi * freq * 0.5 * t) * 0.25
            frames.extend(struct.pack("<h", int(32767 * 0.10 * max(0, fade) * value)))
        wav.writeframes(frames)

    mixed = TMP/"final_with_music.mp4"
    run(["ffmpeg","-y","-i",str(target),"-i",str(music),
         "-filter_complex","[1:a]volume=0.18[bg];[0:a][bg]amix=inputs=2:duration=first:dropout_transition=2[a]",
         "-map","0:v:0","-map","[a]","-c:v","copy","-c:a","aac","-b:a","160k",
         "-shortest","-movflags","+faststart",str(mixed)])
    mixed.replace(target)
    print(f"VIDEO_CREATED={target}")

if __name__=="__main__":
    main()
