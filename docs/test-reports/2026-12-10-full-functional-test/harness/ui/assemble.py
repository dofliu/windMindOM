"""把章節片段與投影片接成一支 MP4。python assemble.py <demoDir> <out.mp4>"""
import json, subprocess, sys
from pathlib import Path
d = Path(sys.argv[1]); out = sys.argv[2]
ORDER = [("slide", "title", 4.5), ("seg", "login"), ("seg", "overview"), ("seg", "turbine"), ("seg", "fault"), ("seg", "workorder"),
         ("seg", "signoff"), ("seg", "field"), ("seg", "mobile"), ("seg", "operations"), ("seg", "reports"), ("seg", "history"), ("seg", "scenario"),
         ("seg", "scenario_view"), ("slide", "api", 11), ("slide", "longrun", 11), ("seg", "wrap"), ("slide", "end", 5)]
parts, chapters, t = [], [], 0.0
def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True).stdout.strip())
for item in ORDER:
    if item[0] == "slide":
        png, mp4, secs = d / "slides" / f"slide_{item[1]}.png", d / f"slide_{item[1]}.mp4", item[2]
        if not png.exists(): continue
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-loop", "1", "-t", str(secs), "-i", str(png), "-vf",
                        f"fps=30,format=yuv420p,fade=t=in:st=0:d=0.5,fade=t=out:st={secs-0.5}:d=0.5", "-c:v", "libx264", "-preset", "medium", "-crf", "18", str(mp4)], check=True)
    else:
        mp4 = d / f"seg_{item[1]}.mp4"
        if not mp4.exists(): print("missing", mp4); continue
    parts.append(mp4); chapters.append({"name": item[1], "start": round(t, 1)}); t += dur(mp4)
(d / "concat.txt").write_text("".join(f"file '{p.resolve()}'\n" for p in parts))
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(d / "concat.txt"), "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
                "-vf", "fps=30,scale=1920:1080,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-c:a", "aac", "-b:a", "64k", "-shortest", "-movflags", "+faststart", out], check=True)
(d / "chapters.json").write_text(json.dumps(chapters, ensure_ascii=False, indent=1))
print("total", round(t, 1), "s;", out, round(Path(out).stat().st_size / 2**20, 1), "MB"); print(json.dumps(chapters, ensure_ascii=False))
