import asyncio, datetime, os, subprocess, textwrap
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

def draw_character(draw, x, y, female):
    # Consistent illustrated couple: ponytail/light-blue dress; curly hair/maroon AP shirt.
    skin = (235, 184, 145)
    if female:
        draw.ellipse((x+38,y-20,x+90,y+35), fill=(75,45,30))
        draw.ellipse((x+35,y,x+105,y+85), fill=skin)
        draw.ellipse((x+25,y+5,x+52,y+65), fill=(75,45,30))
        draw.polygon([(x+40,y+80),(x+100,y+80),(x+135,y+220),(x+5,y+220)], fill=(125,190,230))
        draw.line((x+45,y+220,x+35,y+285), fill=(255,255,255), width=18)
        draw.line((x+95,y+220,x+110,y+285), fill=(255,255,255), width=18)
    else:
        draw.ellipse((x+35,y-18,x+110,y+48), fill=(30,25,25))
        draw.ellipse((x+40,y,x+105,y+85), fill=skin)
        for dx in range(0,65,16):
            draw.ellipse((x+35+dx,y-18,x+58+dx,y+8), fill=(30,25,25))
        draw.polygon([(x+38,y+80),(x+108,y+80),(x+125,y+220),(x+20,y+220)], fill=(120,45,60))
        draw.text((x+48,y+130),"AP",font=font(34,True),fill="white")
        draw.line((x+48,y+220,x+40,y+285), fill=(25,25,25), width=20)
        draw.line((x+95,y+220,x+108,y+285), fill=(25,25,25), width=20)

def make_panel(text, speaker, index):
    im = Image.new("RGB",(W,H),(248,239,224))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((45,55,W-45,H-55), radius=55, fill=(255,250,242), outline=(180,145,120), width=8)
    d.text((85,100),"KISAH RUMAH TANGGA",font=font(42,True),fill=(105,55,60))
    d.text((85,165),"AP 3D",font=font(30,True),fill=(120,80,70))
    # simple home setting
    d.rectangle((85,600,995,1150), fill=(238,225,205))
    d.rectangle((120,680,420,930), fill=(190,220,230), outline=(120,150,160), width=10)
    d.line((270,680,270,930), fill=(120,150,160), width=8)
    d.line((120,805,420,805), fill=(120,150,160), width=8)
    draw_character(d, 340, 800, True)
    draw_character(d, 610, 800, False)
    d.rounded_rectangle((85,1250,995,1770), radius=45, fill=(255,255,255), outline=(190,160,140), width=5)
    label = "DIA" if speaker=="female" else "AP"
    d.text((130,1300),label,font=font(38,True),fill=(130,65,75))
    lines = textwrap.wrap(text, width=27)
    y=1380
    for line in lines:
        d.text((130,y),line,font=font(48,True),fill=(45,45,45),stroke_width=0)
        y += 70
    d.text((85,1810),"Cerita sederhana, makna untuk bersama.",font=font(24),fill=(120,100,90))
    path=TMP/f"panel_{index}.png"; im.save(path); return path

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
        vf="zoompan=z='min(zoom+0.0006,1.035)':d=300:s=1080x1920:fps=30,format=yuv420p"
        run(["ffmpeg","-y","-loop","1","-i",str(panel),"-i",str(voice),"-vf",vf,"-af","apad=pad_dur=10","-t","10","-r","30","-c:v","libx264","-preset","ultrafast","-c:a","aac","-b:a","128k","-shortest",str(clip)])
        clips.append(clip)
    concat=TMP/"concat.txt"
    concat.write_text("\n".join(f"file '{p.resolve()}'" for p in clips),encoding="utf-8")
    stamp=now.strftime("%Y%m%d") + "_" + slot
    target=OUT/f"AP3D_{stamp}.mp4"
    run(["ffmpeg","-y","-f","concat","-safe","0","-i",str(concat),"-c","copy","-movflags","+faststart",str(target)])
    print(f"VIDEO_CREATED={target}")

if __name__=="__main__":
    main()
