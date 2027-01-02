import json,subprocess,sys
from pathlib import Path
d=Path('out'); ORDER=[('s','title',3),('v','login',0),('v','3d_om',0),('v','3d_dev',0),('v','3d_lab',0),('v','overview',0),('v','turbine',0),('v','fault',0),('v','3d_trip',0),('v','workorder',0),('v','3d_van',0),('v','finish',0),('v','sign',0),('v','mobile',0),('v','stock',0),('v','maintenance',0),('v','operations',0),('v','cost',0),('v','reports',0),('v','history',0),('v','research',0),('v','3d_result',0),('v','scenario',0),('v','tour',0),('v','settings',0),('s','api',4.5),('s','result',6),('s','end',2)]
speed=json.loads(Path('speed.json').read_text()) if Path('speed.json').exists() else {}
dur=lambda p: float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(p)],capture_output=True,text=True).stdout)
enc=['-r','30','-c:v','libx264','-preset','medium','-crf','19','-pix_fmt','yuv420p']
parts=[];t=0;ch=[]
for k,n,x in ORDER:
    out=d/f'p_{n}.mp4'
    if k=='s':
        subprocess.run(['ffmpeg','-loglevel','error','-y','-loop','1','-t',str(x),'-i',str(d/f'slide_{n}.png'),'-vf',f'fps=30,format=yuv420p,fade=t=in:st=0:d=0.3,fade=t=out:st={x-0.3}:d=0.3',*enc,str(out)],check=True)
    else:
        v=speed.get(n,1.0); subprocess.run(['ffmpeg','-loglevel','error','-y','-i',str(d/f'seg_{n}.mp4'),'-an','-vf',f'setpts=PTS/{v},fps=30,scale=1920:1080,format=yuv420p',*enc,str(out)],check=True)
    L=dur(out); ch.append((n,round(t,1),round(L,1))); t+=L; parts.append(out)
Path('concat.txt').write_text(''.join(f"file '{p}'\n" for p in parts)); subprocess.run(['ffmpeg','-loglevel','error','-y','-f','concat','-safe','0','-i','concat.txt','-c','copy','-movflags','+faststart',sys.argv[1]],check=True)
print('\n'.join(f'{a:12s} {b:6.1f} {c:5.1f}' for a,b,c in ch)); print('total',round(t,1),round(Path(sys.argv[1]).stat().st_size/2**20,1),'MB'); json.dump(ch,open(d/'chapters.json','w'))
